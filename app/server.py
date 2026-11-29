"""B.E.K - yerel web sunucusu (arayüz <-> motor)."""
import os
import subprocess
from pathlib import Path

from flask import Flask, jsonify, request, send_file, send_from_directory

import updater
import enhance
from core import (APP, CACHE, FFMPEG, IS_WIN, JOBS, load_settings,
                  popen, probe, run, safe_name, save_settings)

UI = APP / "ui"
WINDOW = None  # main.py pywebview penceresini buraya koyar

app = Flask(__name__, static_folder=None)

import guard  # noqa: E402
guard.start()
updater.cleanup_old()  # kaldırılan bölümlerin eski dosyaları


# ================================================================ rotalar
@app.route("/")
def index():
    return send_from_directory(UI, "index.html")


@app.route("/favicon.ico")
def favicon():
    return ("", 204)


@app.route("/ui/<path:f>")
def ui_files(f):
    resp = send_from_directory(UI, f)
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.get("/api/state")
def api_state():
    return jsonify({"settings": load_settings(), "projects": [], "analyses": [], "jobs": JOBS.list()})


@app.get("/api/jobs")
def api_jobs():
    return jsonify(JOBS.list())


@app.post("/api/jobs/<jid>/cancel")
def api_cancel(jid):
    j = JOBS.get(jid)
    if j:
        j.cancel()
    return jsonify(ok=True)


@app.post("/api/jobs/<jid>/pause")
def api_pause(jid):
    j = JOBS.get(jid)
    if j:
        j.pause(bool((request.get_json(silent=True) or {}).get("pause", True)))
    return jsonify(ok=True, paused=bool(j and j.paused))


@app.get("/api/system")
def api_system():
    info = {"ffmpeg": Path(FFMPEG).exists() or bool(run([FFMPEG, "-version"]).stdout)}
    info["gpu_name"] = gpu_name()
    n = info["gpu_name"].lower()
    info["gpu"] = "nvidia" in n
    info["vendor"] = "nvidia" if info["gpu"] else "amd" if ("amd" in n or "radeon" in n) else "intel" if "intel" in n else ""
    return jsonify(info)


_GPU_NAME = None


def gpu_name():
    """Ekran kartının adı (NVIDIA / AMD / Intel)."""
    global _GPU_NAME
    if _GPU_NAME is None:
        _GPU_NAME = ""
        try:
            r = run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name -join ' | '"], timeout=15)
            _GPU_NAME = (r.stdout or "").strip()
        except Exception:
            pass
    return _GPU_NAME


@app.get("/api/update/check")
def api_update_check():
    return jsonify(updater.check(force=request.args.get("force") == "1"))


@app.post("/api/update/apply")
def api_update_apply():
    j = JOBS.start("guncelle", "Güncelleme", updater.apply)
    return jsonify(job=j.id)


@app.post("/api/restart")
def api_restart():
    updater.restart()
    return jsonify(ok=True)


@app.get("/api/version")
def api_version():
    return jsonify(updater.local_version())


@app.post("/api/settings")
def api_settings():
    data = request.get_json(force=True) or {}
    return jsonify(save_settings(data))


@app.post("/api/pick_folder")
def api_pick_folder():
    return jsonify(path=pick_folder())


@app.post("/api/kalite/preview")
def api_kalite_preview():
    d = request.get_json(force=True) or {}
    path = d.get("path") or ""
    if not Path(path).exists():
        return jsonify(error="Video bulunamadı"), 400
    try:
        key, W, H, ai = enhance.preview(path, float(d.get("t") or 0), d.get("opts") or {})
        return jsonify(key=key, w=W, h=H, ai=ai)
    except Exception as e:
        return jsonify(error=str(e)[:300]), 400


@app.get("/media/kalite/<key>/<name>")
def media_kalite(key, name):
    if name not in ("once.jpg", "sonra.jpg") or not key.isalnum():
        return "", 404
    return send_file(CACHE / "kalite" / key / name, max_age=0)


