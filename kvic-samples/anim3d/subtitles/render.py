import sys, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
DUR = 33.917
NF = round(DUR * FPS)
FD = "/tmp/claude-0/s/997141019276/scratchpad/fonts/"
F_DLG = ImageFont.truetype(FD + "Pretendard-Bold.otf", 62)
F_NAR = ImageFont.truetype(FD + "Pretendard-ExtraBold.otf", 60)
F_NAR_BIG = ImageFont.truetype(FD + "Pretendard-Black.otf", 84)

def wrap(text, font, maxw):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if font.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines

def dialogue_sprite(text):
    lines = wrap(text, F_DLG, 900)
    lh = 80
    pad = 30
    w = int(max(F_DLG.getlength(l) for l in lines)) + pad * 2
    h = lh * len(lines) + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # soft shadow
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    for i, l in enumerate(lines):
        x = (w - F_DLG.getlength(l)) / 2
        d.text((x + 3, pad + i * lh + 5), l, font=F_DLG, fill=(0, 0, 0, 150), stroke_width=7, stroke_fill=(0, 0, 0, 150))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(5)))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = (w - F_DLG.getlength(l)) / 2
        d.text((x, pad + i * lh), l, font=F_DLG, fill=(255, 255, 255, 255), stroke_width=6, stroke_fill=(20, 20, 20, 255))
    return img

def narration_sprite(text, font=F_NAR):
    lines = wrap(text, font, 900)
    lh = int(font.size * 1.3)
    pad = 50
    w = int(max(font.getlength(l) for l in lines)) + pad * 2
    h = lh * len(lines) + pad * 2
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    for i, l in enumerate(lines):
        x = (w - font.getlength(l)) / 2
        d.text((x, pad + i * lh), l, font=font, fill=(255, 196, 60, 230), stroke_width=10, stroke_fill=(255, 196, 60, 230))
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(Image.new("RGBA", (w, h), (0, 0, 0, 0)), glow)
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        x = (w - font.getlength(l)) / 2
        d.text((x, pad + i * lh), l, font=font, fill=(255, 250, 235, 255), stroke_width=3, stroke_fill=(110, 70, 10, 255))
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
    (24.22, 26.95, "n", "첫 서비스를 함께 세상에 내놓았어요.", 340),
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
        sp = narration_sprite(t, F_NAR_BIG); y = s[4]
    sprites.append((st, en, k, sp, y))

def ease_out(x):
    return 1 - (1 - x) ** 3

def frame(i):
    t = i / FPS
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for st, en, k, sp, y in sprites:
        if not (st <= t < en):
            continue
        if k == "d":
            fi, fo = 0.08, 0.08
            a = min(1, (t - st) / fi, (en - t) / fo)
            dy = 0
        else:
            fi, fo = 0.35, 0.25
            p = min(1, (t - st) / fi)
            a = min(ease_out(p), (en - t) / fo)
            dy = (1 - ease_out(p)) * 28
        a = max(0, min(1, a))
        s2 = sp
        if a < 1:
            s2 = sp.copy()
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
