"""Check that PassItOn's AI works with your keys, and which models it will use.

  python scripts/check_ai.py

It reads .env, lists the Gemini models your key can call, tries a short answer and a structured answer on the
models PassItOn will use (in order), and checks Groq. Nothing is saved.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))

from pydantic import BaseModel  # noqa: E402

from app.config import settings  # noqa: E402
from app.services import gemini  # noqa: E402

OK, BAD = "OK ", "FAIL"


class Tiny(BaseModel):
    title: str
    price_ngn: int | None = None


def main() -> None:
    print(f"GEMINI_API_KEY: {'set (' + settings.gemini_api_key[:6] + '…)' if settings.gemini_api_key else 'NOT SET'}")
    print(f"GROQ_API_KEY:   {'set' if settings.groq_api_key else 'not set'}")
    print(f"Configured:     {settings.gemini_model}  then  {', '.join(settings.gemini_backup_models) or '-'}")
    if settings.gemini_api_key:
        avail = gemini.available_models()
        if avail:
            flash = [m for m in avail if "flash" in m]
            print(f"\nYour key can use {len(avail)} Gemini text models. Flash ones: {', '.join(flash[:12])}")
            missing = [m for m in [settings.gemini_model, *settings.gemini_backup_models]
                       if m and m not in avail and not m.endswith("-latest")]
            if missing:
                print(f"Not available to your key (skipped): {', '.join(missing)}")
        else:
            print("\nCouldn't list models: the key may be wrong, or there's no internet.")
        chain = gemini.gemini_models()
        print(f"PassItOn will try, in order: {' -> '.join(chain)}\n")
        from google.genai import types
        for m in chain:
            t = time.time()
            try:
                r = gemini._client(20).models.generate_content(model=m, contents="Reply with the word: ready")
                print(f"  {OK} {m:38s} text in {time.time() - t:.1f}s: {(r.text or '').strip()[:30]}")
            except Exception as exc:
                print(f"  {BAD} {m:38s} {str(exc)[:110]}")
                continue
            try:
                r = gemini._client(30).models.generate_content(
                    model=m, contents="A book list line: 'New Concept Mathematics 1 - N4,500'. Extract it.",
                    config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=Tiny))
                print(f"  {OK} {m:38s} structured: {r.parsed}")
            except Exception as exc:
                print(f"  {BAD} {m:38s} structured output: {str(exc)[:100]}")
    if settings.groq_api_key:
        import httpx
        r = httpx.get(f"{gemini.GROQ_URL}/models", headers={"Authorization": f"Bearer {settings.groq_api_key}"}, timeout=15)
        if r.status_code == 200:
            ids = [m["id"] for m in r.json().get("data", [])]
            print(f"\n  {OK} Groq key works. {settings.groq_model}: {'available' if settings.groq_model in ids else 'NOT available'}; "
                  f"{settings.groq_vision_model}: {'available' if settings.groq_vision_model in ids else 'NOT available'}")
        else:
            print(f"\n  {BAD} Groq answered {r.status_code}: the key is wrong or expired (make a new one at console.groq.com).")
    print("\nIf every model fails with 'not found', make a new key at https://aistudio.google.com/apikey and restart the API.")


if __name__ == "__main__":
    main()
