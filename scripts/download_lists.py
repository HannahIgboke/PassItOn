"""Download school book lists from a list of URLs.

1. Put one URL per line in data/raw/urls.txt. Optionally add details after a '|':
       https://example.sch.ng/booklist-2026.pdf | Example School | Lagos | private | 2026/2027
2. Run:  python scripts/download_lists.py
Files land in data/raw/school_lists/ and a manifest (data/raw/school_lists/manifest.csv) records
school, state, type and session for each file. Fill any blanks in the manifest by hand.
"""
from __future__ import annotations

import csv
import re
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlparse

from _common import RAW

OUT = RAW / "school_lists"
OUT.mkdir(parents=True, exist_ok=True)
MANIFEST = OUT / "manifest.csv"
FIELDS = ["file", "school", "state", "school_type", "session", "source_url", "default_class"]


def safe_name(url: str) -> str:
    p = urlparse(url)
    base = unquote(Path(p.path).name) or "list"
    host = p.netloc.replace("www.", "").split(".")[0]
    return re.sub(r"[^A-Za-z0-9._-]+", "_", f"{host}__{base}")[:150]


def main() -> None:
    urls_file = RAW / "urls.txt"
    if not urls_file.exists():
        urls_file.write_text("# One URL per line. Optional: | school | state | private/public | session\n")
        print(f"Created {urls_file}. Add URLs to it and run again.")
        return

    existing = {}
    if MANIFEST.exists():
        with MANIFEST.open(newline="", encoding="utf-8") as fh:
            existing = {r["file"]: r for r in csv.DictReader(fh)}

    for line in urls_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [x.strip() for x in line.split("|")]
        url = parts[0]
        name = safe_name(url)
        dest = OUT / name
        if not dest.exists():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 BookRelay-research"})
                with urllib.request.urlopen(req, timeout=40) as r:
                    dest.write_bytes(r.read())
                print("downloaded", name)
            except Exception as exc:  # keep going; report at the end
                print("FAILED", url, "->", exc)
                continue
        session = parts[4] if len(parts) > 4 else ""
        if not session:
            m = re.search(r"(20\d\d)\D{0,3}(20\d\d)", url)
            session = f"{m.group(1)}/{m.group(2)}" if m else ""
        row = existing.get(name, {})
        existing[name] = {
            "file": name,
            "school": row.get("school") or (parts[1] if len(parts) > 1 else ""),
            "state": row.get("state") or (parts[2] if len(parts) > 2 else ""),
            "school_type": row.get("school_type") or (parts[3] if len(parts) > 3 else ""),
            "session": row.get("session") or session,
            "source_url": url,
            "default_class": row.get("default_class", ""),
        }

    # Also register files you downloaded manually into the folder.
    for f in OUT.iterdir():
        if f.suffix.lower() in {".pdf", ".docx", ".jpg", ".jpeg", ".png", ".webp"} and f.name not in existing:
            existing[f.name] = {"file": f.name, "school": "", "state": "", "school_type": "", "session": "", "source_url": "", "default_class": ""}

    with MANIFEST.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(sorted(existing.values(), key=lambda r: r["file"]))
    print(f"Manifest: {MANIFEST} ({len(existing)} files). Fill in blank school/state/session cells.")


if __name__ == "__main__":
    main()
