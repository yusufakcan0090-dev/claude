"""Tuva (halklar sırası #4): bayrak 17 Eylül 1992; mavi Y = Bii-Hem (Büyük Yenisey) ile Kaa-Hem (Küçük Yenisey) Kızıl'da
birleşip Yenisey'i oluşturur; Tuvalar Türk dili konuşan bir halk, çoğu Budist; höömey (gırtlak ezgisi): bir şarkıcı aynı anda
iki (ya da daha fazla) ses çıkarır; Tuva 1921'de bağımsızlık ilan etti, 1944'te SSCB'ye katıldı (ilhak).
Kaynaklar: Wikipedia 'Flag of Tuva', 'Tuva', 'Tuvan People's Republic'; FOTW ru-17; Britannica 'Tyva';
Encyclopedia.com (Columbia) 'Tuva Republic'; Minority Rights Group (Refworld) 'Tuvans'; Smithsonian Folkways 'Throat Singing';
Scienceline (2022) 'How Tuvan vocalists sing two notes at once'.
Şablon: v_2026-11-28_cuvas.py."""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw
from make import (W, H, FPS, OUT, SCREEN_PAPER, DESK, stamp_card, paste_pop, spaced_text, font, FB, FI, INK, RED,
                  CREAM, ease, back, clamp, finish, dust)
import bayrak as B

SP = 1.0
PAPER_DARK = Image.fromarray((np.asarray(DESK, np.float32) * 0.45).astype(np.uint8))
WARM = Image.fromarray(np.clip(np.asarray(SCREEN_PAPER, np.float32) * np.array([1.03, 0.98, 0.86]), 0, 255).astype(np.uint8))
BG = (240, 228, 196, 240)
GOLD = (226, 170, 90)
RIVER = (58, 120, 190)
FLAG = Image.open(os.path.join(OUT, "flags_ru_png", "ty.png")).convert("RGBA")
_fc = {}
def flag(w):
    if w not in _fc:
        h = int(FLAG.height * w / FLAG.width); im = FLAG.resize((w, h), Image.LANCZOS)
        bd = Image.new("RGBA", (w + 4, h + 4), (40, 30, 20, 255)); bd.alpha_composite(im, (2, 2)); _fc[w] = bd
    return _fc[w]

def a_(t, t0, d=0.4): return int(255 * clamp((t - t0) / d))

def ring(dr, cx, cy, r, k, t):
    r = r + 12 * math.sin(t * 5)
    dr.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * k, fill=RED + (255,), width=10)

def s1(t, dur):  # hook: not a letter, two rivers
    base = WARM.copy().convert("RGBA")
    fw = 940; cy0 = 900
    B.put_flag(base, flag(fw), W / 2, cy0, t, amp=12)
    dr = ImageDraw.Draw(base, "RGBA")
    p = back(t / 0.3); s = int(70 * (0.85 + 0.15 * p))
    spaced_text(dr, (W / 2, 250), "BU BİR HARF DEĞİL…", font(FB, max(10, s)), INK + (255,), sp=3, stroke=3, sfill=(245, 235, 211))
    if t > 2.4:
        k = back(clamp((t - 2.4) / 0.35)); s2_ = int(120 * (0.6 + 0.4 * k))
        spaced_text(dr, (W / 2, 390), "İKİ NEHİR", font(FB, max(10, s2_)), RED + (a_(t, 2.4, 0.15),), sp=6, stroke=3, sfill=(245, 235, 211))
    if t > 1.0:
        fh = fw * 600 / 900
        ring(dr, W / 2 - fw * 0.12, cy0, 230, ease(clamp((t - 1.0) / 0.6)), t)
    return base.convert("RGB")

def river_pts(pts, k):
    """polyline partial by fraction k"""
    if k <= 0: return []
    L = [0.0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + math.dist(a, b))
    tgt = L[-1] * k; out = [pts[0]]
    for i in range(1, len(pts)):
        if L[i] <= tgt: out.append(pts[i])
        else:
            f = (tgt - L[i - 1]) / (L[i] - L[i - 1]); a, b = pts[i - 1], pts[i]
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)); break
    return out

BII = [(990, 560), (900, 600), (820, 700), (720, 760), (640, 850)]
KAA = [(1000, 1180), (900, 1120), (800, 1060), (720, 960), (640, 850)]
YEN = [(640, 850), (520, 830), (400, 760), (260, 700), (100, 650), (-20, 620)]
KYZYL = (640, 850)

