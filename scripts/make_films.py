"""Make the narrated explainer films (home page + one per user group) with captions.

Each film is a sequence of scenes: a photo with a slow pan, or a phone screen from the app, with a short on-screen
line and a spoken narration. Voice: Piper (offline text-to-speech). Output: web/public/videos/<name>.mp4 and .vtt.

Needs: ffmpeg, `pip install piper-tts pillow`, a Piper voice (.onnx + .onnx.json; set PIPER_VOICE), the photos in
web/public/photos and the app screens from scripts/capture_app_screens.py.

  PIPER_VOICE=/path/en-gb-southern_english_female-low.onnx python scripts/make_films.py [overview parents ...]

Natural voices and other languages: run scripts/narrate_films.py first. It writes Gemini voice files to
scripts/film/voice/<lang>/<film>_<scene>.wav (and translations to scripts/film/narration/<lang>.json); this script
uses them instead of Piper:  python scripts/make_films.py --lang all
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PHOTOS = ROOT / "web" / "public" / "photos"
SCREENS = ROOT / "scripts" / "film" / "screens"
WALK = ROOT / "scripts" / "film" / "walk"
NARRATION = ROOT / "scripts" / "film" / "narration"      # <lang>.json: translated captions and narration
LANG_NAMES = {"en": "English", "ha": "Hausa", "yo": "Yoruba", "ig": "Igbo"}
VOICE_DIR = ROOT / "scripts" / "film" / "voice"
WORK = ROOT / "scripts" / "film" / "build"
OUT = ROOT / "web" / "public" / "videos"
FONT = ROOT / "web" / "node_modules" / "@fontsource-variable" / "archivo" / "files" / "archivo-latin-wght-normal.woff2"
FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H, FPS = 1280, 720, 30
GREEN, SAND, INK, OCHRE = (30, 77, 58), (246, 241, 232), (22, 36, 29), (181, 118, 26)

# (kind, source, on-screen line, narration)
FILMS: dict[str, list[tuple[str, str, str, str]]] = {
    "overview": [
        ("title", "", "PassItOn", "PassItOn."),
        ("photo", "hero-family.jpg", "Every September, families buy everything new",
         "Every September, Nigerian families spend tens of thousands of naira on new school books and uniforms. "
         "Last year's are still good, but they end up in a cupboard."),
        ("photo", "books-desk.jpg", "6 in 10 books are still on next year's list",
         "Yet most of those books are still on next year's list. At one school we studied, six in ten stayed the same."),
        ("screen", "home.jpg", "Families at the same school pass them down",
         "PassItOn connects families at the same school. What your child finished goes to the class below, "
         "at about half the price."),
        ("photo", "parents-chat.jpg", "AI reads the school's list from a photo",
         "The school's book list is read by AI from a simple photo, and a model trained on real lists tells parents "
         "which books will still be needed next year."),
        ("photo", "swap-day-hall.jpg", "Swap Day: collect at school, get paid on the spot",
         "On Swap Day, families meet at school. Show your code, collect your books, and the seller is paid on the spot."),
        ("photo", "public-school.jpg", "Leftovers go to public schools",
         "Books nobody buys go to public schools that asked for them, by class and subject."),
        ("end", "sdg-hands.jpg", "One child's finished books are another child's first day.",
         "Less waste, lower costs, and more children with books. One child's finished books are another child's "
         "first day. This is PassItOn."),
    ],
    "parents": [
        ("title", "", "PassItOn for parents: step by step", "PassItOn for parents. Here is how to use it, step by step."),
        ("walk", "parents/01.jpg", "Sign in with your phone number",
         "Open PassItOn and choose Parent. Type your phone number and tap Send my code. There is no password to remember."),
        ("walk", "parents/02.jpg", "Type the 6-digit code",
         "Type the six-digit code we send you. If you are new, add your name. Then tap Sign in."),
        ("walk", "parents/03.jpg", "Add your child",
         "Add your child: their name, their school, the class they are going into, and their uniform size. Then tap Save child."),
        ("walk", "parents/04.jpg", "See what you can save",
         "Your home page shows how much you can save on your child's new list, and what you can earn from last year's books. "
         "Tap See list."),
        ("walk", "parents/05.jpg", "Copies from families at your school",
         "This is your child's book list, with copies offered by families at the same school, at about half the price. "
         "Everything available is already ticked. Tap Reserve."),
        ("walk", "parents/06.jpg", "Pay. Your money is held until you collect.",
         "Check the total and tap Pay. Your money is held safely until you collect the books on Swap Day."),
        ("walk", "parents/07.jpg", "Keep your ticket for Swap Day",
         "You get a ticket with a pickup code. Show it at the school hall on Swap Day."),
        ("walk", "parents/08.jpg", "Now pass on last year's things",
         "Next, earn back on last year's books. On your home page, tap Tick what you have."),
        ("walk", "parents/09.jpg", "AI shows which books will still be needed",
         "Tick each book and uniform your child finished. PassItOn's AI tells you how likely each book is to stay on next "
         "year's list, and why. Tap Why to see the reasons."),
        ("walk", "parents/10.jpg", "Tap Pass them on",
         "Choose the condition, or donate a book to a public school. Then tap Pass them on."),
        ("walk", "parents/11.jpg", "Bring them on Swap Day and get paid",
         "That's it. Families in the class below can now reserve your items. Bring them on Swap Day, and you are paid "
         "when they are collected."),
        ("end", "swap-day-hall.jpg", "Questions? Tap Ask PassItOn, and speak or type.",
         "If you have a question, tap Ask PassItOn at the bottom of any page, and speak or type."),
    ],
    "schools": [
        ("title", "", "PassItOn for schools and PTAs: step by step", "PassItOn for schools and P T As. Here is how to run it, step by step."),
        ("walk", "schools/01.jpg", "Sign in as your school",
         "Choose School or P T A, type your phone number, and tap Send my code."),
        ("walk", "schools/02.jpg", "Type the code and sign in", "Type the six-digit code, and tap Sign in."),
        ("walk", "schools/03.jpg", "Your office: PTA fund and Swap Day forecast",
         "Your office shows your P T A fund, and an AI forecast of how much of each class's list families will supply, "
         "and what your bookshop should stock new."),
        ("walk", "schools/04.jpg", "Upload next session's list",
         "When the new book list is ready, open Lists and tap Upload new list. A photo, a PDF or a Word file is fine."),
        ("walk", "schools/05.jpg", "AI reads it and checks it",
         "AI reads every book on the list. Before anything goes live, the list check shows which books are on the approved "
         "list, what changed, and what it will cost each family."),
        ("walk", "schools/06.jpg", "Check, then publish",
         "Remove anything the AI got wrong, type the session, and tap Publish. Parents see the new list straight away."),
        ("walk", "schools/07.jpg", "Set Swap Day",
         "On the Swap Day page, set the date and the place, and tap Save Swap Day. Every family sees it."),
        ("walk", "schools/08.jpg", "On Swap Day, type each ticket code",
         "On Swap Day, type the code on each parent's ticket, and tap Find."),
        ("walk", "schools/09.jpg", "Hand over, and pay sellers in one tap",
         "Hand over the items listed, then tap Items handed over. The sellers are paid at that moment. No cash, and no "
         "spreadsheets."),
        ("walk", "schools/10.jpg", "₦50 from every item goes to your PTA",
         "That family is done. Fifty naira from every item goes to your P T A fund."),
        ("walk", "schools/11.jpg", "Send leftovers to public schools",
         "After Swap Day, open Donations and tap Match to schools. Books nobody bought go to public schools that asked for them."),
        ("walk", "schools/12.jpg", "Matched by class and subject",
         "PassItOn matches them by class and subject, and the delivery is paid from the delivery fund."),
        ("end", "pta-office.jpg", "Questions? Tap Ask PassItOn, and speak or type.",
         "If you have a question, tap Ask PassItOn at the bottom of any page, and speak or type."),
    ],
    "public-schools": [
        ("title", "", "PassItOn for public schools: step by step", "PassItOn for public schools. Here is how to ask for books."),
        ("walk", "public-schools/01.jpg", "Sign in as a public school",
         "Choose Public school head, type your phone number, and tap Send my code."),
        ("walk", "public-schools/02.jpg", "Type the code and sign in", "Type the six-digit code, and tap Sign in."),
        ("walk", "public-schools/03.jpg", "Ask for books", "On your Requests page, tap Request books."),
        ("walk", "public-schools/04.jpg", "Say what your pupils need",
         "Give your school's name, the class and the subject, how many books you need, and how many pupils are in the "
         "class. Then tap Send request."),
        ("walk", "public-schools/05.jpg", "Follow your request",
         "Follow each request: requested, books found, then delivered. Families' unsold books are matched to you, and "
         "delivery is paid from the PassItOn delivery fund."),
        ("walk", "public-schools/06.jpg", "Confirm when books arrive",
         "When books arrive, type how many, and tap Confirm delivery."),
        ("end", "public-school.jpg", "Every book reused is one more child learning.",
         "Every book reused is one less printed, and one more child learning."),
    ],
}


FONT_EXT = FONT.with_name("archivo-latin-ext-wght-normal.woff2")


@lru_cache(maxsize=None)
def _has(path: str, ch: str) -> bool:
    """True if the font file has a real glyph for ch (not the empty/notdef box). PIL only, no extra packages."""
    f = ImageFont.truetype(path, 40)
    def mask(c):
        m = f.getmask(c)
        return (m.size, bytes(m))
    return mask(ch) != mask("\uffff") and mask(ch) != mask("\U0010fffd")


@lru_cache(maxsize=None)
def font(size: int, weight: int = 800, path: str = str(FONT)):
    f = ImageFont.truetype(path, size)
    if path != FALLBACK:
        f.set_variation_by_axes([weight])
    return f


def _font_for(ch: str, f) -> ImageFont.FreeTypeFont:
    """Archivo's Latin file, then its Latin Extended file (Hausa ɗ ƙ ɓ, Yoruba ẹ ọ ṣ, Igbo ị ọ ụ), then DejaVu."""
    if ch in " \n" or _has(str(FONT), ch):
        return f
    weight = 800
    if FONT_EXT.exists() and _has(str(FONT_EXT), ch):
        return font(f.size, weight, str(FONT_EXT))
    return font(int(f.size * 0.92), weight, FALLBACK)


