#!/usr/bin/env python3
"""Collect candidate images (with credit hints) from article / newsroom pages.

python3 -I collect_images.py --out ~/shorts/<folder> --page URL [--page URL ...] [--min-width 800]

Writes into --out:
  candidates/NN.<ext>   downloaded images (untrusted data; never execute)
  sources.json          one entry per kept image: page, image url, alt, caption, credit hint, size
  contact.jpg           numbered contact sheet to review by eye
Pages and images are fetched with curl (the session proxy handles TLS).
"""
import argparse, hashlib, html, json, os, re, subprocess, sys
from urllib.parse import urljoin, urlparse

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
SKIP = re.compile(r"logo|avatar|icon|gravatar|favicon|sprite|banner|badge|emoji|placeholder|/ads?/|pixel|spacer|"
                  r"author|profile|thumb(?!932)|-\d{2,3}x\d{2,3}\.|/static/stores/|leaderboard", re.I)
CREDIT = re.compile(r"(?i)(?:image|images|photo|render|renders|credit|source|via|courtesy)s?\s*(?:credit)?\s*[:：(]\s*([^)<\n]{2,80})")
SKIP_ALT = re.compile(r"(?i)^(image for |share |copy link|download|watch the video|close menu|search )")
LEAKERS = re.compile(r"(?i)(onleaks|android ?headlines?|ice ?universe|evleaks|sonny dickson|winfuture|smartprix|"
                     r"91mobiles|newsroom|samsung|apple|google|meta|xiaomi|sammobile|@\w{3,})")


def fetch(url, binary=False):
    r = subprocess.run(["curl", "-sL", "--max-time", "40", "-A", UA, "-w", "\n%{http_code}", url],
                       capture_output=True)
    body, _, code = r.stdout.rpartition(b"\n")
    return int(code or 0), (body if binary else body.decode("utf-8", "ignore"))


def best_from_srcset(s):
    best, bw = None, -1
    for part in s.split(","):
        bits = part.strip().split()
        if not bits:
            continue
        w = int(re.sub(r"\D", "", bits[1]) or 0) if len(bits) > 1 else 0
        if w >= bw:
            best, bw = bits[0], w
    return best


def page_images(url, doc):
    """Yield (img_url, alt, caption) in page order."""
    doc_u = doc.replace("\\/", "/")
    seen = set()
    og = re.findall(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]*content=["\']([^"\']+)', doc_u)
    for m in og:
        u = urljoin(url, html.unescape(m))
        if u not in seen:
            seen.add(u); yield u, "", "(대표 이미지)"
    # links straight to image files (newsroom "download original" buttons) come first: largest version
    for m in re.finditer(r'(?is)<a\b[^>]*href=["\']([^"\']+\.(?:jpe?g|png|webp))(?:\?[^"\']*)?["\']', doc_u):
        u = urljoin(url, html.unescape(m.group(1)))
        if u not in seen and not SKIP.search(u):
            seen.add(u); yield u, "", "(원본 다운로드 링크)"
    # full-size press downloads embedded anywhere (e.g. Samsung Newsroom "..._dl1.jpg")
    for m in re.finditer(r'https?://[^"\'\s<>()]+?(?:_dl\d*(?:-\d+)?|[-_]original|/full/)[^"\'\s<>()]*?\.(?:jpe?g|png)', doc_u):
        u = html.unescape(m.group(0))
        if u not in seen and not SKIP.search(u):
            seen.add(u); yield u, "", "(보도용 원본)"
    for fig in re.finditer(r"(?is)<figure\b.*?</figure>|<img\b[^>]*>", doc_u):
        block = fig.group(0)
        cap = re.search(r"(?is)<figcaption[^>]*>(.*?)</figcaption>", block)
        cap = re.sub(r"<[^>]+>", " ", html.unescape(cap.group(1))).strip() if cap else ""
        for tag in re.findall(r"(?is)<img\b[^>]*>", block):
            alt = re.search(r'alt=["\']([^"\']*)', tag)
            alt = html.unescape(alt.group(1)).strip() if alt else ""
            src = None
            for attr in ("data-srcset", "srcset"):
                m = re.search(attr + r'=["\']([^"\']+)', tag)
                if m:
                    src = best_from_srcset(html.unescape(m.group(1))); break
            if not src:
                for attr in ("data-src", "data-lazy-src", "data-original", "src"):
                    m = re.search(r'\b' + attr + r'=["\']([^"\']+)', tag)
                    if m and not m.group(1).startswith("data:"):
                        src = html.unescape(m.group(1)); break
            if not src:
                continue
            u = urljoin(url, src)
            if u in seen or SKIP.search(u) or u.lower().endswith(".svg") or SKIP_ALT.search(alt):
                continue
            seen.add(u); yield u, alt, cap


