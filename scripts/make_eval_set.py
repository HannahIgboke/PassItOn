"""Generate a labelled test set of realistic "phone photos" of book lists.

Parents send photos, not clean PDFs. We take lists whose contents we already know (ground truth), print them
onto a page image, then degrade the image the way a phone camera does: rotation, perspective, blur, uneven
light, JPEG compression, low resolution. Every image therefore comes with its correct answer, so we can measure
the reader's accuracy without hand-labelling.

Ground truth source (first that exists):
  data/processed/school_lists.json   (real lists; spot-check them first)
  data/sample/school_lists_SAMPLE.json

Run:  python scripts/make_eval_set.py [--variants 3]
Out:  data/eval/images/*.jpg  and  data/eval/truth.json
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from _common import DATA, EVAL

random.seed(42)
IMG_DIR = EVAL / "images"
IMG_DIR.mkdir(parents=True, exist_ok=True)


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    names = (["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"] if bold else ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf"])
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_page(school: str, session: str, items: list[dict]) -> Image.Image:
    W, margin, lh = 1240, 70, 34
    rows = sorted(items, key=lambda i: (i.get("subject", ""), i.get("class_text", "")))
    H = max(1754, 260 + lh * (len(rows) * 2 + 10))
    img = Image.new("RGB", (W, H), (252, 252, 248))
    d = ImageDraw.Draw(img)
    f, fb, fh = _font(22), _font(22, True), _font(30, True)
    d.text((W // 2, 70), school.upper(), font=fh, fill=(20, 20, 20), anchor="mm")
    d.text((W // 2, 115), f"LIST OF BOOKS FOR {session} SESSION", font=fb, fill=(20, 20, 20), anchor="mm")
    cols = [margin, margin + 60, margin + 640, margin + 900]
    y = 170
    for x, h in zip(cols, ["S/N", "TITLE", "AUTHOR", "PUBLISHER"]):
        d.text((x, y), h, font=fb, fill=(0, 0, 0))
    y += lh
    d.line([(margin, y), (W - margin, y)], fill=(0, 0, 0), width=2)
    current, n = None, 0
    for it in rows:
        head = f"{it.get('subject', '').upper()}  {it.get('class_text', '')}".strip()
        if head != current:
            y += 8
            d.text((cols[1], y), head, font=fb, fill=(0, 0, 0))
            y += lh
            current = head
        n += 1
        title = it["title"] + (f" ({it['edition_year']})" if it.get("edition_year") else "")
        for x, text in zip(cols, [str(n), title, it.get("authors", ""), it.get("publisher", "")]):
            d.text((x, y), _clip(d, text, f, (cols[cols.index(x) + 1] - x - 15) if x != cols[-1] else W - margin - x), font=f, fill=(15, 15, 15))
        y += lh
    return img.crop((0, 0, W, min(H, y + 80)))


def _clip(d: ImageDraw.ImageDraw, text: str, font, width: int) -> str:
    while text and d.textlength(text, font=font) > width:
        text = text[:-2] + "…"
    return text


def degrade(img: Image.Image, level: int) -> Image.Image:
    """level 0 = clean scan, 1 = decent phone photo, 2 = poor phone photo."""
    if level == 0:
        return img
    w, h = img.size
    bg = Image.new("RGB", (int(w * 1.15), int(h * 1.12)), random.choice([(92, 74, 58), (120, 112, 100), (60, 64, 72)]))
    bg.paste(img, ((bg.width - w) // 2, (bg.height - h) // 2))
    img = bg.rotate(random.uniform(-3, 3) * level, resample=Image.BICUBIC, expand=False, fillcolor=(70, 70, 70))
    # perspective: pull the top edge in, as when the phone is tilted
    W, H = img.size
    k = random.uniform(0.01, 0.035) * level
    coeffs = _perspective([(W * k, 0), (W * (1 - k), 0), (W, H), (0, H)], [(0, 0), (W, 0), (W, H), (0, H)])
    img = img.transform(img.size, Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    # uneven light: darker corner gradient
    shade = Image.linear_gradient("L").resize(img.size).rotate(random.choice([0, 90, 180, 270]))
    img = Image.composite(img, Image.new("RGB", img.size, (0, 0, 0)), shade.point(lambda p: 255 - int(p * 0.28 * level)))
    img = img.filter(ImageFilter.GaussianBlur(0.6 * level))
    scale = 0.75 if level == 1 else 0.55
    return img.resize((int(W * scale), int(H * scale)), Image.LANCZOS)


def _perspective(src, dst):
    import numpy as np  # Pillow ships without numpy; install it if missing (pip install numpy)
    m = []
    for (x, y), (u, v) in zip(dst, src):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    a = np.array(m, dtype=float)
    b = np.array(src, dtype=float).reshape(8)
    return np.linalg.solve(a, b).tolist()


def main() -> None:
    variants = int(sys.argv[sys.argv.index("--variants") + 1]) if "--variants" in sys.argv else 3
    src = DATA / "processed" / "school_lists.json"
    if not src.exists():
        src = DATA / "sample" / "school_lists_SAMPLE.json"
    lists = json.loads(src.read_text(encoding="utf-8"))
    truth = []
    for i, sl in enumerate(lists):
        page = render_page(sl["school"], sl["session"], sl["items"])
        for level in range(min(variants, 3)):
            name = f"list{i:03d}_q{level}.jpg"
            degrade(page, level).save(IMG_DIR / name, quality=[92, 70, 45][level])
            truth.append({"image": name, "quality": ["clean", "phone", "poor"][level], "school": sl["school"],
                          "session": sl["session"], "items": sl["items"]})
    (EVAL / "truth.json").write_text(json.dumps(truth, indent=2), encoding="utf-8")
    print(f"Wrote {len(truth)} images from {src.name} to {IMG_DIR}")


if __name__ == "__main__":
    main()
