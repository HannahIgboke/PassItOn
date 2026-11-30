"""Draw the PassItOn app icons: a book passing down a class ladder, on uniform maroon."""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "web" / "public" / "icons"
OUT.mkdir(parents=True, exist_ok=True)
WINE, GOLD, WHITE, INK = (30, 77, 58), (181, 118, 26), (255, 255, 255), (22, 36, 29)


def draw(size: int, maskable: bool = False) -> Image.Image:
    s = size * 4
    img = Image.new("RGB", (s, s), WINE)
    d = ImageDraw.Draw(img)
    pad = s * (0.2 if maskable else 0.13)
    w = s - 2 * pad
    # three steps of the class ladder
    step_h = w * 0.16
    for i in range(3):
        x0 = pad + i * w / 3
        y0 = pad + w * 0.42 + i * step_h
        d.rectangle([x0, y0, x0 + w / 3, pad + w], fill=GOLD if i % 2 == 0 else (143, 92, 18))
    # a book on the top step, tilted as if moving down
    bx, by, bw, bh = pad + w * 0.06, pad + w * 0.06, w * 0.34, w * 0.4
    book = Image.new("RGBA", (int(bw), int(bh)), (0, 0, 0, 0))
    bd = ImageDraw.Draw(book)
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=s * 0.02, fill=WHITE)
    bd.rectangle([bw * 0.12, 0, bw * 0.2, bh], fill=(220, 220, 220))
    bd.rounded_rectangle([bw * 0.3, bh * 0.2, bw * 0.85, bh * 0.36], radius=s * 0.006, fill=WINE)
    book = book.rotate(-14, expand=True, resample=Image.BICUBIC)
    img.paste(book, (int(bx), int(by)), book)
    # motion arrow down the ladder
    d.line([(pad + w * 0.5, pad + w * 0.18), (pad + w * 0.82, pad + w * 0.3)], fill=WHITE, width=int(s * 0.028))
    d.polygon([(pad + w * 0.86, pad + w * 0.32), (pad + w * 0.76, pad + w * 0.34), (pad + w * 0.8, pad + w * 0.24)], fill=WHITE)
    return img.resize((size, size), Image.LANCZOS)


for name, size, mask in [("icon-192.png", 192, False), ("icon-512.png", 512, False),
                         ("icon-maskable-512.png", 512, True), ("apple-touch-icon.png", 180, True)]:
    draw(size, mask).save(OUT / name)
draw(64).save(OUT / "favicon-64.png")
print("icons written to", OUT)
