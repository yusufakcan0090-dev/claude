"""Kalite Artır: yapay zekâ ile netleştirme/büyütme (Real-ESRGAN), akıcılaştırma (RIFE), gürültü ve blok giderme.

Real-ESRGAN ve RIFE "ncnn-vulkan" sürümleri NVIDIA, AMD ve Intel ekran kartlarında çalışır.
Uzun videolar disk dolmasın diye parça parça işlenir.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

import core
from core import BIN, CACHE, FFMPEG, NO_WINDOW, load_settings, probe, run, safe_name, proc_pause

AI = BIN / "ai"
IS_WIN = os.name == "nt"
EXE = ".exe" if IS_WIN else ""
TOOLS = {
    "realesrgan": {
        "url": ("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip" if IS_WIN
                else "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip"),
        "exe": "realesrgan-ncnn-vulkan" + EXE,
    },
    "realcugan": {
        "url": ("https://github.com/nihui/realcugan-ncnn-vulkan/releases/download/20220728/realcugan-ncnn-vulkan-20220728-windows.zip" if IS_WIN
                else "https://github.com/nihui/realcugan-ncnn-vulkan/releases/download/20220728/realcugan-ncnn-vulkan-20220728-ubuntu.zip"),
        "exe": "realcugan-ncnn-vulkan" + EXE,
    },
    "waifu2x": {  # anime/manga resimleri için: çizgileri kalınlaştırmaz, gri tonları ve taramaları korur
        "url": ("https://github.com/nihui/waifu2x-ncnn-vulkan/releases/download/20220728/waifu2x-ncnn-vulkan-20220728-windows.zip" if IS_WIN
                else "https://github.com/nihui/waifu2x-ncnn-vulkan/releases/download/20220728/waifu2x-ncnn-vulkan-20220728-ubuntu.zip"),
        "exe": "waifu2x-ncnn-vulkan" + EXE,
    },
    "rife": {
        "url": ("https://github.com/nihui/rife-ncnn-vulkan/releases/download/20221029/rife-ncnn-vulkan-20221029-windows.zip" if IS_WIN
                else "https://github.com/nihui/rife-ncnn-vulkan/releases/download/20221029/rife-ncnn-vulkan-20221029-ubuntu.zip"),
        "exe": "rife-ncnn-vulkan" + EXE,
    },    # yeni RIFE (v4.26 large, yedekleri v4.26 ve v4.25): en net ara kare; çalışmazsa sıradakine dönülür
    "rife4": {
        "url": ("https://raw.githubusercontent.com/yusufakcan0090-dev/claude/araclar/rife-bek-20251129L-windows.zip" if IS_WIN
                else "https://github.com/nihui/rife-ncnn-vulkan/releases/download/20221029/rife-ncnn-vulkan-20221029-ubuntu.zip"),
        "exe": "rife-ncnn-vulkan" + EXE,
        "model": "rife-v4.26-large" if IS_WIN else "rife-v4.6",
        "yedek": ("rife-v4.26", "rife-v4.25") if IS_WIN else (),
    },
}
# model -> (dosya adı, ölçek)
MODELS = {
    "gercek": ("realesrgan-x4plus", 4),          # gerçek görüntü, en iyi
    "hizli": ("realesr-animevideov3", 2),        # hızlı, videoya uygun
    "anime": ("realesrgan-x4plus-anime", 4),     # çizgi film / anime
    "anime_pro": ("realcugan", 2),               # Real-CUGAN: anime için en iyi (çizgiler temiz ve keskin)
    "ultra": ("ultrasharp-4x", 4),               # 4x-UltraSharp: gerçek görüntüde en keskin
    "dogal": ("remacri-4x", 4),                  # Remacri: keskin ama doğal doku
    "hifi": ("high-fidelity-4x", 4),             # aslına en sadık
}
EXTRA_MODELS = {"ultrasharp-4x", "remacri-4x", "high-fidelity-4x", "4xHFA2k", "4xNomos8kSC", "4x_NMKD-Siax_200k", "4xLSDIRplusC"}
EXTRA_URL = "https://raw.githubusercontent.com/upscayl/upscayl/main/resources/models/{}"
CUSTOM_URL = "https://raw.githubusercontent.com/upscayl/custom-models/main/models/{}"
CUSTOM_MODELS = {"4xHFA2k", "4xNomos8kSC", "4x_NMKD-Siax_200k", "4xLSDIRplusC"}
# serbest ayar: motor seçimi (boş = otomatik)
ANIME_MOTOR = {"hfa2k": "4xHFA2k"}
GERCEK_MOTOR = {"nomos": "4xNomos8kSC", "siax": "4x_NMKD-Siax_200k", "lsdir": "4xLSDIRplusC"}


def ensure_model(name, job=None, lo=0.0, hi=0.05):
    """Ek yapay zekâ modellerini (UltraSharp, Remacri...) Real-ESRGAN'ın model klasörüne indirir."""
    if name not in EXTRA_MODELS:
        return
    exe = ensure_tool("realesrgan", job, lo, lo)
    md = exe.parent / "models"
    md.mkdir(exist_ok=True)
    for ext in ("param", "bin"):
        f = md / f"{name}.{ext}"
        if not f.exists() or f.stat().st_size < 1000:
            _download((CUSTOM_URL if name in CUSTOM_MODELS else EXTRA_URL).format(f"{name}.{ext}"), f, job, lo, hi, f"Yapay zekâ modeli indiriliyor ({name})")


def ai_tool(o):
    """Seçilen modele göre (araç adı, model, ölçek)."""
    k = float(o.get("_k") or 2)  # gereken büyütme (çıkış / kaynak)
    if o.get("model") == "anime_pro" and ANIME_MOTOR.get(o.get("anime_motor") or ""):
        return "realesrgan", ANIME_MOTOR[o["anime_motor"]], 4
    if o.get("model") == "ultra" and GERCEK_MOTOR.get(o.get("gercek_motor") or ""):
        return "realesrgan", GERCEK_MOTOR[o["gercek_motor"]], 4
    if o.get("model") == "anime_pro":
        if o.get("_img"):  # fotoğraf/resim: Waifu2x CUnet (en detaylı, taramaları ve gri tonları korur)
            return "waifu2x", "models-cunet", 2 if k <= 2.05 else 4
        return "realcugan", "models-pro", 2 if k <= 2.05 else 3
    name, sc = MODELS.get(o.get("model"), MODELS["hizli"])
    if o.get("model") == "hizli":
        sc = 2 if k <= 2.05 else 3 if k <= 3.05 else 4
    return "realesrgan", name, sc


def ai_cmd(o, inp, out, fmt=None):
    """Yapay zekâ büyütme komutu (Real-ESRGAN ya da Real-CUGAN). Dönen: (komut, çalışma klasörü)."""
    tool, model, sc = ai_tool(o)
    if tool != "realesrgan":
        ensure_tool(tool)
    ensure_model(model)
    exe = tool_path(tool)
    if tool == "realcugan":
        g = int(o.get("gurultu") or 0)
        # models-pro: 0 = gürültü giderme yok (en keskin), -1 = korumacı, 3 = güçlü gürültü giderme
        noise = 0 if g < 15 else -1 if g < 55 else 3
        cmd = [str(exe), "-i", str(inp), "-o", str(out), "-n", str(noise), "-s", str(sc), "-m", model]
    elif tool == "waifu2x":
        g = int(o.get("gurultu") or 0)
        # -1 = gürültü temizleme yok (taramalar korunur), 0/1/2 = hafif/orta/güçlü
        noise = -1 if g < 20 else 0 if g < 45 else 1 if g < 75 else 2
        cmd = [str(exe), "-i", str(inp), "-o", str(out), "-n", str(noise), "-s", str(sc), "-m", str(exe.parent / model)]
        if o.get("_final"):
            cmd += ["-x"]  # son kayıtta TTA: 8 yönlü işleyip birleştirir, daha temiz (biraz yavaş)
    else:
        cmd = [str(exe), "-i", str(inp), "-o", str(out), "-n", model, "-s", str(sc)]
    if fmt:
        cmd += ["-f", fmt]
    import guard
    tile = int(o.get("tile") or 0) or guard.ai_tile()
    if tile:
        cmd += ["-t", str(tile)]
    j = guard.ai_threads()
    if j:
        cmd += ["-j", j]
    return cmd, str(exe.parent)
DEFAULT = {"model": "hizli", "olcek": 2, "hedef": "x2", "keskin": 65, "gurultu": 25, "blok": True,
           "parlak": 0, "kontrast": 0, "doygun": 0, "fps": "kaynak", "fps_ai": True,
           # yüz
           "yuz": False, "yuz_guc": 70, "yuz_model": "gfpgan",
           # gelişmiş netlik
           "ai_guc": 100, "detay": 35, "yumusat": 25, "bant": False, "titreme": 30, "kayipsiz": False,
           # renk ve görüntü
           "sicaklik": 0, "golge": 0, "parlak_alan": 0, "gamma": 0, "vinyet": 0, "gren": 0, "oto_renk": False,
           # çıktı ve ses
           "kalite": "yuksek", "codec": "h264", "foto_bicim": "png", "bicim": "kaynak", "bas": 0, "bit": 0, "ses_temizle": False, "ses_dengele": False, "ses": True,
           # serbest ayar
           "ozel_w": 1920, "ozel_h": 0, "ozel_fps": 60, "crf_ozel": False, "crf": 16, "enc_hiz": "", "ses_kbps": 192, "tile": 0, "bit10": False, "supersample": True, "anime_motor": "", "gercek_motor": ""}
