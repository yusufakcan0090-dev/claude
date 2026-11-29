"""B.E.K — Araçlar: konuşmayı temizle (yapay zekâ), toplu kalite artırma.
Ağır çekim, kalite hattında (enhance.process, "yavas" ayarı) yapılır."""
import shutil
import subprocess
import time
from pathlib import Path

import core
from core import FFMPEG, NO_WINDOW, CACHE, load_settings, safe_name, probe
import enhance

# güç: deep-filter'ın en fazla kısma miktarı (dB). 100 = tamamen sil
GUC = {"hafif": 12, "orta": 24, "tam": 100}
PARCA_SN = 300  # uzun seslerde bellek dolmasın: 5 dakikalık parçalar


def _out_folder():
    f = Path(load_settings().get("cikti_klasoru") or (Path.home() / "Videos"))
    f.mkdir(parents=True, exist_ok=True)
    return f


def _free_name(folder, stem, ext):
    out = folder / f"{stem}{ext}"
    i = 2
    while out.exists():
        out = folder / f"{stem}_{i}{ext}"
        i += 1
    return out


def _run(cmd, job):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=NO_WINDOW)
    job.procs.add(p)
    if job.paused:
        core.proc_pause(p, True)
    try:
        out, err = p.communicate()
    finally:
        job.procs.discard(p)
    if job.cancelled:
        raise RuntimeError("İptal edildi")
    return p.returncode, (err or b"").decode("utf-8", "replace")


def _has_video(path):
    """Gerçek görüntü akışı var mı (müzik dosyasındaki kapak resmi sayılmaz)."""
    from core import FFPROBE
    r = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_name:stream_disposition=attached_pic",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, creationflags=NO_WINDOW)
    return any(line.strip() and not line.strip().endswith(",1") for line in r.stdout.splitlines())


def job_konusma(job, path, opts=None):
    """Videodaki/sesteki konuşmayı yapay zekâyla temizler: uğultu, fan, rüzgâr, klavye, kalabalık sesi gider."""
    o = opts or {}
    path = Path(path)
    if not path.exists():
        raise RuntimeError("Dosya bulunamadı")
    info = probe(str(path))
    if not info.get("has_audio"):
        raise RuntimeError("Bu dosyada ses yok")
    exe = enhance.ensure_tool("deepfilter", job, 0.0, 0.08)
    work = CACHE / f"konusma_{job.id}"
    shutil.rmtree(work, ignore_errors=True)
    (work / "p").mkdir(parents=True)
    (work / "o").mkdir()
    try:
        job.set(0.09, "Ses ayrılıyor...")
        # deep-filter sadece 48 kHz WAV okur; uzun sesler parçalara bölünür
        code, err = _run([FFMPEG, "-y", "-i", str(path), "-vn", "-map", "0:a:0", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le",
                          "-f", "segment", "-segment_time", str(PARCA_SN), str(work / "p" / "%04d.wav")], job)
        parts = sorted((work / "p").glob("*.wav"))
        if code != 0 or not parts:
            raise RuntimeError("Ses ayrılamadı: " + err[-200:])
        lim = GUC.get(o.get("guc") or "tam", 100)
        for i, wav in enumerate(parts):
            job.set(0.12 + 0.75 * i / len(parts), f"Konuşma temizleniyor (yapay zekâ){f' · parça {i + 1}/{len(parts)}' if len(parts) > 1 else ''}...")
            cmd = [str(exe), "--compensate-delay", "--atten-lim-db", str(lim), "-o", str(work / "o"), str(wav)]
            if lim >= 100:
                cmd.insert(1, "--pf")
            code, err = _run(cmd, job)
            if code != 0 or not (work / "o" / wav.name).exists():
                raise RuntimeError("Konuşma temizlenemedi: " + err[-250:])
        lst = work / "liste.txt"
        lst.write_text("".join(f"file '{(work / 'o' / w.name).as_posix()}'\n" for w in parts), "utf-8")
        job.set(0.9, "Dosya yazılıyor...")
        is_video = _has_video(path)
        folder = _out_folder()
        if is_video:
            out = _free_name(folder, safe_name(path.stem, 60) + "_temiz_ses", ".mp4" if path.suffix.lower() not in (".mov", ".mkv") else path.suffix.lower())
            cmd = [FFMPEG, "-y", "-i", str(path), "-f", "concat", "-safe", "0", "-i", str(lst), "-map", "0:v:0", "-map", "1:a:0",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", *(["-movflags", "+faststart"] if out.suffix != ".mkv" else []), str(out)]
        else:
            ext = ".wav" if path.suffix.lower() == ".wav" else ".m4a"
            out = _free_name(folder, safe_name(path.stem, 60) + "_temiz_ses", ext)
            cmd = [FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), *(["-c:a", "pcm_s16le"] if ext == ".wav" else ["-c:a", "aac", "-b:a", "192k"]), str(out)]
        code, err = _run(cmd, job)
        if code != 0 or not out.exists():
            out.unlink(missing_ok=True)
            raise RuntimeError("Dosya yazılamadı: " + err[-250:])
        job.set(1, "Hazır! " + out.name)
        return {"path": str(out), "name": out.name}
    finally:
        shutil.rmtree(work, ignore_errors=True)


