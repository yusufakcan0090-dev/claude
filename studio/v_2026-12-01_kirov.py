"""Kirov suikastı (1 Aralık 1934, Leningrad, Smolnıy): önceden silahla yakalanıp bırakılan Nikolayev, ertesi gün
'kamyon kazasında' ölen koruma, Nikolayev + 13 kişinin kurşuna dizilmesi, Büyük Temizlik'in başlangıcı; Stalin'in rolü tartışmalı.
Şablon: v_2026-11-24_pilecki.py. Ses 1.0x. Sovyet/Nazi sembolü çizilmez; harita, koridor, dosya, mühür."""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from figures import put
from make import (W, H, FPS, OUT, SCREEN_PAPER, DESK, stamp_card, paste_pop, shadow, spaced_text, font, FB, FI, INK, RED,
                  CREAM, ease, ease_out, back, clamp, finish, dust)

SP = 1.0
PAPER_DARK = Image.fromarray((np.asarray(DESK, np.float32) * 0.45).astype(np.uint8))
_g = np.linspace(0.35, 0.85, H)[:, None, None]
NIGHT = Image.fromarray(np.clip(np.asarray(DESK, np.float32) * np.array([0.42, 0.48, 0.62]) * _g * 1.6, 0, 255).astype(np.uint8))
GREY = Image.fromarray(np.clip(np.asarray(SCREEN_PAPER, np.float32) * np.array([0.62, 0.62, 0.62]), 0, 255).astype(np.uint8))
BG = (240, 228, 196, 240)
GOLD = (226, 170, 90)
HOT = (232, 90, 70)

def a_(t, t0, d=0.4): return int(255 * clamp((t - t0) / d))

def note(dr, text="Temsilî çizim", col=INK):
    dr.text((W - 40, H - 250), text, font=font(FI, 30), fill=col + (150,), anchor="rb")

def snow(base, t, n=70, a=150):
    dr = ImageDraw.Draw(base, "RGBA")
    for i in range(n):
        x = (i * 137 + int(t * (20 + i % 7) * 6)) % W
        y = (i * 211 + int(t * (60 + i % 11) * 4)) % H
        r = 2 + i % 3
        dr.ellipse([x, y, x + r, y + r], fill=(240, 240, 250, a))

def skyline(dr, y=1300, col=(20, 22, 30), a=255):
    """Leningrad silüeti: sıra binalar + kubbeli/sivri kuleler (temsilî)."""
    rng = np.random.default_rng(3); x = -20
    while x < W:
        w = int(rng.integers(110, 200)); h = int(rng.integers(120, 260))
        dr.rectangle([x, y - h, x + w, H], fill=col + (a,))
        for j in range(3):
            for k in range(2):
                if rng.random() < 0.55:
                    dr.rectangle([x + 18 + j * 40, y - h + 30 + k * 60, x + 38 + j * 40, y - h + 62 + k * 60], fill=(236, 206, 140, int(a * 0.8)))
        x += w + 4
    # spire (Admiralty-like) + dome
    dr.polygon([(300, y - 260), (318, y - 700), (336, y - 260)], fill=col + (a,))
    dr.rectangle([270, y - 300, 366, y - 200], fill=col + (a,))
    dr.ellipse([700, y - 440, 880, y - 260], fill=col + (a,)); dr.rectangle([700, y - 350, 880, y - 200], fill=col + (a,))
    dr.rectangle([784, y - 500, 796, y - 430], fill=col + (a,))

# ---------- scenes (t = local seconds) ----------
def s1(t, dur):  # 1 Aralık 1934, Leningrad
    base = NIGHT.copy().convert("RGBA"); dr = ImageDraw.Draw(base, "RGBA")
    skyline(dr, 1420)
    snow(base, t)
    dr = ImageDraw.Draw(base, "RGBA")
    p = back(t / 0.3); s = int(84 * (0.85 + 0.15 * p))
    spaced_text(dr, (W / 2, 240), "BU KURŞUN", font(FB, max(10, s)), CREAM + (255,), sp=4)
    spaced_text(dr, (W / 2, 360), "BİR TERÖRÜ BAŞLATTI", font(FB, max(10, int(s * 0.82))), HOT + (255,), sp=3)
    if t > 0.5: paste_pop(base, stamp_card(["1 ARALIK 1934"], 620, 150, RED, seed=1, sizes=[76], bg=BG), W / 2, 580, t - 0.5, rot=-4)
    if t > 2.3: paste_pop(base, stamp_card(["LENİNGRAD"], 480, 130, INK, seed=2, sizes=[70], bg=BG), W / 2, 760, t - 2.3, rot=3)
    return base.convert("RGB")