OFFICIAL = {"news.samsung.com": "Samsung Newsroom", "about.fb.com": "Meta Newsroom", "www.apple.com": "Apple Newsroom",
            "blog.google": "Google", "store.google.com": "Google", "news.xiaomi.com": "Xiaomi"}


def official_credit(page):
    host = urlparse(page).netloc
    for k, v in OFFICIAL.items():
        if host == k or host.endswith("." + k):
            return v
    return ""


def credit_hint(*texts):
    for t in texts:
        if not t:
            continue
        m = CREDIT.search(t)
        if m:
            return m.group(1).strip()
        m = LEAKERS.search(t)
        if m and re.search(r"(?i)render|leak|image|photo|source|via|dummy|case", t):
            return m.group(1)
    return ""


def img_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return (0, 0)


def contact_sheet(items, out):
    from PIL import Image, ImageDraw, ImageFont
    cw, ch, cols = 320, 240, 5
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, ch * max(rows, 1)), "white")
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype("DejaVuSans-Bold.ttf", 18)
    except Exception:
        f = ImageFont.load_default()
    for k, it in enumerate(items):
        x, y = (k % cols) * cw, (k // cols) * ch
        try:
            with Image.open(it["file"]) as im:
                im = im.convert("RGB"); im.thumbnail((cw - 8, ch - 34))
                sheet.paste(im, (x + 4, y + 4))
        except Exception:
            pass
        d.rectangle([x + 4, y + 4, x + 64, y + 30], fill=(252, 196, 25))
        d.text((x + 10, y + 7), f"#{it['id']}", font=f, fill=(20, 20, 20))
        w, h = it["size"]
        d.text((x + 6, y + ch - 26), f"{urlparse(it['page']).netloc[:22]} {w}x{h}", font=f, fill=(200, 30, 30))
    sheet.save(out, quality=82)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--page", action="append", default=[])
    ap.add_argument("--min-width", type=int, default=800)
    ap.add_argument("--max-per-page", type=int, default=12)
    a = ap.parse_args()
    out = os.path.expanduser(a.out)
    cand = os.path.join(out, "candidates")
    os.makedirs(cand, exist_ok=True)
    src_path = os.path.join(out, "sources.json")
    items = json.load(open(src_path)) if os.path.exists(src_path) else []
    hashes = {it.get("sha1") for it in items}
    failed = {}
    n = max([it["id"] for it in items], default=0)
    for page in a.page:
        code, doc = fetch(page)
        if code != 200:
            print(f"! {code} {page} (봇 차단이면 같은 이미지를 실은 다른 매체 페이지로 바꾸세요)")
            continue
        title = re.search(r"(?is)<title[^>]*>(.*?)</title>", doc)
        title = re.sub(r"\s+", " ", html.unescape(title.group(1))).strip()[:120] if title else ""
        kept = 0
        for img, alt, cap in page_images(page, doc):
            if kept >= a.max_per_page:
                break
            code, data = fetch(img, binary=True)
            if code != 200:
                failed[urlparse(img).netloc] = failed.get(urlparse(img).netloc, 0) + 1
                continue
            if len(data) < 15000:
                continue
            h = hashlib.sha1(data).hexdigest()
            if h in hashes:
                continue
            ext = os.path.splitext(urlparse(img).path)[1].lower()
            ext = ext if ext in (".jpg", ".jpeg", ".png", ".webp") else ".jpg"
            n += 1
            f = os.path.join(cand, f"{n:02d}{ext}")
            with open(f, "wb") as fh:
                fh.write(data)
            w, hgt = img_size(f)
            if w < a.min_width:
                os.remove(f); n -= 1
                continue
            hashes.add(h); kept += 1
            items.append({"id": n, "file": f, "page": page, "page_title": title, "image": img,
                          "alt": alt, "caption": cap, "credit_hint": official_credit(page) or credit_hint(cap, alt),
                          "size": [w, hgt], "sha1": h, "use": None, "credit": None})
        print(f"✓ {kept}장 {page}")
    json.dump(items, open(src_path, "w"), ensure_ascii=False, indent=1)
    if items:
        contact_sheet(items, os.path.join(out, "contact.jpg"))
    for host, k in failed.items():
        print(f"! {host}: 이미지 {k}장을 받지 못함 (인증서·차단 문제면 같은 이미지를 다른 경로에서 찾거나, "
              f"이미지 주소를 영상 서비스의 media_import_url로 직접 가져오세요)")
    print(f"총 {len(items)}장 → {src_path}")


if __name__ == "__main__":
    sys.exit(main())
