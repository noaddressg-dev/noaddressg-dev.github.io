import math, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops

W, H, FPS = 1080, 1920, 24
DUR = 6.0417
NF = round(DUR * FPS)
FD = "/tmp/claude-0/s/997141019276/scratchpad/fonts/"
JUA = FD + "Jua-Regular.ttf"
random.seed(7)

plate = Image.open("plate_raw.png").convert("RGB").resize((W, H), Image.LANCZOS)
BX, BY = 540, 1305  # bulb centre

# bulb "off" version: desaturate + dim inside a soft ellipse
mask = Image.new("L", (W, H), 0)
ImageDraw.Draw(mask).ellipse((BX - 190, BY - 200, BX + 190, BY + 190), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(30))
off = ImageEnhance.Brightness(ImageEnhance.Color(plate).enhance(0.15)).enhance(0.93)
plate_off = Image.composite(off, plate, mask)

# glow halo
halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(halo).ellipse((BX - 230, BY - 240, BX + 230, BY + 200), fill=(255, 214, 90, 200))
halo = halo.filter(ImageFilter.GaussianBlur(70))

def glyph(ch, size, face, side, depth=None, sp=0):
    f = ImageFont.truetype(FD + "Pretendard-Black.otf", int(size * 0.95)) if ch in "‘’,." else ImageFont.truetype(JUA, size)
    depth = depth or max(6, size // 14)
    l, t, r, b = f.getbbox(ch)
    m = 40
    w, h = int(r - l) + m * 2 + 20, int(b - t) + m * 2 + depth + 20
    ox, oy = m - l, m - t
    a = Image.new("L", (w, h), 0)
    ImageDraw.Draw(a).text((ox, oy), ch, font=f, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # soft cast shadow
    sh = Image.new("RGBA", (w, h), (55, 90, 105, 0))
    sh.putalpha(a.point(lambda v: int(v * 0.45)))
    sh = ImageChops.offset(sh, 10, depth + 12).filter(ImageFilter.GaussianBlur(10))
    out = Image.alpha_composite(out, sh)
    # extrusion
    for i in range(depth, 0, -1):
        layer = Image.new("RGBA", (w, h), side + (0,))
        layer.putalpha(ImageChops.offset(a, 0, i))
        out = Image.alpha_composite(out, layer)
    # face with soft vertical gradient
    grad = Image.new("RGBA", (w, h))
    gd = ImageDraw.Draw(grad)
    for y in range(h):
        k = 1.0 + 0.06 * (1 - y / h) - 0.03
        gd.line((0, y, w, y), fill=tuple(min(255, int(c * k)) for c in face) + (255,))
    grad.putalpha(a)
    out = Image.alpha_composite(out, grad)
    # subtle top-left highlight rim
    hl = ImageChops.subtract(a, ImageChops.offset(a, 2, 3))
    hlay = Image.new("RGBA", (w, h), (255, 255, 255, 0)); hlay.putalpha(hl.point(lambda v: int(v * 0.5)))
    out = Image.alpha_composite(out, hlay)
    adv = f.getlength(ch) + sp
    return out, ox, oy, adv, f

def line(text, size, face, side, cx, cy, sp=0):
    """returns list of [sprite, x, y] with positions of each glyph sprite top-left"""
    items, total = [], 0
    gl = [glyph(c, size, face, side, sp=sp) for c in text]
    total = sum(g[3] for g in gl) - sp
    f = gl[0][4]
    asc, desc = f.getmetrics()
    x = cx - total / 2
    base_top = cy - (asc + desc) / 2
    for c, g in zip(text, gl):
        spr, ox, oy, adv, _ = g
        if c != " ":
            items.append([spr, x - ox, base_top - oy + (oy - (f.getbbox(c)[1] * 0 + oy))])
        x += adv
    return items

COOL_F, COOL_S = (238, 243, 245), (146, 170, 181)
CREAM_F, CREAM_S = (250, 243, 226), (212, 193, 160)
YEL_F, YEL_S = (255, 212, 96), (219, 156, 46)

L1_cool = line("‘회사", 230, COOL_F, COOL_S, W / 2, 560)
L1_warm = line("‘회사", 230, CREAM_F, CREAM_S, W / 2, 560)
L2A = line("생기면 오세요’", 132, COOL_F, COOL_S, W / 2, 820)
TA = line("에서,", 92, COOL_F, COOL_S, W / 2, 985)
L2B = line("같이", 132, YEL_F, YEL_S, 0, 0) and None
# B line: '같이' yellow + ' 만들어요’' cream, laid out as one line
def mixed_line(parts, size, cx, cy, sp=0):
    gl = []
    for text, fc, sc in parts:
        for c in text:
            gl.append((c, glyph(c, size, fc, sc, sp=sp)))
    total = sum(g[1][3] for g in gl) - sp
    f = [g for c, g in gl if c not in "‘’,."][0][4]
    asc, desc = f.getmetrics()
    x = cx - total / 2; top = cy - (asc + desc) / 2
    items = []
    for c, (spr, ox, oy, adv, _) in gl:
        if c != " ":
            items.append([spr, x - ox, top - oy - (size * 0.16 if c in "‘’" else 0)])
        x += adv
    return items
# fix line() to use the same simple top placement
def line(text, size, face, side, cx, cy, sp=0):
    return mixed_line([(text, face, side)], size, cx, cy, sp)
L1_cool = line("‘회사", 230, COOL_F, COOL_S, W / 2, 560)
L1_warm = line("‘회사", 230, CREAM_F, CREAM_S, W / 2, 560)
L2A = line("생기면 오세요’", 132, COOL_F, COOL_S, W / 2, 820)
TA = line("에서,", 92, COOL_F, COOL_S, W / 2, 985)
L2B = mixed_line([("같이", YEL_F, YEL_S), (" 만들어요’", CREAM_F, CREAM_S)], 132, W / 2, 820)
TB = line("로.", 92, CREAM_F, CREAM_S, W / 2, 985)
VS = line("벤처스튜디오", 124, YEL_F, YEL_S, W / 2, 1640, sp=10)

def back_out(p):
    c1, c3 = 1.9, 2.9
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2

def ease_out(p):
    return 1 - (1 - p) ** 3

def paste(canvas, spr, x, y, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.01 or scale <= 0.02:
        return
    s = spr
    if abs(scale - 1) > 0.005:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.1:
        s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        s = s.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * alpha)))
    cx, cy = x + spr.width / 2, y + spr.height / 2
    canvas.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))