def corridor(base, depth=0.0):
    dr = ImageDraw.Draw(base, "RGBA")
    cx, cy = W / 2, 820
    vx0, vy0, vx1, vy1 = cx - 120, cy - 170, cx + 120, cy + 170
    dr.rectangle([0, 0, W, H], fill=(62, 50, 40, 255))
    dr.polygon([(0, 0), (W, 0), (vx1, vy0), (vx0, vy0)], fill=(196, 182, 150, 255))         # ceiling
    dr.polygon([(0, H), (W, H), (vx1, vy1), (vx0, vy1)], fill=(110, 56, 44, 255))            # red carpet floor
    dr.polygon([(0, 0), (vx0, vy0), (vx0, vy1), (0, H)], fill=(170, 152, 120, 255))         # left wall
    dr.polygon([(W, 0), (vx1, vy0), (vx1, vy1), (W, H)], fill=(150, 134, 104, 255))         # right wall
    dr.rectangle([vx0, vy0, vx1, vy1], fill=(40, 32, 26, 255))
    for i in range(6):  # doors receding
        f = ((i + depth) % 6) / 6.0; f = f ** 1.6
        def lerp(a, b): return a + (b - a) * f
        for side in (0, 1):
            xa = lerp(0 if side == 0 else W, vx0 if side == 0 else vx1)
            xb = lerp(150 if side == 0 else W - 150, vx0 + (14 if side == 0 else -14) if True else 0)
            ya0, ya1 = lerp(330, vy0 + 40), lerp(1600, vy1)
            yb0, yb1 = lerp(420, vy0 + 50), lerp(1500, vy1 - 6)
            dr.polygon([(xa, ya0), (xb, yb0), (xb, yb1), (xa, ya1)], fill=(84, 58, 36, 255), outline=(40, 26, 16, 255))
        # ceiling lamps
        ly = lerp(60, vy0); lx = cx
        r = lerp(60, 6)
        dr.ellipse([lx - r, ly, lx + r, ly + r * 0.6], fill=(255, 236, 170, 255))
    dr.line([(vx0 + 60, vy1), (cx - 260, H)], fill=(200, 160, 80, 120), width=6)
    dr.line([(vx1 - 60, vy1), (cx + 260, H)], fill=(200, 160, 80, 120), width=6)

def card_portrait(name, sub, kind="civilian"):
    w, h = 560, 740
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, h], fill=(244, 232, 200, 255))
    d.rectangle([80, 56, w - 80, 510], fill=(196, 190, 176, 255))
    put(im, kind, w / 2, 1090, 1000, shadow=False)
    d.rectangle([0, 512, w, h], fill=(244, 232, 200, 255)); d.rectangle([0, 0, w, h], outline=(120, 96, 60, 255), width=6)
    d.rectangle([80, 56, w - 80, 510], outline=INK + (255,), width=4)
    spaced_text(d, (w / 2, 580), name, font(FB, 50), RED + (255,), sp=2)
    spaced_text(d, (w / 2, 660), sub, font(FI, 38), INK + (255,))
    return im
KIROV = card_portrait("SERGEY KİROV", "Leningrad parti lideri")
NIKO = card_portrait("NİKOLAYEV", "Katil", kind="civilian").convert("LA").convert("RGBA")