def s2(t, dur):  # Tuva flag 1992; two Yeniseis meet at Kyzyl
    base = SCREEN_PAPER.copy().convert("RGBA"); dr = ImageDraw.Draw(base, "RGBA")
    p = back(t / 0.4); s = int(70 * (0.6 + 0.4 * p))
    spaced_text(dr, (W / 2, 220), "TUVA BAYRAĞI, 1992", font(FB, max(10, s)), INK + (a_(t, 0, 0.2),), sp=4)
    if t < 2.9:
        bf = flag(760); ba = np.asarray(bf).copy(); ba[..., 3] = (ba[..., 3] * (1 - clamp((t - 2.3) / 0.6))).astype(np.uint8)
        base.alpha_composite(Image.fromarray(ba), (int(W / 2 - bf.width / 2), 560))
        if t > 0.9: paste_pop(base, stamp_card(["RESMÎ BAYRAK"], 560, 120, RED, seed=7, sizes=[62], bg=BG), W / 2, 1150, t - 0.9, rot=3)
        dr = ImageDraw.Draw(base, "RGBA")
    k1 = ease(clamp((t - 2.8) / 1.0)); k2 = ease(clamp((t - 3.8) / 1.0)); k3 = ease(clamp((t - 6.3) / 1.0))
    for pts, k, wd in ((BII, k1, 22), (KAA, k2, 22), (YEN, k3, 34)):
        q = river_pts(pts, k)
        if len(q) > 1:
            dr.line(q, fill=(230, 240, 250, 255), width=wd + 12, joint="curve")
            dr.line(q, fill=RIVER + (255,), width=wd, joint="curve")
    if t > 2.9: dr.text((930, 500), "Büyük Yenisey", font=font(FI, 46), fill=INK + (a_(t, 2.9, 0.3),), anchor="rm")
    if t > 3.9: dr.text((960, 1240), "Küçük Yenisey", font=font(FI, 46), fill=INK + (a_(t, 3.9, 0.3),), anchor="rm")
    if t > 5.3:
        r = 22 + 4 * math.sin(t * 6)
        dr.ellipse([KYZYL[0] - r, KYZYL[1] - r, KYZYL[0] + r, KYZYL[1] + r], fill=RED + (255,), outline=CREAM + (255,), width=5)
        paste_pop(base, stamp_card(["KIZIL"], 330, 120, RED, seed=1, sizes=[70], bg=BG), 640, 990, t - 5.3, rot=-3)
    if t > 6.4:
        dr = ImageDraw.Draw(base, "RGBA")
        spaced_text(dr, (230, 590), "YENİSEY", font(FB, 64), RIVER + (a_(t, 6.4, 0.3),), sp=5, stroke=3, sfill=(245, 235, 211))
    f = flag(300); fa = np.asarray(f).copy(); fa[..., 3] = (fa[..., 3] * clamp((t - 2.5) / 0.4)).astype(np.uint8)
    base.alpha_composite(Image.fromarray(fa), (60, 1110))
    return base.convert("RGB")

def stupa(dr, cx, by, s, a=255):
    col = (236, 226, 200, a); gold = (210, 160, 70, a); ink = (70, 52, 40, a)
    dr.rectangle([cx - 220 * s, by - 60 * s, cx + 220 * s, by], fill=col, outline=ink, width=4)
    dr.rectangle([cx - 170 * s, by - 120 * s, cx + 170 * s, by - 60 * s], fill=col, outline=ink, width=4)
    dr.pieslice([cx - 160 * s, by - 280 * s, cx + 160 * s, by - 40 * s], 180, 360, fill=col, outline=ink, width=4)
    dr.rectangle([cx - 50 * s, by - 230 * s, cx + 50 * s, by - 160 * s], fill=col, outline=ink, width=4)
    for i in range(6):
        w = (40 - i * 5) * s; y = by - 240 * s - i * 34 * s
        dr.rectangle([cx - w, y - 28 * s, cx + w, y], fill=gold, outline=ink, width=3)
    dr.ellipse([cx - 22 * s, by - 480 * s, cx + 22 * s, by - 436 * s], fill=gold, outline=ink, width=3)

def s3(t, dur):  # a Turkic people: Tuvans; mostly Buddhist
    base = WARM.copy().convert("RGBA"); dr = ImageDraw.Draw(base, "RGBA")
    spaced_text(dr, (W / 2, 220), "BİR TÜRK HALKI", font(FB, 82), INK + (a_(t, 0, 0.25),), sp=5)
    if t > 2.3:
        k = back(clamp((t - 2.3) / 0.35)); s = int(130 * (0.6 + 0.4 * k))
        spaced_text(dr, (W / 2, 360), "TUVALAR", font(FB, max(10, s)), RED + (a_(t, 2.3, 0.15),), sp=8, stroke=3, sfill=(245, 235, 211))
    dr.rectangle([0, 1100, W, 1400], fill=(196, 178, 140, 255))
    stupa(dr, W / 2 + 140, 1120, 0.95 * (0.92 + 0.08 * ease(clamp(t / 1.2))), a_(t, 0, 0.4))
    f = flag(330); base.alpha_composite(f, (60, 1150))
    if t > 3.2: paste_pop(base, stamp_card(["ÇOĞU BUDİST"], 560, 130, RED, seed=4, sizes=[70], bg=BG), W / 2, 530, t - 3.2, rot=-3)
    dr = ImageDraw.Draw(base, "RGBA")
    dr.text((W - 40, 1180), "Temsilî çizim", font=font(FI, 30), fill=INK + (150,), anchor="rb")
    return base.convert("RGB")