def pop(canvas, items, t0, stagger, t, dur=0.38):
    for i, (spr, x, y) in enumerate(items):
        p = (t - (t0 + i * stagger)) / dur
        if p <= 0:
            continue
        p = min(1, p)
        paste(canvas, spr, x, y - (1 - ease_out(p)) * 50, scale=0.35 + 0.65 * back_out(p), alpha=min(1, p * 3))

def fall(canvas, items, t0, stagger, t, dur=0.42):
    for i, (spr, x, y) in enumerate(items):
        p = (t - (t0 + i * stagger)) / dur
        if p <= 0:
            paste(canvas, spr, x, y); continue
        if p >= 1:
            continue
        rot = (12 if i % 2 else -10) * p
        paste(canvas, spr, x, y + p * p * 170, scale=1 - 0.15 * p, alpha=1 - p, rot=rot)

# confetti burst
COLORS = [(255, 212, 96), (250, 243, 226), (255, 255, 255), (255, 190, 80), (240, 228, 200)]
def make_bits(n, t0, spread=1.0):
    bits = []
    for _ in range(n):
        ang = random.uniform(-math.pi * 0.95, -math.pi * 0.05)
        v = random.uniform(500, 1050) * spread
        bits.append(dict(t0=t0, vx=math.cos(ang) * v, vy=math.sin(ang) * v, c=random.choice(COLORS),
                         s=random.uniform(9, 20), r0=random.uniform(0, 360), vr=random.uniform(-400, 400),
                         star=random.random() < 0.3))
    return bits