def text(draw, xy, s, f, fill, fallback_size=None):
    """Draw text, switching font per character when Archivo's Latin subset lacks a glyph (₦, Hausa, Yoruba, Igbo)."""
    import unicodedata
    s = unicodedata.normalize("NFC", s)
    x, y = xy
    run, run_font = "", None
    for ch in s + "\0":
        cf = _font_for(ch, f) if ch != "\0" else None
        if cf is not run_font and run:
            dy = f.size * 0.06 if run_font is not f else 0
            draw.text((x, y + dy), run, font=run_font, fill=fill)
            x += draw.textlength(run, font=run_font)
            run = ""
        run_font = cf
        run += ch if ch != "\0" else ""


def wrap(draw, s, f, width):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def cover(img: Image.Image, w: int, h: int) -> Image.Image:
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def logo(draw, x, y, size=34, colour=(255, 255, 255), on_dark=True):
    box, mark = ((255, 255, 255), GREEN) if on_dark else (GREEN, (255, 255, 255))
    draw.rounded_rectangle([x, y, x + size, y + size], radius=size * 0.28, fill=box)
    s = size / 32
    draw.line([(x + 9 * s, y + 21 * s), (x + 15 * s, y + 21 * s), (x + 15 * s, y + 16 * s), (x + 21 * s, y + 16 * s),
               (x + 21 * s, y + 11 * s), (x + 25 * s, y + 11 * s)], fill=mark, width=max(2, int(2.6 * s)), joint="curve")
    draw.ellipse([x + 6.6 * s, y + 18.6 * s, x + 11.4 * s, y + 23.4 * s], fill=(226, 161, 59))
    draw.text((x + size + 10, y + size * 0.02), "PassItOn", font=font(int(size * 0.85)), fill=colour)