FACE_URLS = {"gfpgan": "https://huggingface.co/Neus/GFPGANv1.4/resolve/main/GFPGANv1.4.onnx",
             "codeformer": "https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/codeformer.onnx",
             "yunet": "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"}
CHUNK = 240  # bir seferde işlenen kare (disk dolmasın)
OVERLAP = 6  # RIFE: parça sonuna eklenen kare (geçişte takılma olmasın)
RIFE_V = 6  # ara kare yöntemi sürümü (değişince yarım işlerin parçaları yeniden yapılır)
# ekran kartı belleği: RIFE bu boyuttan büyük karelerde belleği yetmeyince hata vermeden SİYAH kare üretiyor.
# Çıktı bundan büyükse ara kareler önce küçük (kaynak) boyutta üretilir, sonra yapay zekâ hepsini birlikte büyütür.
RIFE_MAX_PIX = 3840 * 2160  # 4K ve altı eskisi gibi (bu bilgisayarlarda çalışıyor); 8K gibi büyükler küçük boyut yöntemiyle
RIFE_BATCH = 480  # RIFE bir seferde en fazla bu kadar kare üretir (disk dolmasın)


def _frame_diffs(d, X, count):
    """Ardışık kareler arası fark (0-1). Küçük gri kopyalar üzerinden, hızlı."""
    import numpy as np
    p = subprocess.run([FFMPEG, "-v", "error", "-i", str(d / f"%08d.{X}"), "-frames:v", str(count), "-vf", "scale=64:36:flags=area,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True, creationflags=NO_WINDOW)
    a = np.frombuffer(p.stdout, np.uint8)
    k = len(a) // 2304
    if k < 2:
        return [1.0] * max(0, count - 1), None
    a = a[:k * 2304].reshape(k, 2304).astype(np.float32) / 255
    df = np.abs(np.diff(a, axis=0)).mean(axis=1).tolist()
    return (df + [1.0] * count)[:count - 1], a


# DUP = 0: tekrar eden kareler atlanmaz, her kare çifti arasına ara kare konur, kaynaktaki duruşlar duruş kalır
# (Topaz ile aynı yöntem; tekrarları atlayıp değişimi duruşa yaymak edit ritmini bozup takılma gibi görünüyordu)
DUP, CUT_HARD, CUT_MIN = 0.0, 0.36, 0.10  # sahne değişimi eşiği (Topaz ile ölçülerek: 102 geçişin 101inde aynı karar)


def rife_plan(diffs, total, n, start, mult, small=None):
    """Hangi çıkış karesi nereden gelir.
    diffs[i]: kare i ile i+1 farkı. total: eldeki kare (n + ek). n: bu parçanın karesi. start: parçanın ilk karesi (genel).
    Dönen: (anchors, F, items). anchors: RIFE'a verilecek gerçek kare sırası; items: her çıkış için
    ("src", kare) ya da ("rife", sıra) — sıra RIFE çıkışındaki 1'den başlayan numara."""
    import math
    # tekrar eden kareler (animede 2'şer/3'er çizim) atlanır: hareket eşit hızda olur
    # tekrar kontrolü son çapa kareye göre yapılır: yavaş zoom/kayma gibi küçük ama süren hareketler donmaz
    def same(i, j):
        if small is not None and i < len(small) and j < len(small):
            return float(abs(small[i] - small[j]).mean()) < DUP
        return all(diffs[k] < DUP for k in range(min(i, j), max(i, j)))
    anchors = [0]
    for i in range(1, total):
        if not same(anchors[-1], i):
            if i - anchors[-1] > 3:  # 2'şer/3'er çizim değil (duruş ya da çok yavaş hareket): her kare kullanılır
                anchors.extend(range(anchors[-1] + 1, i))
            anchors.append(i)
    if total - 1 > anchors[-1]:
        anchors.append(total - 1)
    # sallama / titreme / flaş: görüntü bir önceki duruma geri dönüyorsa (A,A,B,B,A...) tekrarlar çizim değil,
    # efektin ritmidir: o bölgede her kare kullanılır, yoksa sert hareket yayılır ve takılıyormuş gibi görünür
    osc = set()
    for j in range(len(anchors) - 2):
        if anchors[j + 1] - anchors[j] > 1 or anchors[j + 2] - anchors[j + 1] > 1:
            if same(anchors[j], anchors[j + 2]) and not same(anchors[j], anchors[j + 1]):
                osc.update((j, j + 1))
    if osc:
        full = [anchors[0]]
        for j in range(len(anchors) - 1):
            if j in osc:
                full.extend(range(anchors[j] + 1, anchors[j + 1]))
            full.append(anchors[j + 1])
        anchors = full

    # sahne geçişi / flaş: ani sıçrama. Kurgudaki bulanıklık ve yavaş geçişler kesme sayılmaz
    def is_cut(i):  # kare i-1 -> i
        d = diffs[i - 1]
        if d >= CUT_HARD:
            return True
        if d < CUT_MIN:
            return False
        near = [diffs[j] for j in range(max(0, i - 4), min(len(diffs), i + 3)) if j != i - 1]
        return d >= 3.5 * max(near or [0])
    cuts = [is_cut(anchors[j + 1]) for j in range(len(anchors) - 1)]
    # aynı kare çifti: sadece birebir aynıysa RIFE atlanır (yavaş hareket asla dondurulmaz)
    holds = [anchors[j + 1] - anchors[j] == 1 and diffs[anchors[j]] < 0.0004 for j in range(len(anchors) - 1)]
    items = []
    k0 = math.ceil(start * mult - 1e-6)
    k1 = math.ceil((start + n) * mult - 1e-6)
    import bisect
    for k in range(k0, k1):
        s = min(k / mult - start, total - 1)
        if len(anchors) < 2:
            items.append(("src", min(total - 1, int(math.floor(s + .5)))))
            continue
        j = max(0, min(len(anchors) - 2, bisect.bisect_right(anchors, s) - 1))
        pa, pb = anchors[j], anchors[j + 1]
        u = max(0.0, min(1.0, (s - pa) / (pb - pa)))
        if u < 1e-6 or holds[j]:
            items.append(("src", pa))
        elif u > 1 - 1e-6:
            items.append(("src", pb))
        elif cuts[j]:  # kesmede karıştırma yok: en yakın gerçek kare
            items.append(("src", min(total - 1, int(math.floor(s + .5)))))
        else:
            items.append(("ara", j, u))
    return anchors, items


def rife_steps(mult, g):
    """g kare aralıklı çiftler için RIFE bölme sayısı: ara kareler doğru zamana düşsün, iki kez aynı kare çıkmasın."""
    import math
    from fractions import Fraction
    p = Fraction(mult).limit_denominator(100).numerator  # çıkış kareleri kaynakta 1/p adımlarla düşer

    def err(c):  # en kötü zaman hatası, çıkış karesi cinsinden
        n = p * g
        return max(abs(m * c / n - math.floor(m * c / n + .5)) for m in range(min(n, 400))) * g * mult / c
    lo = max(2, math.ceil(mult * g - 1e-6))  # çıkış karesinden az bölme olursa aynı kare iki kez çıkar
    cs = list(range(lo, max(17, min(64, lo * 6)) + 1))
    for c in cs:  # tam zamanlı (hatasız) en küçük bölme
        if err(c) < .02:
            return c
    return min(cs, key=lambda c: (round(err(c), 3), c))  # olmazsa en az hatalı


def _rife_chunk(job, tools, cur, work, X, QV, start, n, total, mult, height, sp, msg):
    """Bir parçanın karelerinden hedef FPS'e eşit aralıklı kareler üretir. Dönen: çıkış klasörü."""
    import math
    diffs, small = _frame_diffs(cur, X, total)
    anchors, items = rife_plan(diffs, total, n, start, mult, small)
    rin, rout, dout = work / "rin", work / "rout", work / "fps"
    for d in (rin, rout, dout):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir()
    src_of = lambda fr: cur / f"{min(total - 1, max(0, fr)) + 1:08d}.{X}"  # noqa: E731

    def put(src, i):
        dst = dout / f"{i + 1:08d}.{X}"
        try:
            os.link(src, dst)
        except Exception:
            shutil.copyfile(src, dst)
    # ara kareler: çiftler aralık boyuna göre gruplanır, her grup kendi bölme sayısıyla tek seferde işlenir
    need = {}  # (g) -> {(j, q): [çıkış sırası]}
    for i, it in enumerate(items):
        if it[0] == "src":
            put(src_of(it[1]), i)
            continue
        _, j, u = it
        g = anchors[j + 1] - anchors[j]
        F = rife_steps(mult, g)
        q = int(math.floor(u * F + .5))
        if q <= 0 or q >= F:
            put(src_of(anchors[j] if q <= 0 else anchors[j + 1]), i)
            continue
        need.setdefault(g, {}).setdefault((j, q), []).append(i)
    total_work = sum(len({j for j, _ in d}) * 2 * rife_steps(mult, g) for g, d in need.items()) or 1
    done_work = 0
    for g, want_map in need.items():
        F = rife_steps(mult, g)
        # girdi dizisi: bu gruptaki çiftlerin kareleri (bitişik çiftler kareyi paylaşır)
        seq, pos = [], {}
        for j in sorted({j for j, _ in want_map}):
            if not (seq and seq[-1] == anchors[j]):
                seq.append(anchors[j])
            pos[j] = len(seq) - 1
            seq.append(anchors[j + 1])
        # disk dolmasın: dizi parçalara bölünür (her parçada en fazla ~480 kare üretilir)
        B = max(2, RIFE_BATCH // F)
        s0 = 0
        while s0 < len(seq) - 1:
            s1 = min(len(seq) - 1, s0 + B)
            here = {k: v for k, v in want_map.items() if s0 <= pos[k[0]] < s1}
            if here:
                for d in (rin, rout):
                    shutil.rmtree(d, ignore_errors=True)
                    d.mkdir()
                for i2, fr in enumerate(seq[s0:s1 + 1]):
                    try:
                        os.link(src_of(fr), rin / f"{i2 + 1:08d}.{X}")
                    except Exception:
                        shutil.copyfile(src_of(fr), rin / f"{i2 + 1:08d}.{X}")
                want = (s1 - s0 + 1) * F
                lo, hi = sp[0] + (sp[1] - sp[0]) * done_work / total_work, sp[0] + (sp[1] - sp[0]) * min(1, (done_work + want) / total_work)
                err = ""
                for exe, model in tools:
                    shutil.rmtree(rout, ignore_errors=True)
                    rout.mkdir()
                    cmd = [str(exe), "-i", str(rin), "-o", str(rout), "-m", model, "-n", str(want), "-f", f"%08d.{X}"]
                    if height > 1500:
                        cmd.append("-u")  # büyük karelerde hızlı harekette daha doğru
                    code, err = _run_watch(cmd, job, rout, want, lo, hi, msg, cwd=str(exe.parent))
                    if code == 0 and _count(rout) >= want - 1:
                        if not _rife_black(rout, rin, X, F, s1 - s0):
                            break
                        err = "ara kareler siyah çıktı (ekran kartı belleği yetmedi)"
                        print("[kalite] RIFE siyah kare üretti:", model, file=sys.stderr, flush=True)
                else:
                    if "siyah" in err:
                        raise RifeBlack(err)
                    raise RuntimeError("Akıcılaştırma (RIFE) başarısız: " + err[-250:])
                done_work += want
                for (j, q), outs in here.items():
                    f = rout / f"{(pos[j] - s0) * F + q + 1:08d}.{X}"
                    if not f.exists():  # beklenmedik: en yakın gerçek kare
                        f = src_of(anchors[j] if q * 2 < F else anchors[j + 1])
                    for i in outs:
                        put(f, i)
            s0 = s1
    for d in (rin, rout):
        shutil.rmtree(d, ignore_errors=True)
    return dout


def _means(files):
    """Karelerin ortalama parlaklığı (0-255), küçük kopyalardan."""
    import numpy as np
    out = []
    for f in files:
        p = subprocess.run([FFMPEG, "-v", "error", "-i", str(f), "-vf", "scale=32:32:flags=area,format=gray", "-f", "rawvideo", "-"],
                           capture_output=True, creationflags=NO_WINDOW)
        a = np.frombuffer(p.stdout, np.uint8)
        out.append(float(a.mean()) if len(a) else -1.0)
    return out


def _rife_black(rout, rin, X, F, pairs):
    """RIFE belleği yetmeyince hata vermeden siyah ara kare üretir: birkaç ara kareyi iki yanındaki gerçek karelerle karşılaştırır."""
    try:
        picks = sorted({0, pairs // 2, max(0, pairs - 1)})
        for j in picks:
            q = max(1, F // 2)
            mid = rout / f"{j * F + q + 1:08d}.{X}"
            a, b = rin / f"{j + 1:08d}.{X}", rin / f"{j + 2:08d}.{X}"
            if not (mid.exists() and a.exists() and b.exists()):
                continue
            ma, mb, mm = _means([a, b, mid])
            if min(ma, mb) > 24 and mm < 0.35 * min(ma, mb):
                return True
    except Exception:
        pass
    return False


class RifeBlack(RuntimeError):
    """RIFE ekran kartı belleği yetmediği için siyah kare üretti."""


def _rife_tools(job, state):
    """Kullanılacak RIFE'lar sırayla [(exe, model)]: v4.26 large, yedekler v4.26 ve v4.25, en son eski v4.6.
    Yarım kalan iş hangi modelle başladıysa onunla bitirilir (parçalar birbirini tutsun)."""
    out = []
    t = TOOLS["rife4"]
    try:
        exe = ensure_tool("rife4", job, 0.04, 0.06)
    except Exception:
        exe = tool_path("rife4")  # yeni paket inmediyse eldeki eski paketle devam
    if exe:
        for m in (t.get("model"), *(t.get("yedek") or ())):
            if m and (exe.parent / m).is_dir() and (exe, m) not in out:
                out.append((exe, m))
    try:
        out.append((ensure_tool("rife", job, 0.04, 0.06), "rife-v4.6"))
    except Exception:
        pass
    if state and state.get("use_rife"):
        first = state.get("rife_model") or "rife-v4.25"  # eski yarım işler v4.25 ile başlamıştı
        out.sort(key=lambda x: x[1] != first)
    return out


def _fr(x):
    """FPS'i ffmpeg'e tam kesir olarak ver (90000/1001 gibi): dosyaya standart zaman ölçeği yazılır,
    oynatıcılar kareleri eşit aralıkla gösterir (89.9101 gibi küsurat bazı oynatıcılarda takılma yapıyordu)."""
    from fractions import Fraction
    f = Fraction(float(x)).limit_denominator(1001)
    return f"{f.numerator}/{f.denominator}" if abs(float(f) - float(x)) < 1e-6 else f"{float(x):.6f}"


def settings(s=None):
    o = dict(DEFAULT)
    o.update(load_settings().get("kalite_ayar") or {})
    o.update(s or {})
    return o


# ---------------------------------------------------------------- araçlar
def tool_path(name, need_model=False):
    d = AI / name
    if not d.exists():
        return None
    for p in d.rglob(TOOLS[name]["exe"]):
        if need_model and TOOLS[name].get("model") and not (p.parent / TOOLS[name]["model"]).is_dir():
            return None  # eski paket: yeni model yok, yeniden indirilsin
        return p
    return None


def ensure_tool(name, job=None, lo=0.0, hi=0.05):
    p = tool_path(name, need_model=True)
    if p:
        return p
    from curl_cffi import requests as creq
    AI.mkdir(parents=True, exist_ok=True)
    if TOOLS[name].get("raw"):  # zip değil, doğrudan program dosyası
        dest = AI / name / TOOLS[name]["exe"]
        _download(TOOLS[name]["url"], dest, job, lo, hi, f"Yapay zekâ aracı indiriliyor ({name}, ilk seferlik)")
        if not IS_WIN:
            dest.chmod(0o755)
        return dest
    z = AI / (name + ".zip")
    if job:
        job.set(lo, f"Yapay zekâ aracı indiriliyor ({name}, ilk seferlik)...")
    r = creq.get(TOOLS[name]["url"], stream=True, timeout=300, allow_redirects=True)
    try:
        r.raise_for_status()
        total = int(r.headers.get("content-length") or 0)
        got = 0
        with open(z, "wb") as f:
            for chunk in r.iter_content():
                f.write(chunk)
                got += len(chunk)
                if job and total:
                    job.set(lo + (hi - lo) * got / total, f"Yapay zekâ aracı indiriliyor ({name}) %{int(got * 100 / total)}")
    finally:
        r.close()
    with zipfile.ZipFile(z) as zf:
        zf.extractall(AI / name)
    z.unlink(missing_ok=True)
    p = tool_path(name)
    if not p:
        raise RuntimeError(f"{name} kurulamadı")
    if not IS_WIN:
        p.chmod(0o755)
    return p


def _download(url, dest, job=None, lo=0.0, hi=0.05, label="indiriliyor"):
    from curl_cffi import requests as creq
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    r = creq.get(url, stream=True, timeout=600, allow_redirects=True)
    try:
        r.raise_for_status()
        total = int(r.headers.get("content-length") or 0)
        got = 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_content():
                f.write(chunk)
                got += len(chunk)
                if job and total:
                    job.set(lo + (hi - lo) * got / total, f"{label} %{int(got * 100 / total)}")
    finally:
        r.close()
    if tmp.stat().st_size < 10000:
        tmp.unlink(missing_ok=True)
        raise RuntimeError("İndirme başarısız: " + url)
    tmp.replace(dest)


def _venv_python():
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe" and (exe.parent / "python.exe").exists():
        return str(exe.parent / "python.exe")
    return str(exe)


def ensure_ort(job=None, lo=0.0):
    """Yapay zekâ modelleri için paketler: OpenCV + (Windows'ta) DirectML'li onnxruntime. Dönen: (python, ort_klasörü|None)."""
    ortdir = AI / "yuz" / "ort"
    py = _venv_python()
    try:
        import cv2  # noqa: F401
    except Exception:
        if job:
            job.set(lo, "Yapay zekâ paketleri kuruluyor (ilk seferlik)...")
        r = run([py, "-m", "pip", "install", "opencv-python-headless", "--disable-pip-version-check", "-q"], timeout=900)
        if r.returncode != 0:
            raise RuntimeError("Paket kurulamadı: " + (r.stderr or "")[-200:])
    if IS_WIN and not (ortdir / "onnxruntime").exists():
        if job:
            job.set(lo, "Ekran kartı (DirectML) desteği kuruluyor (ilk seferlik)...")
        r = run([py, "-m", "pip", "install", "onnxruntime-directml", "--no-deps", "--target", str(ortdir), "--disable-pip-version-check", "-q"], timeout=900)
        if r.returncode != 0:
            shutil.rmtree(ortdir, ignore_errors=True)  # yoksa işlemciyle çalışır
    if not IS_WIN:
        try:
            import onnxruntime  # noqa: F401
        except Exception:
            run([py, "-m", "pip", "install", "onnxruntime", "--disable-pip-version-check", "-q"], timeout=900)
    return py, (ortdir if (ortdir / "onnxruntime").exists() else None)


def ensure_face(job=None, lo=0.0, hi=0.06, model="gfpgan"):
    """Yüz netleştirme için model ve paketler (ilk seferde ~350 MB)."""
    d = AI / "yuz"
    gfp = d / ("codeformer.onnx" if model == "codeformer" else "GFPGANv1.4.onnx")
    yun, ortdir = d / "yunet.onnx", d / "ort"
    py = _venv_python()
    try:
        import cv2  # noqa: F401
    except Exception:
        if job:
            job.set(lo, "Yüz netleştirme paketleri kuruluyor (ilk seferlik)...")
        r = run([py, "-m", "pip", "install", "opencv-python-headless", "--disable-pip-version-check", "-q"], timeout=900)
        if r.returncode != 0:
            raise RuntimeError("Yüz paketi kurulamadı: " + (r.stderr or "")[-200:])
    if IS_WIN and not (ortdir / "onnxruntime").exists():
        if job:
            job.set(lo, "Ekran kartı (DirectML) desteği kuruluyor (ilk seferlik)...")
        r = run([py, "-m", "pip", "install", "onnxruntime-directml", "--no-deps", "--target", str(ortdir), "--disable-pip-version-check", "-q"], timeout=900)
        if r.returncode != 0:
            shutil.rmtree(ortdir, ignore_errors=True)  # yoksa işlemciyle çalışır
    if not yun.exists():
        _download(FACE_URLS["yunet"], yun, job, lo, lo + (hi - lo) * .1, "Yüz bulucu indiriliyor")
    if not gfp.exists():
        _download(FACE_URLS["codeformer" if model == "codeformer" else "gfpgan"], gfp, job, lo + (hi - lo) * .1, hi,
                  "Yüz netleştirme modeli indiriliyor (~" + ("380" if model == "codeformer" else "340") + " MB)")
    return py, gfp, yun, (ortdir if (ortdir / "onnxruntime").exists() else None)


def face_cmd(target, strength, model="gfpgan"):
    py, gfp, yun, ortdir = ensure_face(model=model)
    return [py, str(Path(__file__).with_name("face_worker.py")), str(target), str(int(strength)), str(gfp), str(yun), str(ortdir or "")]


_AI_OK = None


def ai_works(job=None):
    """Bu bilgisayarın ekran kartında yapay zekâ (Vulkan) çalışıyor mu? Bir kez dener."""
    global _AI_OK
    if _AI_OK is not None:
        return _AI_OK
    try:
        exe = ensure_tool("realesrgan", job)
        d = CACHE / "ai_test"
        d.mkdir(parents=True, exist_ok=True)
        src, out = d / "t.png", d / "o.png"
        run([FFMPEG, "-y", "-f", "lavfi", "-i", "testsrc2=s=64x64", "-frames:v", "1", str(src)])
        r = run([str(exe), "-i", str(src), "-o", str(out), "-n", "realesr-animevideov3", "-s", "2"], cwd=str(exe.parent), timeout=120)
        _AI_OK = out.exists() and out.stat().st_size > 0
        if not _AI_OK:
            print("[kalite] yapay zekâ testi başarısız:", (r.stderr or r.stdout)[-400:], file=sys.stderr, flush=True)
    except Exception as e:
        print("[kalite] yapay zekâ testi hata:", e, file=sys.stderr, flush=True)
        _AI_OK = False
    return _AI_OK


# ---------------------------------------------------------------- filtreler
def out_size(w, h, o):
    """Çıkış boyutu: biçim (Reels 9:16 vb.) seçildiyse o şekilde, yoksa videonun kendi şekli."""
    b = o.get("bicim") or "kaynak"
    if str(o.get("hedef")) == "ozel":
        return target_size(w, h, "ozel", o)
    if b == "kaynak":
        return target_size(w, h, o.get("hedef", "1080"))
    hd = str(o.get("hedef"))
    short = {"720": 720, "1080": 1080, "1440": 1440, "2160": 2160, "4320": 4320}.get(hd) or (min(w, h) * (int(hd[1]) if hd in ("x2", "x3", "x4") else 1) if hd in ("kaynak", "x2", "x3", "x4") else 1080)
    rw, rh = {"9:16k": (9, 16), "9:16b": (9, 16), "4:5k": (4, 5), "4:5b": (4, 5), "1:1k": (1, 1), "1:1b": (1, 1)}.get(b, (9, 16))
    W, H = short, round(short * rh / rw)
    return W - W % 2, H - H % 2


def target_size(w, h, hedef, o=None):
    if str(hedef) == "ozel":  # serbest çözünürlük: genişlik ya da yükseklik boşsa oran korunur
        o = o or {}
        try:
            ow, oh = int(o.get("ozel_w") or 0), int(o.get("ozel_h") or 0)
        except (TypeError, ValueError):
            ow = oh = 0
        if ow <= 0 and oh <= 0:
            return w - w % 2, h - h % 2
        if ow <= 0:
            ow = round(w * oh / h)
        if oh <= 0:
            oh = round(h * ow / w)
        ow, oh = max(64, min(16384, ow)), max(64, min(16384, oh))
        return ow - ow % 2, oh - oh % 2
    if hedef == "kaynak":
        return w - w % 2, h - h % 2
    if str(hedef) in ("x2", "x3", "x4"):
        k = int(str(hedef)[1])
        return min(16384, w * k) // 2 * 2, min(16384, h * k) // 2 * 2
    short = {"720": 720, "1080": 1080, "1440": 1440, "2160": 2160, "4320": 4320}.get(str(hedef), 1080)
    if w >= h:
        nh = short
        nw = round(w * nh / h)
    else:
        nw = short
        nh = round(h * nw / w)
    return nw - nw % 2, nh - nh % 2


_FILTERS = None


def _has_filter(name):
    """Bu FFmpeg'de filtre var mı (bir kez sorulur)."""
    global _FILTERS
    if _FILTERS is None:
        try:
            _FILTERS = {ln.split()[1] for ln in (run([FFMPEG, "-hide_banner", "-filters"]).stdout or "").splitlines() if len(ln.split()) > 2}
        except Exception:
            _FILTERS = set()
    return name in _FILTERS


def _has_zscale():
    return _has_filter("zscale")


def src_fix(info):
    """Kaynağı düzeltir: kare olmayan pikseller kare yapılır, HDR (iPhone vb.) normal renge çevrilir (soluk çıkmasın).
    Telefonun "döndür" bilgisini FFmpeg kendisi uygular."""
    f = []
    if info.get("sar"):
        f.append("scale=trunc(iw*sar/2)*2:ih,setsar=1")
    if info.get("hdr") and _has_zscale():
        f.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=mobius:desat=0,"
                 "zscale=t=bt709:m=bt709:r=tv,format=yuv444p")
    return f


def pre_filters(o):
    f = []
    if o.get("_img") and o.get("model") == "anime_pro" and o.get("model") != "klasik":
        return f  # Waifu2x JPEG gürültüsünü kendisi temizler; ek filtre taramaları ve gri tonları siler
    if o.get("blok"):
        # spp: sıkıştırma karelerini (8x8 blok) ve kenar kirliliğini gerçekten temizler (deblock çok zayıf kalıyordu).
        # Ölçüldü: bozuk kaynakta +0.5-2 dB, temiz kaynakta fark gözle görülmez. FFmpeg'de yoksa eski yöntem
        f.append("spp=quality=3:qp=8" if _has_filter("spp") else "deblock=filter=strong:block=8")
    g = int(o.get("gurultu") or 0)
    if o.get("model") == "anime_pro":
        g = g // 3  # Real-CUGAN gürültüyü kendisi temizliyor; çift temizlik çizgileri bulanıklaştırmasın
    if g > 0:
        ls = 1 + g / 100 * 7
        f.append(f"hqdn3d={ls:.1f}:{ls * .75:.1f}:{ls * 1.5:.1f}:{ls * 1.1:.1f}")
    return f


def sharpen(k, pix="yuv420p"):
    """Keskinlik (0-100): kenar maskeli, iki ölçekli keskinleştirme.
    Sadece çizgi ve kenarlar keskinleşir; düz yerlerde gürültü ve kumlanma büyümez, renklerde hale oluşmaz."""
    s = max(0, min(100, int(k))) / 100
    f = [f"cas=strength={0.25 + 0.65 * s:.2f}"]  # genel, uyarlanabilir netlik
    big, small = 0.4 + 2.6 * s, 0.2 + 1.3 * s   # orta kalınlıkta çizgiler + ince detay (sadece parlaklık kanalı)
    f.append(f"format={pix},split[ks0][ks1];[ks1]split[ks2][ks3];"
             f"[ks2]unsharp=7:7:{big:.2f}:3:3:0,unsharp=3:3:{small:.2f}:3:3:0[ksh];"
             f"[ks3]sobel=planes=1:scale={1.5 + 3.5 * s:.2f},gblur=sigma=1.2:planes=1[ksm];"
             "[ks0][ksh][ksm]maskedmerge=planes=1")
    return f


def deflicker(o):
    """Yapay zekânın kareden kareye kıpırdayan detaylarını yumuşatır (sadece zamanda, hareketi bulanıklaştırmaz)."""
    t = int(o.get("titreme") or 0)
    if t <= 0:
        return []
    v = 1 + t / 100 * 6
    return [f"hqdn3d=0:0:{v:.1f}:{v:.1f}"]


def post_filters(o, W, H):
    b = o.get("bicim") or "kaynak"
    # süper örnekleme: netleştirme hedefin 2 katı boyutta yapılır, sonra kaliteli küçültülür.
    # çizgiler pürüzsüz kalır (testere dişi / basamak olmaz), ince çizgiler kopmaz.
    ss = 1.0
    anime = o.get("model") == "anime_pro"
    if o.get("supersample") or anime:  # Anime modelinde hep açık: güçlü netlikte hale ve basamak olmasın
        ss = min(2.0, 8192 / max(W, H), (3840 * 2160 * 2 / max(1, W * H)) ** 0.5)
        if ss < 1.25:
            ss = 1.0
    SW, SH = (int(W * ss) // 2 * 2, int(H * ss) // 2 * 2) if ss > 1 else (W, H)
    if b.endswith("k"):  # ekranı doldur (kenarlardan kırp)
        f = [f"scale={SW}:{SH}:force_original_aspect_ratio=increase:flags=lanczos,crop={SW}:{SH},setsar=1"]
    elif b.endswith("b"):  # bulanık arka plan + video ortada
        f = [f"split[kqa][kqb];[kqa]scale={SW}:{SH}:force_original_aspect_ratio=increase,crop={SW}:{SH},boxblur=24:3,eq=brightness=-0.06[kqbg];"
             f"[kqb]scale={SW}:{SH}:force_original_aspect_ratio=decrease:flags=lanczos[kqfg];[kqbg][kqfg]overlay=(W-w)/2:(H-h)/2,setsar=1"]
    else:
        f = [f"scale={SW}:{SH}:flags=lanczos"]
    y = int(o.get("yumusat") or 0)
    if y > 0:  # kenar yumuşatma (tırtıkları azaltır, kenarları korur)
        f.append(f"smartblur=lr={(0.6 + y / 100 * 2.4) * min(ss, 1.6):.2f}:ls={0.15 + y / 100 * 0.6:.2f}:lt=-2")
    dt = int(o.get("detay") or 0)
    if dt > 0:  # detay / doku güçlendirme (yerel kontrast)
        f.append(f"unsharp=13:13:{dt / 100 * 0.9:.2f}:13:13:0")
    k = int(o.get("keskin") or 0)
    pix = "yuv444p" if o.get("_img") else "yuv420p"
    if k > 0:
        if anime:  # anime: daha güçlü netlik (süper örnekleme sayesinde hale olmaz)
            k = min(100, k + 10)
        f += sharpen(k, pix)
    if anime:
        # çizgileri koyulaştır (Anime4K yöntemi): çevresinden belirgin koyu olan ince çizgiler daha da koyulaşır,
        # düz alanlar ve renkler değişmez. lut2 tabloyu bir kez hesaplar, hızlıdır.
        f.append(f"format={pix},split[ld0][ld1];[ld1]gblur=sigma={1.6 * ss:.2f}:planes=1[ld2];"
                 "[ld0][ld2]lut2=c0='clip(x-0.9*max(y-x-4,0),0,255)':c1=x:c2=x")
    if ss > 1:
        f.append(f"scale={W}:{H}:flags=lanczos+accurate_rnd+full_chroma_int,setsar=1")
    f += deflicker(o)
    if anime:  # canlılık + derinlik: soluk renkler canlanır (ten gibi doygun renkler az etkilenir), hafif S eğrisi
        f.append("vibrance=intensity=0.24")
        f.append("curves=all='0/0 0.12/0.085 0.5/0.5 0.88/0.915 1/1'")
    if o.get("bant"):
        f.append("deband=1thr=0.02:2thr=0.02:3thr=0.02:range=16:blur=1")
    if o.get("oto_renk"):
        f.append("normalize=blackpt=black:whitept=white:smoothing=40:independence=0.5")
    sc = int(o.get("sicaklik") or 0)
    if sc:
        f.append(f"colortemperature=temperature={6500 - sc * 30:.0f}:mix=1:pl=1")
    b, c, s, g = float(o.get("parlak") or 0), float(o.get("kontrast") or 0), float(o.get("doygun") or 0), float(o.get("gamma") or 0)
    if b or c or s or g:
        f.append(f"eq=brightness={b / 200:.3f}:contrast={1 + c / 100:.3f}:saturation={max(0, 1 + s / 100):.3f}:gamma={max(0.3, 1 + g / 100):.3f}")
    gs, hs = float(o.get("golge") or 0), float(o.get("parlak_alan") or 0)
    if gs or hs:
        f.append(f"curves=all='0/0 0.25/{min(0.5, max(0.02, 0.25 + gs / 100 * 0.15)):.3f} 0.75/{min(0.98, max(0.5, 0.75 + hs / 100 * 0.15)):.3f} 1/1'")
    v = int(o.get("vinyet") or 0)
    if v > 0:
        f.append(f"vignette=angle={0.15 + v / 100 * 0.6:.3f}")
    gr = int(o.get("gren") or 0)
    if gr > 0:
        f.append(f"noise=alls={max(1, int(gr / 100 * 22))}:allf=t")
    return f


def audio_filters(o):
    a = []
    if o.get("ses_temizle"):
        a += ["highpass=f=70", "afftdn=nr=14:nf=-35"]
    if o.get("ses_dengele"):
        a.append("loudnorm=I=-14:TP=-1.5:LRA=11")
    return ",".join(a)


SPEED = {"hizli": "fast", "orta": "medium", "yavas": "slow", "cok_yavas": "veryslow"}


def encoder_args(o):
    import guard
    th = guard.ffmpeg_threads()
    thr = ["-threads", str(th)] if th else []
    if o.get("kalite") == "ust":  # en üst düzey: çok düşük sıkıştırma, yavaş ve özenli kodlama
        crf264, crf265, pre = 11, 12, "slow"
    else:
        q = {"yuksek": 14, "normal": 19, "kucuk": 24}.get(o.get("kalite") or "yuksek", 14)
        crf264, crf265, pre = q, q + 2, "medium"
    if o.get("crf_ozel"):  # serbest ayar: sıkıştırmayı kullanıcı seçer
        c = max(0, min(40, int(o.get("crf") or 16)))
        crf264, crf265 = c, c
    pre = SPEED.get(o.get("enc_hiz") or "", pre)
    if o.get("codec") == "h265":
        ten = o.get("kalite") == "ust" or o.get("bit10")
        return ["-c:v", "libx265", "-preset", pre, "-crf", str(crf265), "-tag:v", "hvc1", "-pix_fmt", "yuv420p10le" if ten else "yuv420p",
                "-x265-params", ("aq-mode=3:no-sao=1:deblock=-1,-1:" if o.get("kalite") == "ust" else "") + "log-level=error" + (f":pools={th}" if th else "")] + thr
    return ["-c:v", "libx264", "-preset", pre, "-crf", str(crf264)] + (["-tune", "film"] if o.get("kalite") == "ust" else []) + ["-pix_fmt", "yuv420p"] + thr


def _vf(parts):
    return ",".join(parts) if parts else "null"


# ---------------------------------------------------------------- önizleme (tek kare)
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}


def size_tag(W, H):
    """Dosya adı için boyut etiketi: 8K, 4K, 2K, FullHD, HD."""
    m = min(W, H)
    return "8K" if m >= 4320 else "4K" if m >= 2160 else "2K" if m >= 1440 else "FullHD" if m >= 1080 else "HD" if m >= 720 else "iyilestirilmis"


def is_image(path):
    return Path(path).suffix.lower() in IMAGE_EXT


def preview(path, t, opts, final=None):
    """Tek kareyi işler. final verilirse (fotoğraf) sonucu tam kalitede oraya yazar."""
    o = settings(opts)
    info = probe(path)
    W, H = out_size(info["width"], info["height"], o)
    key = hashlib.md5(json.dumps([str(path), round(float(t), 2), o, W, H, Path(path).stat().st_mtime, "8bit", "v2"], sort_keys=True).encode()).hexdigest()[:16]
    d = CACHE / "kalite" / key
    before, after = d / "once.jpg", d / "sonra.jpg"
    MW, MH = target_size(info["width"], info["height"], o["hedef"], o)
    o["_k"] = max(MW / max(1, info["width"]), MH / max(1, info["height"]))
    o["_img"], o["_final"] = is_image(path), bool(final)
    mark = d / "ai.txt"  # bu önizlemede yapay zekâ kullanıldı mı (önbellekten gelince doğru yazsın)
    if after.exists() and mark.exists() and not final:
        return key, W, H, mark.read_text("utf-8").strip() == "1"
    d.mkdir(parents=True, exist_ok=True)
    raw = d / "kare.png"
    seek = [] if is_image(path) else ["-ss", f"{float(t):.3f}"]
    r = run([FFMPEG, "-y", *seek, "-i", str(path), "-frames:v", "1", "-vf", _vf(src_fix(info)), "-pix_fmt", "rgb24", str(raw)])
    if not raw.exists():
        raise RuntimeError("Kare alınamadı: " + (r.stderr or "")[-200:])
    if not final:
        run([FFMPEG, "-y", "-i", str(raw), "-vf", _vf(post_filters({"bicim": o.get("bicim")}, W, H)).replace("lanczos", "bicubic"), "-q:v", "2", str(before)])
    pre = d / "on.png"
    # 8 bit şart: 10 bitlik videodan çıkan 16 bitlik PNG'yi yapay zekâ araçları yanlış okur (pembe/bozuk görüntü)
    run([FFMPEG, "-y", "-i", str(raw), "-vf", _vf(pre_filters(o)), "-pix_fmt", "rgb24", str(pre)])
    src = pre
    used_ai = False
    if o["model"] != "klasik" and ai_works():
        up = d / "ai.png"
        if ai_tool(o)[0] != "realesrgan":
            ensure_tool(ai_tool(o)[0])
        cmd, cwd = ai_cmd(o, pre, up)
        r = run(cmd, cwd=cwd, timeout=1200 if final else 300)
        if not up.exists() and ai_tool(o)[0] == "waifu2x":  # bu ekran kartında Waifu2x çalışmadıysa Real-CUGAN ile dene
            print("[kalite] waifu2x çalışmadı, Real-CUGAN deneniyor:", (r.stderr or r.stdout or "")[-300:], file=sys.stderr, flush=True)
            o2 = dict(o, _img=False)
            ensure_tool("realcugan")
            cmd, cwd = ai_cmd(o2, pre, up)
            run(cmd, cwd=cwd, timeout=600)
        if up.exists():
            src, used_ai = up, True
    if o.get("yuz"):
        fc = d / "yuz.png"
        shutil.copy(src, fc)
        r = run(face_cmd(fc, o.get("yuz_guc", 70), o.get("yuz_model") or "gfpgan"), timeout=600)
        if r.returncode != 0:
            raise RuntimeError("Yüz netleştirme çalışmadı: " + (r.stderr or "")[-250:])
        src = fc
    g = int(o.get("ai_guc", 100))
    if used_ai and g < 100:  # yapay zekâ gücü: orijinalle karıştır
        mix = d / "karisim.png"
        run([FFMPEG, "-y", "-i", str(src), "-i", str(pre), "-filter_complex",
             f"[0]scale={MW}:{MH}:flags=lanczos,setsar=1[a];[1]scale={MW}:{MH}:flags=lanczos,setsar=1[b];[b][a]blend=all_mode=normal:all_opacity={g / 100:.2f}",
             str(mix)])
        if mix.exists():
            src = mix
    if final:
        final = Path(final)
        q = ["-q:v", "1", "-qmin", "1"] if final.suffix.lower() in (".jpg", ".jpeg") else (["-quality", "95"] if final.suffix.lower() == ".webp" else [])
        gr = int(o.get("gren") or 0)
        vf = post_filters(o, W, H)
        if gr > 0:  # fotoğrafta zamana bağlı gren yerine sabit gren
            vf = [x.replace(":allf=t", "") for x in vf]
        run([FFMPEG, "-y", "-i", str(src), "-vf", _vf(vf), "-frames:v", "1", *q, str(final)])
        if not final.exists():
            raise RuntimeError("Fotoğraf kaydedilemedi")
        return key, W, H, used_ai
    run([FFMPEG, "-y", "-i", str(src), "-vf", _vf(post_filters(o, W, H)), "-q:v", "2", str(after)])
    if not after.exists():
        raise RuntimeError("Önizleme oluşturulamadı")
    mark.write_text("1" if used_ai else "0", "utf-8")
    return key, W, H, used_ai


def process_image(job, path, opts):
    """Fotoğraf kalitesini artırır ve çıktı klasörüne kaydeder."""
    o = settings(opts)
    o["_img"] = True
    path = Path(path)
    job.set(0.05, "Hazırlanıyor...")
    if o["model"] != "klasik":
        ensure_tool("realesrgan", job, 0.05, 0.2)
        if ai_tool(o)[0] != "realesrgan":
            ensure_tool(ai_tool(o)[0], job, 0.2, 0.3)
        if not ai_works(job):
            job.set(0.3, "Ekran kartında yapay zekâ çalışmadı, klasik mod kullanılıyor...")
    if o.get("yuz"):
        ensure_face(job, 0.3, 0.45, o.get("yuz_model") or "gfpgan")
    ext = {"png": ".png", "jpg": ".jpg", "webp": ".webp"}.get(o.get("foto_bicim") or "png", ".png")
    folder = Path(load_settings().get("cikti_klasoru") or (Path.home() / "Pictures"))
    folder.mkdir(parents=True, exist_ok=True)
    try:
        _i = probe(path)
        W, H = out_size(_i["width"], _i["height"], o)
    except Exception:
        W = H = 0
    out = folder / f"{safe_name(path.stem, 60)}_{size_tag(W, H)}{ext}"
    i = 2
    while out.exists():
        out = folder / f"{safe_name(path.stem, 60)}_{size_tag(W, H)}_{i}{ext}"
        i += 1
    job.extra = {"t0": time.time(), "parca": "Fotoğraf"}
    job.set(0.5, "Yapay zekâ fotoğrafı netleştiriyor...")
    job.extra["asama"] = job.message
    _check(job)
    preview(path, 0, opts, final=out)
    _check(job)
    job.set(1, "Hazır! " + out.name)
    return {"path": str(out), "name": out.name, "image": True, "src": str(path)}


# ---------------------------------------------------------------- tüm video
def _count(d):
    try:
        return sum(1 for _ in os.scandir(d))
    except Exception:
        return 0


def _run_watch(cmd, job, outdir, expect, lo, hi, msg, cwd=None):
    """Aracı çalıştırırken çıkan kare sayısından ilerleme göster."""
    p = _start(job, cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, cwd=cwd)
    err = []
    th = threading.Thread(target=lambda: err.append(p.stderr.read().decode("utf-8", "replace")), daemon=True)
    th.start()
    while p.poll() is None:
        if job.cancelled:
            p.kill()
            raise RuntimeError("İptal edildi")
        if not job.paused:
            n = _count(outdir)
            job.set(lo + (hi - lo) * min(1, n / max(1, expect)), msg)
        time.sleep(0.5)
    job.procs.discard(p)
    th.join(2)
    _check(job)
    return p.returncode, "".join(err)


def _start(job, cmd, **kw):
    """Alt süreci başlat ve işe kaydet (duraklat / iptal / kapanışta durdurmak için)."""
    job.wait_if_paused()
    _check(job)
    p = subprocess.Popen(cmd, creationflags=NO_WINDOW, **kw)
    job.procs.add(p)
    if job.paused:
        proc_pause(p, True)
    return p


def _check(job):
    if job.cancelled:
        raise RuntimeError("İptal edildi")
    if core.SHUTTING_DOWN:
        raise RuntimeError("Uygulama kapandı")


def _ff(cmd, job):
    p = _start(job, cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    _, e = p.communicate()
    job.procs.discard(p)
    _check(job)
    if p.returncode != 0:
        e = (e or b"").decode("utf-8", "replace")
        lines = [l for l in e.splitlines() if "rror" in l or "nvalid" in l] or (e or "hata").splitlines()
        raise RuntimeError("FFmpeg: " + lines[-1][-250:])
    return p


def _run_lines(cmd, job, lo, hi, msg):
    """'i/toplam' satırı basan işçiyi çalıştırıp ilerleme göster."""
    p = _start(job, cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    err = []
    th = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)
    th.start()
    for line in p.stdout:
        if job.cancelled:
            p.kill()
            raise RuntimeError("İptal edildi")
        a, _, b = line.strip().partition("/")
        if a.isdigit() and b.isdigit():
            job.set(lo + (hi - lo) * int(a) / max(1, int(b)), msg)
    p.wait()
    job.procs.discard(p)
    th.join(2)
    _check(job)
    return p.returncode, "".join(err)


WORK = CACHE / "kalite_is"


def unfinished():
    """Uygulama kapanınca yarım kalan kalite işleri (kaldığı yerden devam edilebilir)."""
    res = []
    if not WORK.exists():
        return res
    for d in WORK.iterdir():
        f = d / "durum.json"
        if not f.exists():
            shutil.rmtree(d, ignore_errors=True)
            continue
        try:
            st = json.loads(f.read_text("utf-8"))
        except Exception:
            shutil.rmtree(d, ignore_errors=True)
            continue
        if not Path(st.get("path", "")).exists() or (st.get("opts") or {}).get("_out_dir"):  # önizleme klibi yarım iş sayılmaz
            shutil.rmtree(d, ignore_errors=True)
            continue
        yv = (st.get("opts") or {}).get("yavas")
        res.append({"id": d.name, "path": st["path"], "name": Path(st["path"]).name + (f" (ağır çekim {yv}x)" if yv else ""), "progress": st.get("progress", 0),
                    "done": len(st.get("done", [])), "total": st.get("total", 0), "updated": f.stat().st_mtime, "opts": st.get("opts") or {}})
    return sorted(res, key=lambda x: -x["updated"])


def discard(rid):
    if rid and rid.replace("_", "").isalnum():
        shutil.rmtree(WORK / rid, ignore_errors=True)


def process(job, path, opts, resume=None):
    work = WORK / (resume or job.id)
    state = {}
    if resume:
        try:
            state = json.loads((work / "durum.json").read_text("utf-8"))
            path, opts = state["path"], state["opts"]
        except Exception:
            raise RuntimeError("Yarım kalan iş bulunamadı, baştan başlat.")
    o = settings(opts)
    path = Path(path)
    info = probe(path)
    full, sfps = float(info["duration"] or 0), float(info["fps"] or 30)
    for ntsc in (24000 / 1001, 30000 / 1001, 60000 / 1001, 120000 / 1001):  # 29.97 gibi kesirli FPS'in tam değeri
        if abs(sfps - ntsc) < 0.005:
            sfps = ntsc
    if full <= 0:
        raise RuntimeError("Video süresi okunamadı")
    t0 = max(0.0, min(float(o.get("bas") or 0), full - 0.2))
    t1 = float(o.get("bit") or 0)
    t1 = full if t1 <= t0 else min(t1, full)
    dur = t1 - t0
    W, H = out_size(info["width"], info["height"], o)
    tfps = sfps if o["fps"] == "kaynak" else max(1.0, min(240.0, float(o.get("ozel_fps") or sfps))) if o["fps"] == "ozel" else float(o["fps"])
    yavas = int(o.get("yavas") or 0) if str(o.get("yavas") or "0").isdigit() else 0  # ağır çekim: 2/4/8 kat
    out_fps = None
    if yavas > 1:
        out_fps = tfps  # izlenen FPS aynı kalır, araya k kat kare girer
        tfps = tfps * yavas
    mult = max(1.0, tfps / sfps)
    # 29.97 -> 90 gibi küsuratlı oranlar tam orana (3x = 89.91) yuvarlanır: ara kareler tam zamanına düşer,
    # yoksa adımlar eşit olmaz (0.4/0.2/0.4) ve akan harekette mikro takılma görünür
    from fractions import Fraction
    _r = Fraction(mult).limit_denominator(8)
    if mult > 1.0001 and abs(float(_r) - mult) / mult < 0.006:
        mult = float(_r)
        tfps = sfps * mult
        if yavas > 1:
            out_fps = tfps / yavas
    use_ai = o["model"] != "klasik"
    if use_ai and not ai_works(job):
        use_ai = False
        job.set(0.04, "Ekran kartında yapay zekâ çalışmadı, klasik mod kullanılıyor...")
    use_rife = mult > 1.01 and o.get("fps_ai", True)
    rife_tools = []  # (exe, model): önce yeni, olmazsa eski
    if use_rife:
        rife_tools = _rife_tools(job, state)
        use_rife = bool(rife_tools)
    use_face = bool(o.get("yuz"))
    if use_face:
        ensure_face(job, 0.06, 0.09, o.get("yuz_model") or "gfpgan")
    folder = Path(o.get("_out_dir") or load_settings().get("cikti_klasoru") or (Path.home() / "Videos"))  # önizleme klibi önbelleğe yazar
    folder.mkdir(parents=True, exist_ok=True)
    tag = size_tag(W, H) + (f"_agir_cekim_{yavas}x" if yavas > 1 else "")
    out = folder / f"{safe_name(path.stem, 60)}_{tag}.mp4"
    i = 2
    while out.exists():
        out = folder / f"{safe_name(path.stem, 60)}_{tag}_{i}.mp4"
        i += 1
    if not resume:
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    done = set(state.get("done") or [])
    # H.264 bu boyutun üstünü çoğu bilgisayarda ekran kartıyla çözemez: video takılır. Büyük çıktılar H.265 olur.
    if o.get("codec") != "h265" and (W > 4096 or H > 2304):
        o["codec"] = "h265"
    if (use_ai != state.get("use_ai", use_ai) or use_face != state.get("use_face", use_face) or use_rife != state.get("use_rife", use_rife)
            or (use_rife and state.get("rife_v", 1 if state else RIFE_V) != RIFE_V) or list(state.get("wh") or [W, H]) != [W, H] or o["codec"] != state.get("codec", ((state.get("opts") or {}).get("codec") or "h264") if state else o["codec"])):
        done = set()  # araçlar / biçim değiştiyse parçalar uyumsuz olur (eski hatalı parçalar da yeniden yapılır)

    chunk_size = {"v": state.get("chunk")}

    def save_state(progress):
        try:
            (work / "durum.json").write_text(json.dumps({"path": str(path), "opts": opts, "done": sorted(done), "total": total_chunks, "chunk": chunk_size["v"],
                                                         "progress": round(progress, 4), "use_ai": use_ai, "use_face": use_face,
                                                         "use_rife": use_rife, "rife_v": RIFE_V, "codec": o["codec"], "wh": [W, H],
                                                         "rife_model": rife_tools[0][1] if rife_tools else None}), "utf-8")
        except Exception:
            pass

    enc = encoder_args(o) + ["-color_range", "tv"]
    af = audio_filters(o)
    if yavas > 1 and o.get("yavas_ses") == "yavas":  # sesi de yavaşlat (kalınlaşır)
        af = ",".join([x for x in [af] + ["atempo=0.5"] * {2: 1, 4: 2, 8: 3}.get(yavas, 1) if x])
    keep_audio = o.get("ses", True) and not (yavas > 1 and o.get("yavas_ses") != "yavas")
    aud = (["-c:a", "aac", "-b:a", f'{int(o.get("ses_kbps") or 192)}k'] + (["-af", af] if af else [])) if keep_audio else ["-an"]
    MW, MH = target_size(info["width"], info["height"], o["hedef"], o)
    o["_k"] = max(MW / max(1, info["width"]), MH / max(1, info["height"]))  # ara adımlar videonun kendi şeklinde
    # kalan süre: duraklatmalar hariç, bu oturumda işlenen kısma göre hesaplanır
    t_start = time.time()
    job.extra = {"t0": t_start, "path": str(path), **({"resume": resume} if resume else {})}
    _set = job.set
    base = {"p": None, "t": None}
    # parça süreleri: kalan süre bunlardan hesaplanır (bir aşama uzun sürünce süre artmaz, geri sayar)
    pc = {"n": 0, "t0": None, "cur": None, "left": None}
    ok = False

    def set_eta(p=None, msg=None):
        _set(p, msg)
        p = job.progress
        if msg is not None:
            job.extra["asama"] = msg
        if base["p"] is None and p >= 0.09:
            base["p"], base["t"] = p, job.active_time(t_start)
        if pc["n"] and pc["cur"] is not None:
            now_a = job.active_time(t_start)
            per = (pc["last"] - pc["t0"]) / pc["n"]
            job.extra["eta"] = max(per * 0.03, per * pc["left"] - (now_a - pc["cur"]) + 5)
            job.eta_at = time.time()
        elif base["p"] is not None and p - base["p"] > 0.004:
            el = job.active_time(t_start) - base["t"]
            rate = (p - base["p"]) / max(el, 0.1)
            rem = (1 - p) / max(rate, 1e-6)
            old = job.extra.get("eta")
            now_old = max(0, old - (time.time() - job.eta_at)) if old is not None and job.eta_at else None
            job.extra["eta"] = rem if now_old is None else now_old * 0.7 + rem * 0.3
            job.eta_at = time.time()
    job.set = set_eta
    total_chunks = 1
    try:
        # yapay zekâ, yüz ve RIFE yoksa: tek geçişte bitir (hızlı)
        if not use_ai and not use_rife and not use_face:
            save_state(0)
            vf = src_fix(info) + pre_filters(o) + post_filters(o, W, H)
            if mult > 1.01:
                vf.append(f"minterpolate=fps={_fr(tfps)}:mi_mode=mci:mc_mode=aobmc:vsbmc=1")
                if out_fps:
                    vf += [f"setpts={yavas}*PTS", f"fps={_fr(out_fps)}"]
            elif abs(tfps - sfps) > 0.01:  # FPS düşürme (ör. 30 -> 24)
                vf.append(f"fps={_fr(tfps)}")
            from core import run_ffmpeg_progress
            # başlangıç kare zamanının 1 ms öncesi: arada boşluk kalırsa ilk kare iki kez yazılıyordu (takılma)
            ss = max(0.0, round(t0 * sfps) / sfps - 0.001) if t0 > 0 else 0.0
            cmd = [FFMPEG, "-y", "-ss", f"{ss:.4f}", "-t", f"{dur:.3f}", "-i", str(path), "-map", "0:v:0", "-map", "0:a:0?",
                   "-vf", _vf(vf), *enc, *aud, "-movflags", "+faststart", str(out)]
            job.extra["parca"] = "Klasik mod (tek geçiş)"
            code, err = run_ffmpeg_progress(cmd, dur * (yavas if out_fps else 1), lambda p: job.set(0.09 + 0.89 * p, "Kalite artırılıyor (klasik)"),
                                            lambda: job.cancelled or core.SHUTTING_DOWN, job=job)
            _check(job)
            if code != 0:
                raise RuntimeError("Kalite artırma başarısız: " + (err or "")[-250:])
            job.set(1, "Hazır! " + out.name)
            ok = True
            return {"path": str(out), "name": out.name, "src": str(path)}
        f0 = int(round(t0 * sfps))
        total_frames = max(1, int(dur * sfps))
        # kayıpsız modda ara kareler PNG (hiç kalite kaybı yok); disk dolmasın diye parçalar daha küçük
        X = "png" if o.get("kayipsiz") else "jpg"
        QV = [] if X == "png" else ["-q:v", "1", "-qmin", "1", "-pix_fmt", "yuvj444p"]  # ara kareler: en yüksek kalite, tam renk (4:4:4)
        CH = int(state.get("chunk") or (60 if X == "png" else CHUNK))
        chunk_size["v"] = CH
        chunks = list(range(0, total_frames, CH))
        total_chunks = len(chunks)
        segs = []
        if use_ai and ai_tool(o)[0] != "realesrgan":
            ensure_tool(ai_tool(o)[0], job, 0.08, 0.09)
        g = int(o.get("ai_guc", 100))
        rife_first = use_rife and use_ai and MW * MH > RIFE_MAX_PIX
        # "yapay zekâ ile ara kare" kapalıyken FPS artırma: klasik yöntemle ara kare (yoksa aynı kare iki kez yazılır, akıcılık artmaz)
        minterp = mult > 1.01 and not use_rife
        save_state(0.09)
        for ci, a in enumerate(chunks):
            n = min(CH, total_frames - a)
            lo, hi = 0.09 + 0.87 * ci / len(chunks), 0.09 + 0.87 * (ci + 1) / len(chunks)
            seg = work / f"seg{ci:04d}.mp4"
            if ci in done and seg.exists() and seg.stat().st_size > 0:
                segs.append(seg)
                _set(hi, f"Parça {ci + 1}/{len(chunks)} önceden bitmişti")
                continue
            for _deneme in (0, 1):  # RIFE belleği yetmeyip siyah kare üretirse parça küçük boyut yöntemiyle yeniden yapılır
                try:
                    n = min(CH, total_frames - a)  # yeniden denemede baştan
                    pc["cur"] = job.active_time(t_start)
                    pc["t0"] = pc["t0"] if pc["t0"] is not None else pc["cur"]
                    pc["left"] = sum(1 for c in range(ci, len(chunks)) if c not in done)
                    span = lambda x, y: (lo + (hi - lo) * x, lo + (hi - lo) * y)  # noqa: E731
                    job.extra["parca"] = f"{ci + 1} / {len(chunks)}"
                    d_in, d_up, d_mid, d_fps = (work / x for x in ("in", "up", "mid", "fps"))
                    for d in (d_in, d_up, d_mid, d_fps):
                        shutil.rmtree(d, ignore_errors=True)
                        d.mkdir()
                    job.set(lo, "Kareler çıkarılıyor...")
                    # RIFE için parçanın sonuna sonraki parçadan birkaç kare eklenir: parça geçişlerinde takılma olmaz
                    ov = min(OVERLAP, total_frames - a - n) if (use_rife or minterp) else 0
                    # başlangıç 1 ms erkene: yuvarlama karenin zamanını geçerse o kare atlanıp sonraki iki kez çıkıyordu (takılma)
                    _ff([FFMPEG, "-y", "-ss", f"{max(0.0, (f0 + a) / sfps - 0.001):.4f}", "-i", str(path), "-frames:v", str(n + ov), "-vf", _vf([f"fps={_fr(sfps)}"] + src_fix(info) + pre_filters(o)),
                         *QV, "-start_number", "1", str(d_in / f"%08d.{X}")], job)
                    got = _count(d_in) or n
                    ov = max(0, got - n) if (use_rife or minterp) else 0
                    n = min(n, got)
                    cur = d_in
                    rate = sfps
                    if rife_first:  # büyük çıktı: ara kareler küçük boyutta üretilir (siyah kare olmasın), yapay zekâ hepsini büyütür
                        if info["width"] * info["height"] > RIFE_MAX_PIX:  # kaynak da çok büyükse ara kare için küçültülür
                            k_ = (RIFE_MAX_PIX / (info["width"] * info["height"])) ** 0.5
                            _ff([FFMPEG, "-y", "-i", str(d_in / f"%08d.{X}"), "-vf", f"scale={int(info['width'] * k_) // 2 * 2}:{int(info['height'] * k_) // 2 * 2}:flags=lanczos",
                                 *QV, str(d_mid / f"%08d.{X}")], job)
                            shutil.rmtree(d_in, ignore_errors=True)
                            d_mid.replace(d_in)
                            d_mid.mkdir()
                        cur = _rife_chunk(job, rife_tools, d_in, work, X, QV, a, n, n + ov, mult, info["height"], span(.03, .15),
                                          f"Ara kareler üretiliyor ({tfps:g} FPS)...")
                        rate = out_fps or tfps
                        shutil.rmtree(d_in, ignore_errors=True)
                        cur.replace(d_in)  # ara kareli dizi artık "kaynak": yapay zekâ ve karıştırma bunu kullanır
                        cur = d_in
                        n = _count(d_in)
                    # ilerleme hiç geri gitmesin: ara kareler önce yapıldıysa (.03-.15) yapay zekâ ondan sonra başlar
                    if use_ai:
                        acmd, acwd = ai_cmd(o, d_in, d_up, X)
                        code, err = _run_watch(acmd, job, d_up, n, *span(*((.15, .55) if rife_first else (.05, .5))), "Yapay zekâ netleştiriyor...", cwd=acwd)
                        if code != 0 or _count(d_up) < n:
                            raise RuntimeError("Yapay zekâ netleştirme başarısız: " + err[-250:])
                        cur = d_up
                    if use_face:
                        code, err = _run_lines(face_cmd(cur, o.get("yuz_guc", 70), o.get("yuz_model") or "gfpgan"), job, *span(*((.55, .7) if rife_first else (.5, .7))), "Yüzler netleştiriliyor...")
                        if code != 0:
                            raise RuntimeError("Yüz netleştirme başarısız: " + err[-250:])
                    if use_ai and (g < 100 or (use_rife and not rife_first)):
                        if g < 100:
                            _ff([FFMPEG, "-y", "-i", str(cur / f"%08d.{X}"), "-i", str(d_in / f"%08d.{X}"), "-filter_complex",
                                 f"[0]scale={MW}:{MH}:flags=lanczos,setsar=1[a];[1]scale={MW}:{MH}:flags=lanczos,setsar=1[b];[b][a]blend=all_mode=normal:all_opacity={g / 100:.2f}",
                                 *QV, str(d_mid / f"%08d.{X}")], job)
                        else:
                            _ff([FFMPEG, "-y", "-i", str(cur / f"%08d.{X}"), "-vf", f"scale={MW}:{MH}:flags=lanczos", *QV, str(d_mid / f"%08d.{X}")], job)
                        cur = d_mid
                    if use_rife and not rife_first:
                        hh = MH if use_ai else info["height"]
                        cur = _rife_chunk(job, rife_tools, cur, work, X, QV, a, n, n + ov, mult, hh, span(.7, .9),
                                          f"Ara kareler üretiliyor ({tfps:g} FPS)...")
                        rate = out_fps or tfps
                    job.set(lo + (hi - lo) * .92, "Video yazılıyor...")
                    mi, nf = [], []
                    if minterp:  # parça sonundaki ek kareler geçişte takılma olmasın diye kullanılır, sonra kesilir
                        import math
                        mi = [f"tpad=stop_mode=clone:stop={OVERLAP}", f"minterpolate=fps={_fr(tfps)}:mi_mode=mci:mc_mode=aobmc:vsbmc=1"]  # sonda kare eksilmesin
                        nf = ["-frames:v", str(math.ceil((a + n) * mult - 1e-6) - math.ceil(a * mult - 1e-6))]
                    _ff([FFMPEG, "-y", "-framerate", _fr(rate), "-i", str(cur / f"%08d.{X}"), "-vf", _vf(mi + post_filters(o, W, H) + ["scale=out_range=tv", "format=" + ("yuv420p10le" if "yuv420p10le" in enc else "yuv420p")]),
                         *([] if use_rife else ["-r", _fr(tfps)]), *nf, *enc, str(seg)], job)
                    segs.append(seg)
                    done.add(ci)
                    pc["n"] += 1
                    pc["last"] = job.active_time(t_start)
                    save_state(hi)
                    for d in (d_in, d_up, d_mid, d_fps, work / "rin", work / "rout"):
                        shutil.rmtree(d, ignore_errors=True)
                    _check(job)
                    break
                except RifeBlack:
                    if rife_first:
                        raise RuntimeError("Akıcılaştırma başarısız: ekran kartı belleği yetmedi. Büyütmeyi azaltmayı dene.")
                    rife_first = True
                    print("[kalite] RIFE siyah kare: küçük boyut yöntemine geçildi", file=sys.stderr, flush=True)
        lst = work / "liste.txt"
        lst.write_text("".join(f"file '{s.as_posix()}'\n" for s in segs), "utf-8")
        job.extra["parca"] = "Birleştiriliyor"
        job.set(0.97, "Parçalar birleştiriliyor...")
        _ff([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", str(path),
             "-map", "0:v", "-map", "1:a?", "-c:v", "copy", *aud, "-movflags", "+faststart", str(out)], job)  # -shortest yok: H.265'te son ~0.1 sn görüntüyü kesiyordu
        job.set(1, "Hazır! " + out.name)
        ok = True
        return {"path": str(out), "name": out.name, "src": str(path)}
    except Exception:
        out.unlink(missing_ok=True)
        raise
    finally:
        job.set = _set
        job.extra.pop("eta", None)
        # uygulama kapanıyorsa bitmiş parçalar kalsın: sonra kaldığı yerden devam
        if ok or not core.SHUTTING_DOWN:
            shutil.rmtree(work, ignore_errors=True)