def s4(t, dur):  # khöömei: two voices at once
    base = PAPER_DARK.copy().convert("RGBA"); dr = ImageDraw.Draw(base, "RGBA")
    spaced_text(dr, (W / 2, 220), "DÜNYACA ÜNLÜ", font(FB, 64), CREAM + (a_(t, 0, 0.25),), sp=4)
    if t > 1.9:
        k = back(clamp((t - 1.9) / 0.4)); s = int(140 * (0.6 + 0.4 * k))
        spaced_text(dr, (W / 2, 360), "HÖÖMEY", font(FB, max(10, s)), GOLD + (a_(t, 1.9, 0.15),), sp=10, stroke=3, sfill=(20, 14, 9))
    # singer: simple profile circle + neck
    cx, cy = 230, 860
    al = a_(t, 2.6, 0.4)
    dr.ellipse([cx - 110, cy - 130, cx + 110, cy + 110], fill=(70, 52, 40, al))
    dr.rectangle([cx - 50, cy + 80, cx + 40, cy + 260], fill=(70, 52, 40, al))
    dr.ellipse([cx + 85, cy + 10, cx + 125, cy + 40], fill=(20, 14, 9, al))
    # low drone wave
    if t > 3.0:
        k = ease(clamp((t - 3.0) / 1.2)); x0 = cx + 130; x1 = x0 + (W - 60 - x0) * k
        pts = [(x, cy + 25 + 70 * math.sin((x - x0) / 90 - t * 4)) for x in np.arange(x0, x1, 6)]
        if len(pts) > 1: dr.line(pts, fill=GOLD + (230,), width=16, joint="curve")
        if t > 3.5: dr.text((W - 70, cy + 150), "kalın ses", font=font(FI, 44), fill=GOLD + (a_(t, 3.5, 0.3),), anchor="rm")
    if t > 5.3:
        k = ease(clamp((t - 5.3) / 0.8)); x0 = cx + 130; x1 = x0 + (W - 60 - x0) * k
        pts = [(x, cy - 150 + 22 * math.sin((x - x0) / 14 - t * 10)) for x in np.arange(x0, x1, 3)]
        if len(pts) > 1: dr.line(pts, fill=(240, 90, 60, 255), width=7)
        if t > 5.6: dr.text((W - 70, cy - 230), "ıslık gibi ince ses", font=font(FI, 44), fill=(240, 120, 90, a_(t, 5.6, 0.3)), anchor="rm")
    if t > 5.8: paste_pop(base, stamp_card(["TEK BOĞAZ, İKİ SES"], 760, 140, RED, seed=5, sizes=[66], bg=BG), W / 2, 1250, t - 5.8, rot=3)
    return base.convert("RGB")

def s5(t, dur):  # 1921 independence -> 1944 USSR
    base = WARM.copy().convert("RGBA"); dr = ImageDraw.Draw(base, "RGBA")
    spaced_text(dr, (W / 2, 220), "UNUTULAN GERÇEK", font(FB, 78), INK + (a_(t, 0, 0.25),), sp=4)
    y = 760; xa, xb = 170, 910
    if t > 2.4:
        k = back(clamp((t - 2.4) / 0.35)); s = int(110 * (0.6 + 0.4 * k))
        spaced_text(dr, (xa, y - 150), "1921", font(FB, max(10, s)), INK + (a_(t, 2.4, 0.15),), sp=4)
        dr.text((xa, y - 60), "bağımsız Tuva", font=font(FI, 42), fill=INK + (a_(t, 2.6, 0.3),), anchor="mm")
        kk = ease(clamp((t - 2.6) / 2.6)); xe = xa + (xb - xa) * kk
        dr.rounded_rectangle([xa - 10, y - 14, xb + 10, y + 14], 14, fill=(200, 186, 150, 255))
        dr.rounded_rectangle([xa - 10, y - 14, xe + 10, y + 14], 14, fill=RIVER + (255,))
        dr.ellipse([xa - 26, y - 26, xa + 26, y + 26], fill=RIVER + (255,), outline=CREAM + (255,), width=5)
        if kk > 0.3: dr.text(((xa + xb) / 2, y + 80), "23 YIL", font=font(FB, 62), fill=RIVER + (a_(t, 3.4, 0.3),), anchor="mm")
    if t > 5.3:
        dr = ImageDraw.Draw(base, "RGBA")
        k = back(clamp((t - 5.3) / 0.35)); s = int(110 * (0.6 + 0.4 * k))
        spaced_text(dr, (xb, y - 150), "1944", font(FB, max(10, s)), RED + (a_(t, 5.3, 0.15),), sp=4)
        dr.ellipse([xb - 26, y - 26, xb + 26, y + 26], fill=RED + (255,), outline=CREAM + (255,), width=5)
        if t > 6.5: paste_pop(base, stamp_card(["SOVYETLER BİRLİĞİ'NE", "KATILDI"], 760, 200, RED, seed=6, sizes=[58, 58], bg=BG),
                              W / 2, 1220, t - 6.5, rot=-3)
    return base.convert("RGB")