# ---------------------------------------------------------------------------
# Scene pictures
# ---------------------------------------------------------------------------
def caption_overlay(line: str) -> Image.Image:
    """Transparent 1280x720 layer: bottom shade + the on-screen line + logo."""
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shade = Image.new("L", (1, H))
    for yy in range(H):
        shade.putpixel((0, yy), int(min(1, max(0, (yy - H * 0.38) / (H * 0.5))) ** 1.2 * 225))
    o = Image.new("RGB", (W, H), (0, 0, 0))
    o.putalpha(shade.resize((W, H)))
    d = ImageDraw.Draw(o)
    f = font(50)
    lines = wrap(d, line, f, W - 160)
    y = H - 70 - len(lines) * 60
    for ln in lines:
        text(d, (74, y + 2), ln, f, (0, 0, 0, 140))
        text(d, (72, y), ln, f, (255, 255, 255))
        y += 60
    d.rounded_rectangle([W - 226, 26, W - 40, 76], radius=25, fill=(0, 0, 0, 120))
    logo(d, W - 212, 36, 30)
    return o


def screen_scene(shot: str, line: str) -> Image.Image:
    img = Image.new("RGB", (W, H), SAND)
    d = ImageDraw.Draw(img)
    phone_h = 640
    sc = Image.open((WALK / shot) if (WALK / shot).exists() else (SCREENS / shot)).convert("RGB")
    sc = sc.resize((round(sc.width * phone_h / sc.height), phone_h), Image.LANCZOS)
    pw, ph = sc.width + 24, phone_h + 24
    px, py = W - pw - 110, (H - ph) // 2
    shadow = Image.new("RGBA", (pw + 80, ph + 80), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([40, 50, pw + 40, ph + 40], radius=44, fill=(22, 36, 29, 90))
    img.paste(shadow.filter(ImageFilter.GaussianBlur(22)), (px - 40, py - 40), shadow.filter(ImageFilter.GaussianBlur(22)))
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=40, fill=INK)
    mask = Image.new("L", sc.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sc.width, sc.height], radius=30, fill=255)
    img.paste(sc, (px + 12, py + 12), mask)
    logo(d, 72, 56, 32, INK, on_dark=False)
    f = font(54)
    lines = wrap(d, line, f, px - 72 - 60)
    y = (H - len(lines) * 64) // 2
    for ln in lines:
        text(d, (72, y), ln, f, INK)
        y += 64
    return img