@app.post("/api/kalite/start")
def api_kalite_start():
    d = request.get_json(force=True) or {}
    path = d.get("path") or ""
    if not Path(path).exists():
        return jsonify(error="Video bulunamadı"), 400
    opts = d.get("opts") or {}
    if enhance.is_image(path):
        save_settings({"kalite_foto_ayar": opts})
        j = JOBS.start("kalite", "Fotoğraf: " + Path(path).stem[:40], enhance.process_image, path, opts, heavy=True)
        return jsonify(job=j.id)
    save_settings({"kalite_ayar": opts})
    j = JOBS.start("kalite", "Kalite: " + Path(path).stem[:40], enhance.process, path, opts, heavy=True)
    return jsonify(job=j.id)


_KLIP_IS = {}  # önizleme anahtarı -> iş


@app.post("/api/kalite/klip")
def api_kalite_klip():
    """Önizleme videosu: seçili andan itibaren kısa bir parçayı tüm ayarlarla işler (önce/sonra oynatmak için).
    Aynı ayarlarla daha önce yapıldıysa hazır olanı döndürür."""
    import hashlib
    import json as _json
    d = request.get_json(force=True) or {}
    path = d.get("path") or ""
    if not Path(path).exists() or enhance.is_image(path):
        return jsonify(error="Video bulunamadı"), 400
    info = probe(path)
    full = float(info["duration"] or 0)
    sure = max(1.0, min(30.0, float(d.get("sure") or 5)))
    t = max(0.0, min(float(d.get("t") or 0), max(0.0, full - sure)))
    opts = {k: v for k, v in (d.get("opts") or {}).items() if not str(k).startswith("_")}
    opts.update(bas=round(t, 3), bit=round(min(full, t + sure), 3))
    key = hashlib.md5(_json.dumps([path, Path(path).stat().st_mtime, opts], sort_keys=True).encode()).hexdigest()[:16]
    out_dir = CACHE / "klip" / key
    hazir = [f for f in out_dir.glob("*.mp4")] if out_dir.exists() else []
    if hazir:
        return jsonify(path=str(hazir[0]), t=t, ready=True)
    eski = JOBS.jobs.get(_KLIP_IS.get(key) or "")
    if eski and eski.status in ("bekliyor", "calisiyor") and not eski.cancelled:  # aynısı zaten hazırlanıyor: ona bağlan
        return jsonify(job=eski.id, t=t)
    shutil = __import__("shutil")
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    root = CACHE / "klip"  # eski klipler (20'den fazlası) silinir
    olds = sorted((x for x in root.iterdir() if x.is_dir() and x != out_dir), key=lambda x: x.stat().st_mtime)
    for x in olds[:-20]:
        shutil.rmtree(x, ignore_errors=True)
    opts["_out_dir"] = str(out_dir)
    j = JOBS.start("onizleme", "Önizleme videosu: " + Path(path).stem[:30], enhance.process, path, opts, heavy=True)
    _KLIP_IS[key] = j.id
    return jsonify(job=j.id, t=t)


def _kalite_running():
    return {j.extra.get("resume") for j in JOBS.jobs.values() if j.kind == "kalite" and j.status in ("calisiyor", "bekliyor")}


@app.get("/api/kalite/yarim")
def api_kalite_yarim():
    run_ids = _kalite_running()
    return jsonify([u for u in enhance.unfinished() if u["id"] not in run_ids and not JOBS.get(u["id"])])


@app.post("/api/kalite/devam")
def api_kalite_devam():
    rid = (request.get_json(force=True) or {}).get("id") or ""
    u = next((x for x in enhance.unfinished() if x["id"] == rid), None)
    if not u:
        return jsonify(error="Yarım kalan iş bulunamadı"), 400
    if rid in _kalite_running():
        return jsonify(error="Bu iş zaten devam ediyor"), 400
    j = JOBS.start("kalite", "Kalite: " + Path(u["path"]).stem[:40], enhance.process, u["path"], {}, resume=rid, heavy=True)
    j.extra["resume"] = rid
    return jsonify(job=j.id)


