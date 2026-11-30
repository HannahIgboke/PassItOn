"""Make sample school lists for testing the AI list reader.

Creates, in samples/ai-reading/:
  01_photo_printed_jss1.jpg     a printed JSS1 list photographed on a table (phone photo look)
  02_handwritten_ss1.jpg        an SS1 list copied by hand onto ruled paper
  03_scanned_primary4.pdf       a scanned Primary 4 list (image only, no text layer)
  expected.json                 what a correct reading should return, to compare against

The school, "Oakridge Model College, Akure", is made up. The book titles are real titles from the
FME 2026-2028 approved list (plus a few books that are not on it, and stationery the reader must skip),
so the matcher and the "approved" checks have something real to work with.

Run:  python scripts/make_test_lists.py
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "samples" / "ai-reading"
FONTS = ROOT / "web" / "node_modules" / "@fontsource"
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
HAND = FONTS / "patrick-hand" / "files" / "patrick-hand-latin-400-normal.woff"

SCHOOL = "OAKRIDGE MODEL COLLEGE, AKURE"
SESSION = "2027/2028"

# (subject, title, authors, publisher, price)  -- price None = not shown on the list
JSS1 = [
    ("Mathematics", "Upgraded Mathematics for JSS 1", "Adeniyi Adebowale & Inyang Effaemiodeh", "Tanus", 4500),
    ("English Studies", "New Concept English for Junior Secondary Schools 1", "Ademola-Adeoye F. et al", "Learn Africa", 4300),
    ("English Studies", "Oxford Advanced Learner's Dictionary (10th Ed.)", "A.S. Hornby", "Oxford", 18500),
    ("Intermediate Science", "Extension Intermediate Science for JSS 1", "Chukwuma Obiora et al", "Extension", 4800),
    ("Social & Citizenship Studies", "TANUS Social and Citizenship Studies for JSS", "Ajayi Abimbola", "Tanus", 3900),
    ("Nigerian History", "Nigerian History for Junior Secondary Schools 1", "I. Yandaki, O.O. Aina et al", "Learn Africa", 3600),
    ("Digital Technologies", "Digital Technologies for Junior Secondary School 1", "S.I. Iginla et al", "Learn Africa", 4200),
    ("Business Studies", "Excellent Business Studies for JSS", "Blessing Ngozi Ekwe", "Chidozi", 3800),
    ("C.R.S", "Christian Religious Study for JSS 1", "A.A. Adeyinka et al", "Learn Africa", 3500),
    ("Yoruba", "Ede ati Asa Yoruba Iwe Kinni", "Oyebamiji Mustapha", "University Press", 3200),
    ("French", "Le Francais Facile 1", "N. Ogunbanjo", "Spectrum", 4000),
    ("Literature", "The Drummer Boy", "Cyprian Ekwensi", "Heinemann", 1800),
]
JSS1_STATIONERY = ["20 Leaves exercise books x 12", "Mathematical set (1)", "Graph book (1)"]

SS1 = [
    ("Mathematics", "New Concept Mathematics for Senior Secondary Schools 1", "Odogwu H. et al", "Learn Africa"),
    ("English", "Senior Secondary New Concept English 1", "J. Eyisi et al", "Learn Africa"),
    ("Chemistry", "STANPLACE Chemistry Senior Secondary School 1", "Philomine Joseph et al", "Stanplace"),
    ("Economics", "Contemporary Economics for SSS", "T.A. Bakare-Aremu et al", "Learn Africa"),
    ("Government", "Contemporary Government for SSS", "G.S. Okewole et al", "Learn Africa"),
    ("Citizenship & Heritage", "Citizenship and Heritage Studies for SSS 1", "J. Hussain et al", "Yaliam"),
    ("Digital Tech.", "Digital Technology for SSS Book 1", "S.I. Iginla et al", "Learn Africa"),
    ("Physics", "New School Physics for SSS", "M.W. Anyakoha", "Africana First"),
    ("Biology", "Modern Biology for SSS", "Sarojini Ramalingam", "Africana First"),
]

P4 = [
    ("Mathematics", "Eduwaves Mathematics for Primary Schools 4", "Mbe Nja et al", "Eduwaves", 3300),
    ("English Studies", "Nigeria Primary English 4 (5th Edition)", "F. Ademola-Adeoye et al", "Learn Africa", 3400),
    ("Basic Science & Tech.", "TANUS Basic Science and Technology for Primary Schools Book 4", "Anakor V.C.", "Tanus", 3100),
    ("Basic Digital Literacy", "Basic Digital Literacy for Primary Schools 4", "J.G. Johnson et al", "Learn Africa", 2900),
    ("Social & Citizenship", "Social and Citizenship Studies for Primary Schools 4", "J.A. Adeyanju et al", "Learn Africa", 3000),
    ("Nigerian History", "New Smart History for Primary Schools 4", "Aloo Akinkumi et al", "Cambridge", 3200),
    ("C.C.A.", "Cultural and Creative Arts Primary 4", "A.K. Badaru et al", "Learn Africa", 2800),
    ("Pre-Vocational", "Prevocational Studies Pry 4", "A.A. Adebisi et al", "Learn Africa", 2700),
]


def font(path, size):
    return ImageFont.truetype(str(path), size)


def wrap(draw, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=f) <= width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# 1. Printed JSS1 list, photographed
# ---------------------------------------------------------------------------
def printed_page(title_class, rows, stationery, with_price=True) -> Image.Image:
    W, H = 1240, 1754
    page = Image.new("RGB", (W, H), (252, 251, 247))
    d = ImageDraw.Draw(page)
    h1, h2, body, bold = font(SERIF_B, 40), font(SERIF_B, 30), font(SERIF, 24), font(SERIF_B, 24)
    y = 80
    for line, f in [(SCHOOL, h1), (f"LIST OF TEXTBOOKS FOR {SESSION} ACADEMIC SESSION", h2), (title_class, h2)]:
        d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f, fill=(20, 20, 20))
        y += 56
    y += 20
    cols = [70, 140, 390, 820, 1010, 1170] if with_price else [70, 140, 390, 900, 1170]
    heads = ["S/N", "SUBJECT", "TITLE / AUTHOR", "PUBLISHER", "PRICE (N)"] if with_price else ["S/N", "SUBJECT", "TITLE / AUTHOR", "PUBLISHER"]
    d.rectangle([cols[0], y, cols[-1], y + 44], outline=(0, 0, 0), width=2)
    for i, h in enumerate(heads):
        d.text((cols[i] + 8, y + 9), h, font=bold, fill=(0, 0, 0))
    for x in cols[1:-1]:
        d.line([x, y, x, y + 44], fill=(0, 0, 0), width=2)
    y += 44
    for n, r in enumerate(rows, 1):
        subject, title, authors, publisher = r[:4]
        cell = wrap(d, f"{title} by {authors}", body, cols[3] - cols[2] - 16)
        sub = wrap(d, subject, body, cols[2] - cols[1] - 16)
        pub = wrap(d, publisher, body, cols[4] - cols[3] - 16)
        rh = 14 + 30 * max(len(cell), len(sub), len(pub))
        d.rectangle([cols[0], y, cols[-1], y + rh], outline=(0, 0, 0), width=1)
        for x in cols[1:-1]:
            d.line([x, y, x, y + rh], fill=(0, 0, 0), width=1)
        d.text((cols[0] + 8, y + 7), str(n), font=body, fill=(0, 0, 0))
        for i, ln in enumerate(sub):
            d.text((cols[1] + 8, y + 7 + 30 * i), ln, font=body, fill=(0, 0, 0))
        for i, ln in enumerate(cell):
            d.text((cols[2] + 8, y + 7 + 30 * i), ln, font=body, fill=(0, 0, 0))
        for i, ln in enumerate(pub):
            d.text((cols[3] + 8, y + 7 + 30 * i), ln, font=body, fill=(0, 0, 0))
        if with_price and len(r) > 4 and r[4]:
            d.text((cols[4] + 8, y + 7), f"{r[4]:,}", font=body, fill=(0, 0, 0))
        y += rh
    if stationery:
        y += 36
        d.text((cols[0], y), "STATIONERY", font=bold, fill=(0, 0, 0))
        y += 36
        for s in stationery:
            d.text((cols[0] + 20, y), "- " + s, font=body, fill=(0, 0, 0))
            y += 32
    y += 40
    d.text((cols[0], y), "Note: All books are available at the school bookshop. Old editions will not be accepted.",
           font=font(SERIF, 21), fill=(40, 40, 40))
    d.text((W - 380, H - 120), "Signed: Principal", font=font(SERIF, 24), fill=(30, 30, 30))
    return page


def photograph(page: Image.Image, angle=-3.5, seed=1) -> Image.Image:
    rnd = random.Random(seed)
    W, H = 1500, 2000
    # wooden table
    bg = Image.new("RGB", (W, H), (120, 82, 52))
    d = ImageDraw.Draw(bg)
    for x in range(0, W, 3):
        shade = int(18 * math.sin(x / 37) + 10 * math.sin(x / 7.3) + rnd.randint(-6, 6))
        d.line([x, 0, x, H], fill=(120 + shade, 82 + shade // 2, 52 + shade // 3), width=3)
    p = page.resize((1180, int(1180 * page.height / page.width))).rotate(angle, expand=True, resample=Image.BICUBIC,
                                                                          fillcolor=(0, 0, 0))
    mask = Image.new("L", page.size, 255).resize((1180, int(1180 * page.height / page.width))).rotate(
        angle, expand=True, resample=Image.BICUBIC)
    shadow = Image.new("RGBA", p.size, (0, 0, 0, 0))
    shadow.putalpha(mask.point(lambda v: int(v * 0.45)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    ox, oy = (W - p.width) // 2, (H - p.height) // 2
    bg.paste(shadow, (ox + 22, oy + 26), shadow)
    bg.paste(p, (ox, oy), mask)
    # uneven light (phone held at an angle, window on the left)
    light = Image.new("L", (W, H))
    ld = ImageDraw.Draw(light)
    for x in range(W):
        ld.line([x, 0, x, H], fill=int(255 - 70 * (x / W) ** 1.6))
    bg = Image.composite(bg, Image.new("RGB", (W, H), (0, 0, 0)), light)
    # slight perspective: top narrower than bottom
    coeffs = _perspective([(0, 0), (W, 0), (W, H), (0, H)], [(-40, 0), (W + 30, 10), (W, H), (0, H)])
    bg = bg.transform((W, H), Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    bg = bg.filter(ImageFilter.GaussianBlur(0.8))
    noise = Image.effect_noise((W, H), 14).convert("RGB")
    bg = Image.blend(bg, noise, 0.05)
    return bg


def _perspective(src, dst):
    import numpy as np
    m = []
    for (x, y), (u, v) in zip(dst, src):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    a = np.array(m, dtype=float)
    b = np.array([c for p in src for c in p], dtype=float)
    return np.linalg.solve(a, b).tolist()


# ---------------------------------------------------------------------------
# 2. Handwritten SS1 list on ruled paper
# ---------------------------------------------------------------------------
def handwritten() -> Image.Image:
    rnd = random.Random(7)
    W, H = 1240, 1754
    page = Image.new("RGB", (W, H), (250, 249, 240))
    d = ImageDraw.Draw(page)
    for y in range(160, H - 40, 52):
        d.line([0, y, W, y], fill=(170, 200, 230), width=2)
    d.line([130, 0, 130, H], fill=(230, 140, 140), width=2)
    ink = (28, 52, 150)
    big, f = font(HAND, 46), font(HAND, 34)
    d.text((150, 60), "Kemi - SS1 books (Science class) 2027/28", font=big, fill=ink)
    y = 260
    lines = [f"{s}: {t} - {a} ({p})" for s, t, a, p in SS1]
    lines += ["", "Also buy: 2 big notes (80 leaves) each subject, lab coat,", "scientific calculator (Casio fx-991)"]
    for ln in lines:
        for part in wrap(d, ln, f, W - 190) if ln else [""]:
            jitter = rnd.randint(-3, 3)
            d.text((150 + rnd.randint(0, 6), y - 40 + jitter), part, font=f, fill=ink)
            y += 52
    d.text((W - 520, y + 30), "Oakridge Model College", font=f, fill=ink)
    return photograph(page, angle=2.0, seed=3)


# ---------------------------------------------------------------------------
# 3. Scanned Primary 4 list: grey, slightly skewed, image-only PDF
# ---------------------------------------------------------------------------
def scanned() -> Image.Image:
    page = printed_page("PRIMARY FOUR (BASIC 4)", P4, ["Crayons (1 pack)", "Drawing book (1)"])
    page = page.rotate(0.8, expand=False, fillcolor=(255, 255, 255), resample=Image.BICUBIC).convert("L")
    page = page.point(lambda v: 30 + int(v * 0.86))
    noise = Image.effect_noise(page.size, 20)
    page = Image.blend(page, noise, 0.06).filter(ImageFilter.GaussianBlur(0.6))
    return page.resize((992, 1403))


def expected():
    def items(rows, cls, priced):
        out = []
        for r in rows:
            out.append({"subject": r[0], "title": r[1], "authors": r[2], "publisher": r[3], "class_text": cls,
                        **({"price_ngn": r[4]} if priced and len(r) > 4 else {})})
        return out
    return {
        "01_photo_printed_jss1.jpg": {"school": "Oakridge Model College, Akure", "session": SESSION,
                                      "should_skip": JSS1_STATIONERY, "items": items(JSS1, "JSS 1", True)},
        "02_handwritten_ss1.jpg": {"session": "2027/28",
                                   "should_skip": ["notes", "lab coat", "scientific calculator"],
                                   "items": items(SS1, "SS 1", False)},
        "03_scanned_primary4.pdf": {"school": "Oakridge Model College, Akure", "session": SESSION,
                                    "should_skip": ["Crayons", "Drawing book"], "items": items(P4, "Primary 4", True)},
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    photograph(printed_page("JSS ONE (JS1)", JSS1, JSS1_STATIONERY)).save(OUT / "01_photo_printed_jss1.jpg", quality=78)
    handwritten().save(OUT / "02_handwritten_ss1.jpg", quality=78)
    scanned().save(OUT / "03_scanned_primary4.pdf", "PDF", resolution=120)
    (OUT / "expected.json").write_text(json.dumps(expected(), indent=2, ensure_ascii=False))
    for p in sorted(OUT.iterdir()):
        print(f"{p.name:32s} {p.stat().st_size / 1024:7.0f} KB")


if __name__ == "__main__":
    main()