def title_card(line: str, tagline: bool = True) -> Image.Image:
    img = Image.new("RGB", (W, H), GREEN)
    d = ImageDraw.Draw(img)
    logo(d, 72, 64, 36)
    f = font(76)
    lines = wrap(d, line, f, W - 200)
    y = H // 2 - len(lines) * 44
    for ln in lines:
        text(d, (72, y), ln, f, (255, 255, 255))
        y += 88
    if tagline:
        d.text((72, y + 20), "Books and uniforms, passed down the class ladder", font=font(30, 500), fill=(214, 228, 220))
    return img


# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------
def voice(film: str, i: int, line: str, out: Path, lang: str = "en") -> float:
    custom = VOICE_DIR / lang / f"{film}_{i}.wav"
    if lang != "en" and not custom.exists():
        raise FileNotFoundError(f"No {LANG_NAMES[lang]} voice for {film} scene {i}. Run scripts/narrate_films.py --lang {lang} first.")
    if custom.exists():
        shutil.copy(custom, out)
    else:
        model = os.environ.get("PIPER_VOICE")
        if not model:
            sys.exit("Set PIPER_VOICE to a Piper .onnx voice, or add WAVs to scripts/film/voice/.")
        subprocess.run([sys.executable, "-m", "piper", "-m", model, "-f", str(out), "--sentence-silence", "0.25"],
                       input=line.encode(), check=True, capture_output=True)
    with wave.open(str(out)) as w:
        return w.getnframes() / w.getframerate()


def run(cmd: list[str]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])


def vtt_time(t: float) -> str:
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


def scenes_for(film: str, lang: str):
    """The film's scenes, with captions and narration in `lang` if a translation exists."""
    scenes = FILMS[film]
    if lang == "en":
        return scenes
    data = json.loads((NARRATION / f"{lang}.json").read_text(encoding="utf-8"))[film]
    return [(k, src, d["caption"], d["narration"]) for (k, src, _, _), d in zip(scenes, data)]