@app.post("/api/kalite/sil")
def api_kalite_sil():
    enhance.discard((request.get_json(force=True) or {}).get("id") or "")
    return jsonify(ok=True)


@app.get("/api/kalite/info")
def api_kalite_info():
    p = request.args.get("path") or ""
    if not Path(p).exists():
        return jsonify(error="Video bulunamadı"), 400
    i = probe(p)
    img = enhance.is_image(p)
    opts = {**enhance.DEFAULT, "model": "gercek", "hedef": "x2", "keskin": 30, "gurultu": 15, **(load_settings().get("kalite_foto_ayar") or {})} if img else enhance.settings()
    return jsonify(path=p, name=Path(p).name, duration=0 if img else i["duration"], width=i["width"], height=i["height"], fps=i["fps"],
                   image=img, opts=opts, ai_tools=bool(enhance.tool_path("realesrgan")))


@app.get("/media/kalite_src")
def media_kalite_src():
    p = request.args.get("path") or ""
    if not Path(p).exists():
        return "", 404
    return send_file(p, conditional=True)


_OYNAT_LOCK = __import__("threading").Lock()


@app.post("/api/oynat")
def api_oynat():
    """Program içinde oynatmak için adres. Tarayıcının açamadığı biçimler (ProRes, H.265...) bir kere
    oynatılabilir kopyaya (H.264, aynı FPS) çevrilir ve saklanır."""
    import hashlib
    import json as _json
    from core import FFPROBE
    d_ = request.get_json(force=True) or {}
    p, zorla = d_.get("path") or "", bool(d_.get("zorla"))
    if not Path(p).exists():
        return jsonify(error="Dosya bulunamadı"), 400
    src_url = "/media/kalite_src?path=" + __import__("urllib.parse").parse.quote(p)
    if enhance.is_image(p):
        return jsonify(url=src_url, image=True)
    r = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt", "-of", "json", p])
    try:
        st = (_json.loads(r.stdout).get("streams") or [{}])[0]
    except Exception:
        st = {}
    ok_codec = st.get("codec_name") in ("h264", "vp8", "vp9", "av1") and "10" not in (st.get("pix_fmt") or "") and "422" not in (st.get("pix_fmt") or "") and "444" not in (st.get("pix_fmt") or "")
    if ok_codec and Path(p).suffix.lower() in (".mp4", ".m4v", ".webm", ".mov"):
        return jsonify(url=src_url)
    if not zorla and st.get("codec_name") == "hevc" and Path(p).suffix.lower() in (".mp4", ".mov"):
        return jsonify(url=src_url, dene=True)  # H.265 çoğu bilgisayarda açılır; açılmazsa arayüz kopyasını ister
    key = hashlib.md5(f"{p}|{Path(p).stat().st_mtime}|{Path(p).stat().st_size}".encode()).hexdigest()[:16]
    d = CACHE / "oynat"
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{key}.mp4"
    import time as _t
    for f in d.glob("*.mp4"):  # eski kopyalar (7 günden eski) silinir
        try:
            if _t.time() - f.stat().st_mtime > 7 * 86400:
                f.unlink()
        except Exception:
            pass
    with _OYNAT_LOCK:
        if not out.exists():
            tmp = d / f"{key}.part.mp4"
            code = run([FFMPEG, "-y", "-i", p, "-map", "0:v:0", "-map", "0:a:0?",
                        "-vf", "scale='min(1920,iw)':'min(1920,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-fps_mode", "passthrough",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmp)], timeout=3600).returncode
            if code != 0 or not tmp.exists():
                tmp.unlink(missing_ok=True)
                return jsonify(error="Video oynatma için hazırlanamadı"), 500
            tmp.replace(out)
    return jsonify(url="/media/kalite_src?path=" + __import__("urllib.parse").parse.quote(str(out)), proxy=True)