BITS = make_bits(34, 2.45) + make_bits(22, 4.98, 0.8)

def draw_bits(canvas, t):
    d = ImageDraw.Draw(canvas)
    for b in BITS:
        dt = t - b["t0"]
        if dt <= 0 or dt > 1.8:
            continue
        x = BX + b["vx"] * dt
        y = BY - 60 + b["vy"] * dt + 900 * dt * dt
        a = int(255 * max(0, min(1, 1.6 - dt)))
        s = b["s"]; r = math.radians(b["r0"] + b["vr"] * dt)
        if b["star"]:
            pts = []
            for k in range(10):
                rr = s if k % 2 == 0 else s * 0.45
                aa = r + k * math.pi / 5
                pts.append((x + rr * math.cos(aa), y + rr * math.sin(aa)))
        else:
            hw, hh = s * 0.6, s * 0.3
            pts = [(x + hw * math.cos(r) - hh * math.sin(r) * sx, y + hw * math.sin(r) + hh * math.cos(r) * sx)
                   for sx in (1,) for _ in [0]]
            pts = [(x + px * math.cos(r) - py * math.sin(r), y + px * math.sin(r) + py * math.cos(r))
                   for px, py in [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]]
        d.polygon(pts, fill=b["c"] + (a,))

# floating dust
DUST = [(random.uniform(60, W - 60), random.uniform(200, 1800), random.uniform(3, 6), random.uniform(0, 6.28), random.uniform(18, 40)) for _ in range(26)]

def frame(i):
    t = i / FPS
    z = 1.0 + 0.035 * (t / DUR)
    # bulb on/off
    on = max(0.0, min(1.0, (t - 2.42) / 0.14))
    base = Image.blend(plate_off, plate, on) if on < 1 else plate
    if z > 1.0005:
        cw, ch = W / z, H / z
        base = base.crop(((W - cw) / 2, (H - ch) / 2 + 10 * (z - 1) * H / 2 * 0, (W + cw) / 2, (H + ch) / 2)).resize((W, H), Image.BICUBIC)
    c = base.convert("RGBA")
    # halo
    if on > 0:
        pulse = 1.0 + 0.6 * math.exp(-((t - 2.5) / 0.25) ** 2) + 0.5 * math.exp(-((t - 5.05) / 0.28) ** 2)
        ha = min(1, on * 0.55 * pulse + 0.04 * math.sin(t * 5))
        h2 = halo.copy(); h2.putalpha(halo.getchannel("A").point(lambda v: int(min(255, v * ha))))
        c = Image.alpha_composite(c, h2)
    # dust
    d = ImageDraw.Draw(c)
    for (x, y, r, ph, sp) in DUST:
        yy = (y - sp * t) % H
        a = int(70 + 50 * math.sin(ph + t * 2))
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 255, 255, a))
    # line 1 '회사'
    if t < 2.3:
        pop(c, L1_cool, 0.32, 0.07, t)
    else:
        k = min(1, (t - 2.3) / 0.3)
        bounce = 1 + 0.08 * math.sin(math.pi * k)
        for (s1, x, y), (s2, _, _) in zip(L1_cool, L1_warm):
            paste(c, s1, x, y, scale=bounce, alpha=1 - k)
            paste(c, s2, x, y, scale=bounce, alpha=k)
    # line 2 A then B
    if t < 2.1:
        pop(c, L2A, 0.62, 0.05, t)
        pop(c, TA, 1.35, 0.06, t)
    else:
        fall(c, L2A, 2.1, 0.03, t)
        fall(c, TA, 2.1, 0.03, t)
    pop(c, L2B, 2.5, 0.055, t)
    pop(c, TB, 3.25, 0.06, t)
    # venture studio
    pop(c, VS, 4.95, 0.06, t, dur=0.42)
    draw_bits(c, t)
    return c.convert("RGB")

if __name__ == "__main__":
    if sys.argv[1] == "still":
        for tt in map(float, sys.argv[2:]):
            frame(round(tt * FPS)).save(f"mg_{tt}.png")
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
    for i in range(NF):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait()