def make(film: str, lang: str = "en"):
    scenes = scenes_for(film, lang)
    work = WORK / f"{film}.{lang}"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    parts, audio_parts, cues, t = [], [], [], 0.0
    for i, (kind, src, line, said) in enumerate(scenes):
        wav = work / f"v{i}.wav"
        speech = voice(film, i, said, wav, lang)
        dur = round(speech + (1.0 if kind in ("title", "end") else 0.7), 2)
        lead = 0.35
        # pad audio: short lead-in, then speech, then silence to the end of the scene
        padded = work / f"a{i}.wav"
        run(["ffmpeg", "-y", "-i", str(wav), "-af", f"adelay={int(lead * 1000)}|{int(lead * 1000)},apad",
             "-t", f"{dur + lead}", "-ar", "24000", "-ac", "1", str(padded)])
        audio_parts.append(padded)
        total = dur + lead
        cues.append((t + lead, t + lead + speech, said))
        tmp, final = work / f"s{i}.tmp.mp4", work / f"s{i}.mp4"
        fade = f"fade=t=in:st=0:d=0.35,fade=t=out:st={total - 0.35:.2f}:d=0.35"
        enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-r", str(FPS)]
        if kind == "photo" or kind == "end":
            base = cover(Image.open(PHOTOS / src).convert("RGB"), int(W * 1.12), int(H * 1.12))
            bp = work / f"p{i}.jpg"
            base.save(bp, quality=92)
            ov = work / f"o{i}.png"
            if kind == "end":
                o = caption_overlay("")
                d = ImageDraw.Draw(o)
                f = font(58)
                lines = wrap(d, line, f, W - 180)
                y = H - 90 - len(lines) * 70
                for ln in lines:
                    text(d, (72, y), ln, f, (255, 255, 255))
                    y += 70
                o.save(ov)
            else:
                caption_overlay(line).save(ov)
            dx = int(W * 0.12)
            pan = f"crop={W}:{H}:x='{dx}*t/{total:.2f}':y={int(H * 0.06)}"
            run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-t", f"{total:.2f}", "-i", str(bp), "-i", str(ov),
                 "-filter_complex", f"[0]{pan},format=rgba[b];[b][1]overlay=0:0,format=yuv420p,{fade}",
                 "-t", f"{total:.2f}", *enc, str(tmp)])
        else:
            pic = screen_scene(src, line) if kind in ("screen", "walk") else title_card(line, tagline=lang == "en")
            pp = work / f"p{i}.jpg"
            pic.save(pp, quality=94)
            run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(pp), "-vf",
                 f"format=yuv420p,loop=-1:1,trim=duration={total:.2f},{fade}", *enc, str(tmp)])
        tmp.rename(final)
        parts.append(final)
        t += total
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    silent = work / "video.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)])
    alst = work / "alist.txt"
    alst.write_text("".join(f"file '{p.name}'\n" for p in audio_parts))
    voice_all = work / "voice.wav"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(alst), "-c", "copy", str(voice_all)])
    OUT.mkdir(parents=True, exist_ok=True)
    name = film if lang == "en" else f"{film}.{lang}"
    tmp_out = OUT / f"{name}.tmp.mp4"
    run(["ffmpeg", "-y", "-i", str(silent), "-i", str(voice_all), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "96k", "-af", "loudnorm=I=-16:TP=-1.5", "-shortest", "-movflags", "+faststart", str(tmp_out)])
    tmp_out.rename(OUT / f"{name}.mp4")
    (OUT / f"{name}.vtt").write_text("WEBVTT\n\n" + "\n".join(
        f"{vtt_time(a)} --> {vtt_time(b)}\n{s}\n" for a, b, s in cues))
    size = (OUT / f"{name}.mp4").stat().st_size / 1e6
    print(f"{name}: {t:.1f}s, {size:.1f} MB")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("films", nargs="*", default=list(FILMS))
    ap.add_argument("--lang", default="en", help="en, ha, yo, ig or all (translations come from narrate_films.py)")
    a = ap.parse_args()
    langs = [l for l in LANG_NAMES if l == "en" or (NARRATION / f"{l}.json").exists()] if a.lang == "all" else [a.lang]
    for lang in langs:
        for name in a.films:
            try:
                make(name, lang)
            except FileNotFoundError as exc:
                print(f"skipped {name} ({LANG_NAMES[lang]}): {exc}")