@app.post("/api/oynat_cmp")
def api_oynat_cmp():
    """Önce/sonra oynatma için TEK video: solda orijinal, sağda sonuç, aynı karelerde yan yana.
    Tek video olduğu için iki taraf hiçbir zaman kaymaz, ileri geri gidip gelmez."""
    import hashlib
    import json as _json
    from core import FFPROBE
    d_ = request.get_json(force=True) or {}
    a, b = d_.get("a") or "", d_.get("b") or ""
    try:
        off = max(0.0, float(d_.get("off") or 0))
    except Exception:
        off = 0.0
    if not Path(a).exists() or not Path(b).exists():
        return jsonify(error="Dosya bulunamadı"), 400
    r = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "json", a])
    try:
        j = _json.loads(r.stdout)
        st = j["streams"][0]
        W, H, fr = int(st["width"]), int(st["height"]), st.get("r_frame_rate") or "30/1"
        dur = float(j.get("format", {}).get("duration") or 0)
    except Exception:
        return jsonify(error="Video okunamadı"), 500
    # her taraf en fazla 1920x2160 (yan yana 4K'yı geçmez, her ekran kartı akıcı çözer)
    k = min(1.0, 1920 / W, 2160 / H)
    w, h = max(2, int(W * k) // 2 * 2), max(2, int(H * k) // 2 * 2)
    key = hashlib.md5(f"{a}|{Path(a).stat().st_mtime}|{b}|{Path(b).stat().st_mtime}|{off:.3f}|v2".encode()).hexdigest()[:16]
    d = CACHE / "oynat"
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"cmp_{key}.mp4"
    with _OYNAT_LOCK:
        if not out.exists():
            tmp = d / f"cmp_{key}.part.mp4"
            fix = ",".join(enhance.src_fix(probe(b)))  # HDR / kare olmayan piksel: orijinal de doğru renkte görünsün
            fc = (f"[1:v]{fix + ',' if fix else ''}fps={fr},scale={w}:{h}:flags=bicubic,setsar=1,format=yuv420p[o];"
                  f"[0:v]scale={w}:{h}:flags=bicubic,setsar=1,format=yuv420p[s];[o][s]hstack=inputs=2:shortest=1[v]")
            cmd = [FFMPEG, "-y", "-i", a, "-ss", f"{off:.3f}"] + (["-t", f"{dur + 0.5:.3f}"] if dur > 0 else []) + ["-i", b,
                   "-filter_complex", fc, "-map", "[v]", "-map", "0:a:0?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                   "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmp)]
            code = run(cmd, timeout=3600).returncode
            if code != 0 or not tmp.exists():
                tmp.unlink(missing_ok=True)
                return jsonify(error="Video oynatma için hazırlanamadı"), 500
            tmp.replace(out)
    return jsonify(url="/media/kalite_src?path=" + __import__("urllib.parse").parse.quote(str(out)), w=w, h=h)


@app.post("/api/ai/test")
def api_ai_test():
    import ai
    k = ((request.get_json(force=True) or {}).get("key") or "").strip()
    if not k:
        return jsonify(error="Anahtar boş"), 400
    try:
        ai.test(k)
    except Exception as e:
        return jsonify(error=str(e).replace("KOTA:", "").replace("MODEL:", "")), 400
    save_settings({"gemini_anahtar": k})
    ai._MODELS["pick"] = None
    try:
        m = ai.pick_model(force=True)
    except Exception:
        m = ""
    return jsonify(ok=True, model=m)


@app.get("/api/ai/chat")
def api_ai_history():
    import assistant
    import ai
    return jsonify(chat=assistant.history(), enabled=ai.enabled())


@app.post("/api/ai/chat")
def api_ai_chat():
    import assistant
    d = request.get_json(force=True) or {}
    msg = (d.get("message") or "").strip()
    if not msg:
        return jsonify(error="Mesaj boş"), 400
    try:
        return jsonify(assistant.chat(msg[:4000], d.get("ctx") or {}))
    except Exception as e:
        return jsonify(error=str(e).replace("KOTA:", "").replace("MODEL:", "")[:300]), 400