def s6(t, dur):  # ending question
    base = Image.new("RGBA", (W, H), (13, 10, 7, 255))
    f = flag(700); a = np.asarray(f).copy(); a[..., 3] = (a[..., 3] * 0.22 * clamp(t / 1.2)).astype(np.uint8)
    base.alpha_composite(Image.fromarray(a), (int(W / 2 - f.width / 2), 1060))
    dr = ImageDraw.Draw(base, "RGBA")
    spaced_text(dr, (W / 2, 520), "23 YILLIK", font(FB, 80), (200, 190, 170, a_(t, 0.4, 0.3)), sp=5)
    spaced_text(dr, (W / 2, 630), "BİR DEVLET", font(FB, 80), (200, 190, 170, a_(t, 1.6, 0.3)), sp=5)
    if t > 2.25:
        p = back((t - 2.25) / 0.45); s = int(96 * (0.6 + 0.4 * p))
        spaced_text(dr, (W / 2, 840), "UNUTULUR MU?", font(FB, max(10, s)), (230, 80, 60, a_(t, 2.25, 0.2)), sp=5)
    return base.convert("RGB")

_B = [0.0, 4.1, 11.75, 16.1, 23.4, 31.8, 35.6]
_F = [s1, s2, s3, s4, s5, s6]
SCENES = [(f"s{i+1}", f, (_B[i + 1] - _B[i]) / SP) for i, f in enumerate(_F)]
XF = 0.3
STARTS = []; _a = 0.0
for _n, _f, _d in SCENES: STARTS.append(_a); _a += _d
TOTAL = _a
IMPACTS = {"s1": [2.4], "s2": [5.3], "s3": [2.3, 3.2], "s4": [1.9, 5.8], "s5": [2.4, 5.3, 6.5], "s6": [2.25]}

def shake(img, name, t):
    amp = 0.0
    for t0 in IMPACTS.get(name, []):
        dt = t - t0 - 0.06
        if 0 <= dt < 0.45: amp += 12 * math.exp(-dt * 9)
    if amp < 0.5: return img
    dx = amp * math.sin(t * 91); dy = amp * math.cos(t * 77)
    return img.transform((W, H), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), Image.BILINEAR, fillcolor=(20, 14, 9))

def scene_frame(k, T):
    name, fn, dur = SCENES[k]; t = (T - STARTS[k]) * SP
    return np.asarray(shake(fn(t, dur * SP), name, t), np.float32)

def global_frame(T):
    k = max(i for i, s0 in enumerate(STARTS) if s0 <= T + 1e-9)
    a = scene_frame(k, T)
    if k > 0 and T - STARTS[k] < XF:
        b = scene_frame(k - 1, T); w = ease((T - STARTS[k]) / XF); a = a * w + b * (1 - w)
    im = dust(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), T)
    out = finish(im, SCENES[k][0] != "s6").astype(np.float32)
    if T > TOTAL - 0.5: out *= max(0, (TOTAL - T) / 0.5)
    return np.clip(out, 0, 255).astype(np.uint8)

def render(k):
    name = SCENES[k][0]
    t0 = STARTS[k]; t1 = STARTS[k + 1] if k + 1 < len(SCENES) else TOTAL
    n0, n1 = int(round(t0 * FPS)), int(round(t1 * FPS))
    tmp = os.path.join(OUT, f"{name}.tmp.mp4"); fin = os.path.join(OUT, f"{name}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp],
                         stdin=subprocess.PIPE)
    for i in range(n0, n1): p.stdin.write(global_frame(i / FPS).tobytes())
    p.stdin.close(); rc = p.wait()
    if rc == 0: os.replace(tmp, fin)
    print(name, "done", rc, flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "frames":
        for ts in sys.argv[2:]: Image.fromarray(global_frame(float(ts))).save(os.path.join(OUT, f"sf_{ts}.png"))
    elif sys.argv[1] == "info":
        print(TOTAL, [round(s, 3) for s in STARTS])
    else:
        for k, sc in enumerate(SCENES):
            if sc[0] in sys.argv[2:]: render(k)