def s2(t, dur):  # Kirov shot in the HQ corridor (Smolny)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    corridor(base, depth=t * 0.35)
    dr = ImageDraw.Draw(base, "RGBA")
    dr.rounded_rectangle([90, 170, W - 90, 330], 20, fill=(20, 14, 10, 170))
    spaced_text(dr, (W / 2, 250), "PARTİNİN YILDIZI", font(FB, 78), CREAM + (a_(t, 0, 0.25),), sp=4)
    k = clamp(t / 0.35)
    c = KIROV.rotate(-2, expand=True, resample=Image.BICUBIC)
    if t > 3.6:  # gunshot: card tilts and greys
        g = clamp((t - 3.6) / 0.4)
        c = Image.blend(c, c.convert("LA").convert("RGBA"), g).rotate(-10 * g, expand=True, resample=Image.BICUBIC)
    c.putalpha(Image.fromarray((np.asarray(c)[..., 3] * k).astype(np.uint8)))
    cx, cy = W / 2, 820 + (1 - ease_out(clamp(t / 0.6))) * 100
    base.alpha_composite(shadow(c), (int(cx - c.width / 2 - 18), int(cy - c.height / 2 - 14)))
    base.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))
    if 3.75 < t < 3.95:
        base.alpha_composite(Image.new("RGBA", (W, H), (255, 250, 230, 150)))
    if t > 3.75: paste_pop(base, stamp_card(["VURULDU"], 520, 150, RED, seed=3, sizes=[88], bg=BG), W / 2, 1190, t - 3.75, rot=-6)
    note(ImageDraw.Draw(base, "RGBA"))
    return base.convert("RGB")

