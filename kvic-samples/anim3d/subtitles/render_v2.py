import sys, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
DUR = 33.917
NF = round(DUR * FPS)
FD = "/tmp/claude-0/s/997141019276/scratchpad/fonts/"
F_DLG = ImageFont.truetype(FD + "GowunDodum-Regular.ttf", 60)
F_NAR = ImageFont.truetype(FD + "GowunBatang-Bold.ttf", 62)
F_NAR_BIG = ImageFont.truetype(FD + "GowunBatang-Bold.ttf", 92)
SP_DLG, SP_NAR, SP_BIG = 1, 4, 12


def slen(text, font, sp):
    return sum(font.getlength(c) for c in text) + sp * max(0, len(text) - 1)

def sdraw(d, xy, text, font, sp, **kw):
    x, y = xy
    for c in text:
        d.text((x, y), c, font=font, **kw)
        x += font.getlength(c) + sp

def wrap(text, font, maxw, sp):
    if "\n" in text:
        return text.split("\n")
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if slen(t, font, sp) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines

def dialogue_sprite(text):
    f, sp = F_DLG, SP_DLG
    lines = wrap(text, f, 900, sp)
    lh, pad = 84, 40
    w = int(max(slen(l, f, sp) for l in lines)) + pad * 2
    h = lh * len(lines) + pad * 2
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    for i, l in enumerate(lines):
        x = (w - slen(l, f, sp)) / 2
        sdraw(d, (x, pad + i * lh + 3), l, f, sp, fill=(25, 18, 12, 200), stroke_width=8, stroke_fill=(25, 18, 12, 200))
    img = sh.filter(ImageFilter.GaussianBlur(9))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = (w - slen(l, f, sp)) / 2
        sdraw(d, (x, pad + i * lh), l, f, sp, fill=(255, 253, 248, 255), stroke_width=2, stroke_fill=(60, 45, 35, 220))
    return img

def narration_sprite(text, font=None, sp=None):
    font = font or F_NAR; sp = SP_NAR if sp is None else sp
    lines = wrap(text, font, 920, sp)
    lh, pad = int(font.size * 1.45), 60
    w = int(max(slen(l, font, sp) for l in lines)) + pad * 2
    h = lh * len(lines) + pad * 2
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    for i, l in enumerate(lines):
        x = (w - slen(l, font, sp)) / 2
        sdraw(d, (x, pad + i * lh), l, font, sp, fill=(255, 190, 90, 170), stroke_width=12, stroke_fill=(255, 190, 90, 170))
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(shadow)
    for i, l in enumerate(lines):
        x = (w - slen(l, font, sp)) / 2
        sdraw(d, (x, pad + i * lh + 2), l, font, sp, fill=(70, 40, 10, 200), stroke_width=4, stroke_fill=(70, 40, 10, 200))
    img = Image.alpha_composite(glow, shadow.filter(ImageFilter.GaussianBlur(4)))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = (w - slen(l, font, sp)) / 2
        sdraw(d, (x, pad + i * lh), l, font, sp, fill=(255, 247, 228, 255))
    return img

# (start, end, kind, text, y_center, font)
DLG_Y = 1560
SUBS = [
    (0.40, 2.75, "d", "아이디어는 좋네요. 팀은요?"),
    (2.90, 4.25, "d", "…아직 혼자예요."),
    (4.40, 7.30, "d", "그럼, 회사가 생기면 다시 오세요."),
    (13.35, 16.25, "d", "팀도, 회사도… 아직 없어요."),
    (16.45, 17.52, "d", "괜찮아요."),
    (17.58, 19.90, "d", "그거, 같이 만들려고 만난 거예요."),
    (27.00, 27.95, "d", "와!"),
    # narration: (start, end, 'n', text, y)
    (8.55, 10.95, "n", "같은 날,", 300),
    (9.42, 10.95, "n", "다른 미팅.", 390),
    (20.30, 22.32, "n", "필요한 팀원을 함께 채우고,", 320),
    (22.38, 24.15, "n", "첫 제품을 함께 만들고,", 320),
    (24.22, 26.95, "n", "첫 서비스를 함께\n세상에 내놓았어요.", 340),
    (28.35, 32.70, "n", "‘회사 생기면 오세요’에서,", 300),
    (30.30, 32.70, "n", "‘회사, 같이 만들어요’로.", 390),
    (32.85, DUR, "nb", "벤처스튜디오.", 340),
]

sprites = []
for s in SUBS:
    st, en, k, t = s[:4]
    if k == "d":
        sp = dialogue_sprite(t); y = DLG_Y
    elif k == "n":
        sp = narration_sprite(t); y = s[4]
    else:
        sp = narration_sprite(t, F_NAR_BIG, SP_BIG); y = s[4]
    sprites.append((st, en, k, sp, y))

def ease_out(x):
    return 1 - (1 - x) ** 3

def frame(i):
    t = i / FPS
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for st, en, k, sp, y in sprites:
        if not (st <= t < en):
            continue
        blur = 0
        if k == "d":
            fi, fo = 0.18, 0.18
            a = min(1, (t - st) / fi, (en - t) / fo)
            dy = 0
        else:
            fi, fo = 0.7, 0.35
            p = min(1, (t - st) / fi)
            a = min(ease_out(p), (en - t) / fo)
            dy = (1 - ease_out(p)) * 14
            blur = (1 - ease_out(p)) * 6
        a = max(0, min(1, a))
        s2 = sp
        if blur > 0.3:
            s2 = sp.filter(ImageFilter.GaussianBlur(blur))
        if a < 1:
            s2 = s2.copy()
            al = s2.getchannel("A").point(lambda v: int(v * a))
            s2.putalpha(al)
        x = (W - sp.width) // 2
        yy = int(y - sp.height / 2 + dy)
        out.alpha_composite(s2, (x, yy))
    return out

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        for t in map(float, sys.argv[2:]):
            frame(round(t * FPS)).save(f"still_{t}.png")
        sys.exit()
    out = sys.argv[2]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
                          "-alpha_bits", "16", "-vendor", "apl0", out], stdin=subprocess.PIPE)
    blank = Image.new("RGBA", (W, H), (0, 0, 0, 0)).tobytes()
    for i in range(NF):
        t = i / FPS
        if any(st <= t < en for st, en, *_ in sprites):
            p.stdin.write(frame(i).tobytes())
        else:
            p.stdin.write(blank)
    p.stdin.close(); p.wait()
