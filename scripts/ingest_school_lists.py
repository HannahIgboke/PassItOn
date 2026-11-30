"""Parse every school list in data/raw/school_lists/ into data/processed/school_lists.json.

Uses the same reader as the app (Gemini when GEMINI_API_KEY is set, rule-based otherwise).
Results are cached per file in data/processed/parsed/, so re-runs only parse new files.

Run:  python scripts/ingest_school_lists.py            (then POST /api/admin/reload or restart the API)
      python scripts/ingest_school_lists.py --refresh  (re-parse everything)
"""
from __future__ import annotations

import csv
import json
import sys
import time

from _common import PROCESSED, RAW

from app.services.extract import guess_mime  # noqa: E402
from app.services.parser import parse_upload  # noqa: E402

SRC = RAW / "school_lists"
CACHE = PROCESSED / "parsed"
CACHE.mkdir(parents=True, exist_ok=True)


def main(refresh: bool = False) -> None:
    manifest = SRC / "manifest.csv"
    if not manifest.exists():
        sys.exit("No manifest yet. Run scripts/download_lists.py first (it also registers manual downloads).")
    with manifest.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    lists, flat = [], []
    for r in rows:
        f = SRC / r["file"]
        if not f.exists():
            print("missing", f.name)
            continue
        cache = CACHE / (f.name + ".json")
        if cache.exists() and not refresh:
            parsed = json.loads(cache.read_text(encoding="utf-8"))
        else:
            t0 = time.time()
            try:
                p = parse_upload(f.read_bytes(), guess_mime(f.name, None))
            except Exception as exc:
                print("FAILED", f.name, "->", exc)
                continue
            parsed = p.model_dump()
            cache.write_text(json.dumps(parsed, indent=2), encoding="utf-8")
            print(f"parsed {f.name}: {len(p.items)} books via {p.method} in {time.time() - t0:.1f}s")

        if r.get("default_class"):
            for it in parsed["items"]:
                it["class_text"] = it.get("class_text") or r["default_class"]
        school = r["school"] or parsed.get("school") or f.stem
        session = r["session"] or parsed.get("session") or "unknown"
        # A school publishes junior and senior lists separately: merge them into one list per school+session.
        existing = next((x for x in lists if x["school"] == school and x["session"] == session), None)
        if existing:
            existing["items"] += parsed["items"]
            existing["source_url"] = " ; ".join(u for u in [existing["source_url"], r["source_url"]] if u)
            for it in parsed["items"]:
                flat.append({"school": school, "state": r["state"], "session": session, **it})
            continue
        lists.append({"school": school, "state": r["state"], "school_type": r["school_type"], "session": session,
                      "source_url": r["source_url"], "items": parsed["items"]})
        for it in parsed["items"]:
            flat.append({"school": school, "state": r["state"], "session": session, **it})

    (PROCESSED / "school_lists.json").write_text(json.dumps(lists, indent=2), encoding="utf-8")
    if flat:
        with (PROCESSED / "school_lists_flat.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(flat[0].keys()))
            w.writeheader()
            w.writerows(flat)
    print(f"\nWrote {len(lists)} lists / {len(flat)} book lines to {PROCESSED}")


if __name__ == "__main__":
    main(refresh="--refresh" in sys.argv)