@app.post("/api/ai/stream")
def api_ai_stream():
    import json as _json
    import assistant
    from flask import Response, stream_with_context
    d = request.get_json(force=True) or {}
    msg = (d.get("message") or "").strip()[:4000]
    if not msg:
        return jsonify(error="Mesaj boş"), 400
    ctx = d.get("ctx") or {}

    def gen():
        try:
            for ev in assistant.chat_stream(msg, ctx):
                yield "data: " + _json.dumps(ev, ensure_ascii=False, default=str) + "\n\n"
        except Exception as e:
            yield "data: " + _json.dumps({"type": "error", "message": str(e)[:300]}, ensure_ascii=False) + "\n\n"
    return Response(stream_with_context(gen()), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/ai/reset")
def api_ai_reset():
    import assistant
    assistant.reset()
    return jsonify(ok=True)


@app.post("/api/open_url")
def api_open_url():
    import webbrowser
    url = (request.get_json(force=True) or {}).get("url") or ""
    if not url.startswith(("https://", "http://")):
        return jsonify(error="Geçersiz adres"), 400
    webbrowser.open(url)
    return jsonify(ok=True)


@app.post("/api/reveal")
def api_reveal():
    path = (request.get_json(force=True) or {}).get("path", "")
    if not path or not Path(path).exists():
        return jsonify(error="Bulunamadı"), 404
    if IS_WIN:
        if Path(path).is_file():
            popen(["explorer", "/select,", str(Path(path))])
        else:
            os.startfile(path)  # noqa
    else:
        popen(["xdg-open", str(Path(path).parent if Path(path).is_file() else path)],
              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return jsonify(ok=True)


@app.post("/api/play")
def api_play():
    path = (request.get_json(force=True) or {}).get("path", "")
    if IS_WIN and Path(path).is_file():
        os.startfile(path)  # noqa
    return jsonify(ok=True)


# ================================================================ dosya ekleme
VIDEO_EXT = {".mp4", ".mkv", ".mov", ".webm", ".flv", ".ts", ".avi", ".m4v", ".wmv", ".mts"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac", ".opus", ".wma"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
LUT_EXT = {".cube"}
ALL_TYPES = ("Video müzik ve resim (*.mp4;*.mkv;*.mov;*.webm;*.flv;*.ts;*.avi;*.m4v;*.wmv;*.mp3;*.wav;*.m4a;*.aac;*.ogg;*.flac;*.png;*.jpg;*.jpeg;*.webp;*.gif;*.cube)",
             "Tüm dosyalar (*.*)")


def file_kind(path):
    ext = Path(path).suffix.lower()
    if ext in VIDEO_EXT:
        return "video"
    if ext in AUDIO_EXT:
        return "audio"
    if ext in IMAGE_EXT:
        return "image"
    if ext in LUT_EXT:
        return "lut"
    # uzantı tanınmazsa içine bak
    info = probe(path)
    if info["duration"] and info.get("width"):
        return "video" if info["duration"] > 0.5 else "image"
    if info["has_audio"]:
        return "audio"
    return None


def describe_file(path):
    if not path or not Path(path).exists():
        return {"error": "Dosya bulunamadı"}
    kind = file_kind(path)
    if not kind:
        return {"error": "Bu dosya türü desteklenmiyor: " + Path(path).name}
    out = {"path": str(path), "name": Path(path).name, "title": Path(path).stem, "kind": kind}
    if kind in ("video", "audio"):
        out["duration"] = probe(path)["duration"]
    return out


@app.post("/api/pick_any")
def api_pick_any():
    path = pick_file()
    if not path:
        return jsonify(path=None)
    return jsonify(describe_file(path))


@app.post("/api/donustur/pick")
def api_donustur_pick():
    files = []
    if WINDOW is not None:
        import webview
        kind = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or webview.OPEN_DIALOG
        r = WINDOW.create_file_dialog(kind, allow_multiple=True, file_types=ALL_TYPES)
        files = list(r or [])
    else:
        f = pick_file()
        files = [f] if f else []
    return jsonify(files=[donustur_info(f) for f in files])


def donustur_info(path):
    import convert
    p = Path(path)
    if not p.exists():
        return {"path": str(path), "name": p.name, "error": "Dosya bulunamadı"}
    kind = "video" if p.suffix.lower() == ".gif" else "image" if convert.is_image(p) else (file_kind(p) or "video")  # GIF: hareketli, MP4'e çevrilebilir
    i = convert.streams(p)
    return {"path": str(p), "name": p.name, "kind": kind, "size": p.stat().st_size, "dur": i["dur"],
            "w": i["w"], "h": i["h"], "v": i["v"], "a": i["a"]}


@app.post("/api/donustur/info")
def api_donustur_info():
    paths = (request.get_json(force=True) or {}).get("paths") or []
    return jsonify(files=[donustur_info(x) for x in paths[:200]])


@app.post("/api/donustur")
def api_donustur():
    import convert
    d = request.get_json(force=True) or {}
    files = [f for f in (d.get("files") or []) if Path(f).exists()]
    fmt = d.get("format") or "mp4"
    if not files:
        return jsonify(error="Dosya seç"), 400
    if fmt not in convert.FORMATS:
        return jsonify(error="Biçim seç"), 400
    o = d.get("opts") or {}
    save_settings({"donustur_ayar": {"format": fmt, **o}})
    title = Path(files[0]).stem[:30] + (f" +{len(files) - 1}" if len(files) > 1 else "")
    j = JOBS.start("donustur", f"Dönüştür → {convert.FORMATS[fmt][0][1:].upper()}: {title}", convert.job_convert, files, fmt, o)
    return jsonify(job=j.id)


# ================================================================ video arka plan silme
@app.post("/api/describe")
def api_describe():
    return jsonify(describe_file((request.get_json(force=True) or {}).get("path")))


@app.post("/api/upload")
def api_upload():
    """Sürükle-bırak yedek yolu: dosyayı programın klasörüne kopyalar."""
    from core import VERI
    f = request.files.get("file")
    if not f:
        return jsonify(error="Dosya gelmedi"), 400
    folder = VERI / "eklenen"
    folder.mkdir(exist_ok=True)
    name = safe_name(Path(f.filename).stem, 60) + Path(f.filename).suffix.lower()
    dest = folder / name
    i = 2
    while dest.exists():
        dest = folder / f"{Path(name).stem} ({i}){Path(name).suffix}"
        i += 1
    f.save(dest)
    return jsonify(describe_file(str(dest)))


def pick_file():
    if WINDOW is not None:
        import webview
        kind = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or webview.OPEN_DIALOG
        r = WINDOW.create_file_dialog(kind, file_types=ALL_TYPES)
        return r[0] if r else None
    return _tk_dialog(False)


def pick_folder():
    if WINDOW is not None:
        import webview
        kind = getattr(getattr(webview, "FileDialog", None), "FOLDER", None) or webview.FOLDER_DIALOG
        r = WINDOW.create_file_dialog(kind)
        return (r[0] if isinstance(r, (list, tuple)) else r) if r else None
    return _tk_dialog(True)


def _tk_dialog(folder):
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        if folder:
            r = filedialog.askdirectory()
        else:
            r = filedialog.askopenfilename(filetypes=[("Video, müzik, resim", "*.mp4 *.mkv *.mov *.webm *.flv *.ts *.avi *.m4v *.mp3 *.wav *.m4a *.ogg *.flac *.png *.jpg *.jpeg *.webp *.gif *.cube"), ("Tümü", "*.*")])
        root.destroy()
        return r or None
    except Exception:
        return None


@app.get("/api/koruma")
def api_koruma():
    return jsonify(guard.status())
