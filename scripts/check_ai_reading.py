"""Check the AI list reader on the sample lists (or your own files).

Needs GEMINI_API_KEY in the .env file at the project root.

  python scripts/check_ai_reading.py                     # the three samples in samples/ai-reading/
  python scripts/check_ai_reading.py path/to/list.jpg    # any photo, PDF or DOCX

For the samples it scores the reading against samples/ai-reading/expected.json:
  found     = books on the list the AI returned (title similarity >= 80)
  extra     = things it returned that are not books on the list (e.g. stationery it should skip)
  prices    = prices read correctly, where the list shows them
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))

from rapidfuzz import fuzz  # noqa: E402

from app.config import settings  # noqa: E402
from app.services import parser  # noqa: E402
from app.services.extract import guess_mime  # noqa: E402

SAMPLES = ROOT / "samples" / "ai-reading"


def read(path: Path):
    t = time.time()
    out = parser.parse_upload(path.read_bytes(), guess_mime(path.name, None))
    return out, time.time() - t


def show(path: Path, out, secs):
    print(f"\n=== {path.name}  ->  {out.method}, {len(out.items)} books, {secs:.1f}s")
    print(f"    school: {out.school or '-'}   session: {out.session or '-'}")
    for w in out.warnings:
        print(f"    ! {w}")
    for i in out.items:
        price = f"N{i.price_ngn:,}" if i.price_ngn else ""
        print(f"    [{i.class_text or '?':8s}] {i.subject[:22]:22s} | {i.title[:60]:60s} | {i.publisher[:16]:16s} {price}")


def score(name: str, out, exp: dict):
    want = exp["items"]
    got = list(out.items)
    found, prices_ok, prices_n = 0, 0, 0
    used = set()
    for w in want:
        best, bi = 0, None
        for j, g in enumerate(got):
            if j in used:
                continue
            s = fuzz.token_set_ratio(w["title"].lower(), g.title.lower())
            if s > best:
                best, bi = s, j
        if best >= 80:
            found += 1
            used.add(bi)
            if "price_ngn" in w:
                prices_n += 1
                prices_ok += int(got[bi].price_ngn == w["price_ngn"])
        else:
            print(f"    MISSED: {w['title']}")
    extra = [g.title for j, g in enumerate(got) if j not in used]
    for e in extra:
        print(f"    EXTRA:  {e}")
    line = f"    score: found {found}/{len(want)}, extra {len(extra)}"
    if prices_n:
        line += f", prices {prices_ok}/{prices_n}"
    print(line)
    return found, len(want), len(extra)


def main():
    if not settings.ai_enabled:
        print("GEMINI_API_KEY is not set. Add it to the .env file in the project root, then run this again.")
        sys.exit(1)
    from app.services.gemini import gemini_models
    print("Models, in order:", " -> ".join(gemini_models() + (["groq"] if settings.groq_api_key else [])))
    files = [Path(a) for a in sys.argv[1:]]
    expected = {}
    if not files:
        files = sorted(p for p in SAMPLES.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".pdf", ".docx"})
        expected = json.loads((SAMPLES / "expected.json").read_text())
    totals = [0, 0, 0]
    for f in files:
        try:
            out, secs = read(f)
        except Exception as exc:  # show the real reason, keep going
            print(f"\n=== {f.name}: FAILED  {type(exc).__name__}: {exc}")
            continue
        show(f, out, secs)
        if f.name in expected:
            r = score(f.name, out, expected[f.name])
            totals = [a + b for a, b in zip(totals, r)]
    if expected:
        print(f"\nOverall: found {totals[0]}/{totals[1]} books, {totals[2]} extra items")


if __name__ == "__main__":
    main()