def revolver(w=520):
    s = w / 520
    im = Image.new("RGBA", (int(560 * s), int(300 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = (30, 30, 34, 255); hi = (90, 92, 100, 255)
    def S(p): return [(x * s, y * s) for x, y in p]
    d.rectangle([x * s for x in (40, 40, 330, 78)], fill=col)                     # barrel
    d.rectangle([x * s for x in (40, 84, 300, 100)], fill=col)                    # ejector rod
    d.rounded_rectangle([x * s for x in (300, 30, 400, 130)], int(14 * s), fill=col)  # cylinder
    for k in range(3): d.line(S([(312, 52 + k * 26), (390, 52 + k * 26)]), fill=hi, width=max(1, int(4 * s)))
    d.polygon(S([(400, 30), (450, 30), (470, 60), (440, 120), (400, 130)]), fill=col)  # frame
    d.polygon(S([(430, 110), (470, 70), (540, 230), (500, 280), (450, 270)]), fill=(92, 58, 34, 255))  # grip
    d.arc([x * s for x in (360, 110, 440, 190)], 0, 180, fill=col, width=max(2, int(8 * s)))  # trigger guard
    d.polygon(S([(440, 30), (470, 6), (480, 14), (456, 40)]), fill=col)  # hammer
    return im
GUN = revolver(480)

def s3(t, dur):  # killer arrested months before with a gun... and released
    base = SCREEN_PAPER.copy().convert("RGBA"); dr = ImageDraw.Draw(base, "RGBA")
    spaced_text(dr, (W / 2, 220), "AYLAR ÖNCE", font(FB, 92), INK + (a_(t, 0, 0.25),), sp=6)
    k = clamp(t / 0.35)
    c = NIKO.rotate(3, expand=True, resample=Image.BICUBIC)
    c.putalpha(Image.fromarray((np.asarray(c)[..., 3] * k).astype(np.uint8)))
    cx, cy = 330, 700
    base.alpha_composite(shadow(c), (int(cx - c.width / 2 - 18), int(cy - c.height / 2 - 14)))
    base.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))
    if t > 2.6:
        g = GUN.rotate(-12, expand=True, resample=Image.BICUBIC)
        kk = ease_out(clamp((t - 2.6) / 0.4))
        base.alpha_composite(shadow(g), (int(820 - g.width / 2 - 10), int(780 - g.height / 2 + (1 - kk) * 80)))
        base.alpha_composite(g, (int(820 - g.width / 2), int(770 - g.height / 2 + (1 - kk) * 80)))
    if t > 3.4: paste_pop(base, stamp_card(["SİLAHLA", "YAKALANDI"], 460, 190, INK, seed=4, sizes=[64, 64], bg=BG), 790, 1010, t - 3.4, rot=-3)
    if t > 5.0: paste_pop(base, stamp_card(["SERBEST", "BIRAKILDI"], 600, 210, RED, seed=5, sizes=[74, 74], bg=BG), W / 2, 1230, t - 5.0, rot=4)
    note(ImageDraw.Draw(base, "RGBA"))
    return base.convert("RGB")

def truck(w=640):
    s = w / 640
    im = Image.new("RGBA", (int(660 * s), int(360 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = (26, 30, 26, 255)
    d.rectangle([x * s for x in (20, 60, 420, 270)], fill=(56, 64, 52, 255))      # cargo box
    for k in range(5): d.line([(40 * s + k * 80 * s, 70 * s), (40 * s + k * 80 * s, 260 * s)], fill=col, width=max(1, int(5 * s)))
    d.polygon([(430 * s, 100 * s), (560 * s, 100 * s), (630 * s, 190 * s), (630 * s, 270 * s), (430 * s, 270 * s)], fill=(60, 70, 58, 255))
    d.polygon([(450 * s, 115 * s), (550 * s, 115 * s), (600 * s, 180 * s), (450 * s, 180 * s)], fill=(170, 190, 200, 255))
    for x in (110, 330, 540):
        d.ellipse([(x - 50) * s, 230 * s, (x + 50) * s, 330 * s], fill=col)
        d.ellipse([(x - 20) * s, 260 * s, (x + 20) * s, 300 * s], fill=(120, 120, 120, 255))
    return im
TRUCK = truck(700)

def s4(t, dur):  # next day the bodyguard dies in a "truck accident"
    base = GREY.copy().convert("RGBA"); dr = ImageDraw.Draw(base, "RGBA")
    p = back(t / 0.4); s = int(104 * (0.6 + 0.4 * p))
    spaced_text(dr, (W / 2, 230), "ERTESİ GÜN", font(FB, max(10, s)), RED + (a_(t, 0, 0.2),), sp=8, stroke=3, sfill=(245, 235, 211))
    spaced_text(dr, (W / 2, 350), "KİROV'UN KORUMASI", font(FB, 64), INK + (a_(t, 0.6, 0.3),), sp=3)
    dr.rectangle([0, 1120, W, 1180], fill=(70, 66, 62, 255))
    x = -500 + ease(clamp(t / 2.4)) * 690
    tr = TRUCK
    if t > 2.4:
        tr = TRUCK.rotate(-8 * ease_out(clamp((t - 2.4) / 0.5)), expand=True, resample=Image.BICUBIC)
    base.alpha_composite(tr, (int(x), int(1140 - tr.height + 20)))
    if t > 2.4: paste_pop(base, stamp_card(["KAMYON KAZASI?"], 700, 150, RED, seed=6, sizes=[72], bg=BG), W / 2, 700, t - 2.4, rot=-4)
    if t > 1.85: spaced_text(ImageDraw.Draw(base, "RGBA"), (W / 2, 1300), "\"şüpheli bir kaza\"", font(FI, 60), INK + (a_(t, 1.85, 0.3),))
    note(ImageDraw.Draw(base, "RGBA"))
    return base.convert("RGB")

def s5(t, dur):  # Nikolayev + 13 shot
    base = GREY.copy().convert("RGBA"); dr = ImageDraw.Draw(base, "RGBA")
    p = back(t / 0.4); s = int(96 * (0.6 + 0.4 * p))
    spaced_text(dr, (W / 2, 240), "NİKOLAYEV + 13", font(FB, max(10, s)), INK + (a_(t, 0, 0.2),), sp=6)
    for i in range(14):
        k = clamp((t - 0.6 - i * 0.07) / 0.25)
        if k <= 0: continue
        row, col = divmod(i, 7)
        x = 120 + col * 140; y = 760 + row * 330
        put(base, "civilian", x, y, 280, alpha=int(255 * k), dark=0.92, shadow=False)
    if t > 1.5: paste_pop(base, stamp_card(["KURŞUNA DİZİLDİ"], 820, 160, RED, seed=7, sizes=[76], bg=BG), W / 2, 1250, t - 1.5, rot=-4)
    note(ImageDraw.Draw(base, "RGBA"))
    return base.convert("RGB")

def dossier(seed, w=300, h=380):
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tone = int(rng.integers(200, 236))
    d.rectangle([0, 0, w, h], fill=(tone, tone - 14, tone - 50, 255), outline=(110, 90, 60, 255), width=4)
    d.rectangle([24, 30, w - 24, 80], outline=(90, 70, 50, 255), width=3)
    for k in range(6): d.line([(30, 120 + k * 32), (w - 30 - int(rng.integers(0, 80)), 120 + k * 32)], fill=(90, 70, 50, 170), width=4)
    d.ellipse([w - 120, h - 120, w - 30, h - 30], outline=RED + (230,), width=6)
    return im

def s6(t, dur):  # Great Purge: hundreds of thousands
    base = PAPER_DARK.copy().convert("RGBA")
    rng = np.random.default_rng(11)
    for i in range(26):
        t0 = i * 0.13
        if t < t0: break
        k = ease_out(clamp((t - t0) / 0.35))
        x = int(rng.integers(80, W - 80)); y = int(rng.integers(500, 1500)); r = int(rng.integers(-25, 25))
        dd = dossier(i).rotate(r, expand=True, resample=Image.BICUBIC)
        base.alpha_composite(dd, (int(x - dd.width / 2), int(y - dd.height / 2 - (1 - k) * 200)))
    dr = ImageDraw.Draw(base, "RGBA")
    dr.rounded_rectangle([60, 150, W - 60, 470], 24, fill=(16, 12, 10, 215))
    p = back(t / 0.4); s = int(92 * (0.6 + 0.4 * p))
    spaced_text(dr, (W / 2, 250), "BÜYÜK TEMİZLİK", font(FB, max(10, s)), GOLD + (a_(t, 0, 0.2),), sp=5)
    spaced_text(dr, (W / 2, 380), "başladı", font(FI, 64), CREAM + (a_(t, 0.4, 0.3),))
    if t > 1.6: paste_pop(base, stamp_card(["YÜZ BİNLERCE", "ÖLÜ"], 720, 240, RED, seed=8, sizes=[78, 78], bg=BG), W / 2, 960, t - 1.6, rot=-5)
    return base.convert("RGB")

def s7(t, dur):  # ending question
    base = Image.new("RGBA", (W, H), (13, 10, 7, 255)); dr = ImageDraw.Draw(base, "RGBA")
    spaced_text(dr, (W / 2, 560), "Tetiği Nikolayev çekti…", font(FI, 64), CREAM + (a_(t, 0.0, 0.4),))
    if t > 1.95:
        p = back((t - 1.95) / 0.45); s = int(84 * (0.6 + 0.4 * p))
        spaced_text(dr, (W / 2, 780), "PEKİ EMRİ", font(FB, max(10, s)), GOLD + (a_(t, 1.95, 0.25),), sp=6)
        spaced_text(dr, (W / 2, 900), "STALİN Mİ VERDİ?", font(FB, max(10, s)), HOT + (a_(t, 1.95, 0.25),), sp=6)
    if t > 4.2:
        spaced_text(dr, (W / 2, 1080), "SENCE?", font(FB, 110), CREAM + (a_(t, 4.2, 0.25),), sp=10)
    return base.convert("RGB")

# scene boundaries (voice seconds, sentence starts from the transcript)
_B = [0.0, 3.3, 8.0, 14.5, 18.7, 21.45, 26.85, 32.4]
_F = [s1, s2, s3, s4, s5, s6, s7]
SCENES = [(f"s{i+1}", f, (_B[i + 1] - _B[i]) / SP) for i, f in enumerate(_F)]
XF = 0.3
STARTS = []; _a = 0.0
for _n, _f, _d in SCENES: STARTS.append(_a); _a += _d
TOTAL = _a
IMPACTS = {"s1": [0.5, 2.3], "s2": [3.75], "s3": [3.4, 5.0], "s4": [2.4], "s5": [1.5], "s6": [1.6], "s7": [1.95]}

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
    out = finish(im, SCENES[k][0] != "s7").astype(np.float32)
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
