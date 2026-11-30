"""Make natural voice-overs for the PassItOn films with Gemini, in English, Hausa, Yoruba and Igbo.

Uses the GEMINI_API_KEY in your .env. Steps for each language:
  1. Translation (Hausa, Yoruba, Igbo): Gemini translates each scene's caption and narration for Nigerian parents and
     saves them to scripts/film/narration/<lang>.json. Open that file and correct anything before step 2 if you like;
     an existing file is reused, not translated again (use --retranslate to redo it).
  2. Voice: Gemini text-to-speech reads each line and saves scripts/film/voice/<lang>/<film>_<scene>.wav.
Then build the films:  python scripts/make_films.py --lang all

  python scripts/narrate_films.py                      # all films, all four languages
  python scripts/narrate_films.py --lang ha            # Hausa only
  python scripts/narrate_films.py --voice Kore --films parents
  python scripts/narrate_films.py --list-voices

Gemini's speech models may not speak every Nigerian language equally well: listen to each language before you
publish it. A language whose voice fails is skipped, and the player only offers languages whose film exists.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

from app.config import settings  # noqa: E402
from app.services import gemini  # noqa: E402
from make_films import FILMS, LANG_NAMES, NARRATION, VOICE_DIR  # noqa: E402

VOICES = ["Kore", "Aoede", "Leda", "Charon", "Puck", "Sulafat", "Achird", "Gacrux"]   # Gemini prebuilt voices
STYLE = {
    "en": "Read this warmly and clearly, like a friendly Nigerian teacher explaining an app to parents, at a calm pace:",
    "ha": "Karanta wannan cikin murya mai dadi da natsuwa, kamar malama tana bayani ga iyaye (in Hausa):",
    "yo": "Ka eyi pelu ohun to dun ati ifokanbale, bi oluko to n salaye fun awon obi (in Yoruba):",
    "ig": "Gụọ nke a nwayọọ na nke ọma, dị ka onye nkuzi na-akọwara ndị nne na nna (in Igbo):",
}


def tts_models() -> list[str]:
    from google.genai import types  # noqa: F401
    names = []
    for m in gemini._client(20).models.list():
        name = (m.name or "").removeprefix("models/")
        if "tts" in name:
            names.append(name)
    names.sort(key=lambda n: ("preview" in n, "pro" in n, n))
    return names


def translate(lang: str, films: list[str], redo: bool) -> dict:
    path = NARRATION / f"{lang}.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    todo = [f for f in films if redo or f not in data]
    if not todo:
        return data
    from pydantic import BaseModel

    class Line(BaseModel):
        caption: str
        narration: str

    class Lines(BaseModel):
        lines: list[Line]

    for film in todo:
        src = [{"caption": c, "narration": n} for _, _, c, n in FILMS[film]]
        prompt = (f"Translate these lines from an app explainer video into natural, simple {LANG_NAMES[lang]} as spoken "
                  "by Nigerian parents. Keep these names unchanged: PassItOn, Swap Day, PTA, JSS, SS, WhatsApp. Keep "
                  "button names in English in quotes the first time (e.g. tap 'Reserve'), because the app is in English. "
                  "Write amounts in words if natural (₦50 = 'naira hamsin' etc.). Keep the same number of lines, "
                  "in order. Captions must stay short (under 9 words).\n\n" + json.dumps(src, ensure_ascii=False))
        out = gemini.generate_structured(prompt, Lines, timeout_s=90)
        if len(out.lines) != len(src):
            sys.exit(f"Translation of {film} into {LANG_NAMES[lang]} returned {len(out.lines)} lines, expected {len(src)}.")
        data[film] = [l.model_dump() for l in out.lines]
        print(f"  translated {film} into {LANG_NAMES[lang]}")
    NARRATION.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def speak(model: str, voice: str, lang: str, text: str, out: Path) -> None:
    from google.genai import types
    resp = gemini._client(120).models.generate_content(
        model=model, contents=f"{STYLE[lang]}\n\n{text}",
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
    part = resp.candidates[0].content.parts[0]
    pcm = part.inline_data.data
    rate = int(re.search(r"rate=(\d+)", part.inline_data.mime_type or "").group(1)) if "rate=" in (part.inline_data.mime_type or "") else 24000
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="all", help="en, ha, yo, ig or all")
    ap.add_argument("--films", nargs="*", default=list(FILMS))
    ap.add_argument("--voice", default="Kore", help=f"Gemini voice, e.g. {', '.join(VOICES)}")
    ap.add_argument("--retranslate", action="store_true")
    ap.add_argument("--list-voices", action="store_true")
    a = ap.parse_args()
    if not settings.gemini_api_key:
        sys.exit("Add GEMINI_API_KEY to .env first.")
    models = tts_models()
    if a.list_voices:
        print("Speech models your key can use:", ", ".join(models) or "none")
        print("Voices to try:", ", ".join(VOICES))
        return
    if not models:
        sys.exit("Your key can't use any Gemini speech (TTS) model. Check https://aistudio.google.com.")
    print("Speech model:", models[0], " voice:", a.voice)
    langs = list(LANG_NAMES) if a.lang == "all" else [a.lang]
    for lang in langs:
        print(f"\n{LANG_NAMES[lang]}")
        lines = {f: [{"caption": c, "narration": n} for _, _, c, n in FILMS[f]] for f in a.films} if lang == "en" \
            else translate(lang, a.films, a.retranslate)
        failed = 0
        for film in a.films:
            for i, line in enumerate(lines[film]):
                out = VOICE_DIR / lang / f"{film}_{i}.wav"
                for attempt in range(3):
                    try:
                        speak(models[0] if attempt < 2 or len(models) == 1 else models[1], a.voice, lang, line["narration"], out)
                        break
                    except Exception as exc:
                        if attempt == 2:
                            print(f"  could not voice {film} scene {i}: {str(exc)[:120]}")
                            failed += 1
                        time.sleep(4 * (attempt + 1))      # free keys are rate-limited: wait and retry
            print(f"  voiced {film}")
        if failed:
            print(f"  {failed} lines failed in {LANG_NAMES[lang]}; that film will fall back or be skipped.")
    print("\nNow build the films:  python scripts/make_films.py --lang all")


if __name__ == "__main__":
    main()