class _Alt:
    """Toplu işte her dosya için iş nesnesi: ilerleme genel çubuğun bir dilimine yazılır, gerisi asıl işe gider."""

    def __init__(self, job, lo, hi, label):
        self.__dict__["_j"] = job
        self.__dict__["_lo"], self.__dict__["_hi"], self.__dict__["_label"] = lo, hi, label
        self.__dict__["progress"] = 0.0
        self.__dict__["extra"] = {}

    def set(self, p=None, m=None):
        if p is not None:
            self.__dict__["progress"] = p
        j = self._j
        j.set(self._lo + (self._hi - self._lo) * (p if p is not None else self.progress), f"{self._label} · {m}" if m else None)

    def __getattr__(self, k):
        return getattr(self._j, k)

    def __setattr__(self, k, v):
        if k in ("extra", "eta_at", "progress", "set"):  # "set": kalite hattı kendi sarmalayıcısını koyar, asıl işe dokunmasın
            self.__dict__[k] = v
        else:
            setattr(self._j, k, v)


def job_toplu(job, paths, opts):
    """Birden fazla video/fotoğrafı Kalite ayarlarıyla sırayla işler. Biri hata verirse diğerlerine devam eder."""
    paths = [p for p in paths if p]
    if not paths:
        raise RuntimeError("Dosya seçilmedi")
    done, bad = [], []
    job.extra["toplu"] = {"toplam": len(paths), "biten": 0, "hata": 0}
    t0 = time.time()
    for i, p in enumerate(paths):
        if job.cancelled:
            raise RuntimeError("İptal edildi")
        name = Path(p).name
        sub = _Alt(job, i / len(paths), (i + 1) / len(paths), f"{i + 1}/{len(paths)} · {name}")
        try:
            o = dict(opts or {})
            o["bas"] = o["bit"] = 0  # her dosyanın tamamı
            r = enhance.process_image(sub, p, o) if enhance.is_image(p) else enhance.process(sub, p, o)
            done.append(r)
        except Exception as e:  # noqa: BLE001
            if job.cancelled:
                raise
            bad.append({"name": name, "hata": str(e)[:200]})
        job.extra["toplu"] = {"toplam": len(paths), "biten": len(done), "hata": len(bad)}
        el = time.time() - t0
        job.extra["eta"] = el / (i + 1) * (len(paths) - i - 1)
        job.eta_at = time.time()
    job.extra["sonuc"] = {"biten": done, "hatali": bad}
    msg = f"{len(done)} dosya hazır" + (f", {len(bad)} dosya yapılamadı" if bad else "")
    job.set(1, msg)
    if not done:
        raise RuntimeError("Hiçbir dosya işlenemedi: " + (bad[0]["hata"] if bad else ""))
    return {"path": done[-1]["path"], "name": msg, "dosyalar": done, "hatali": bad}
