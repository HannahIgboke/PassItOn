"""Parse the official FME 'List of Ranked and Approved Textbooks (2026-2028)' PDF into the catalogue CSV.

The PDF is a Word export: one subject per page, heading like 'Junior Secondary School 1 Mathematics',
then a table: S/N | Book Title | Class Level | Author(s) | Publisher | Year of Publication | Status | Ranking Code.
Merged cells make pdfplumber return 8, 10, 12, 15 or 24 columns; we compact empty cells and read the fields in order.

Run:  python scripts/parse_fme_list.py data/raw/official/fme_ranked_approved_2026_2028.pdf
Out:  data/processed/approved_catalogue.csv  (+ a QA report printed to the console)
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "approved_catalogue.csv"
CODE = re.compile(r"^[0-9A-F]{10}$")
HEADING = re.compile(r"^(Primary [1-6]|Junior Secondary(?: School)? [1-3]|Senior Secondary(?: School)? [1-3])\s+(.+)$")
CLASS_MAP = {"primary": "P", "junior": "JSS", "senior": "SS"}


def clean(s: str | None) -> str:
    s = (s or "").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s.rstrip(".").strip()


def class_code(text: str) -> str:
    m = re.search(r"(primary|junior|senior)\D*([1-6])", text, re.I)
    if not m:
        m2 = re.search(r"\b(JSS?|SSS?)\s*([1-3])", text, re.I)
        if m2:
            return ("JSS" if m2.group(1).upper().startswith("J") else "SS") + m2.group(2)
        return ""
    return CLASS_MAP[m.group(1).lower()] + m.group(2)


def year_of(text: str) -> str:
    years = re.findall(r"20\d\d|19\d\d", text.replace(" ", ""))
    return max(years) if years else ""


def main(path: str) -> None:
    rows, subject, cls_heading = [], "", ""
    with pdfplumber.open(path) as pdf:
        for pno, page in enumerate(pdf.pages, 1):
            for line in (page.extract_text() or "").splitlines()[:6]:
                m = HEADING.match(line.strip())
                if m:
                    cls_heading, subject = class_code(m.group(1)), clean(m.group(2))
                    break
            for table in page.extract_tables():
                for raw in table:
                    cells = [clean(c) for c in raw if clean(c)]
                    if not cells or cells[0].upper().startswith("S/N") or "Tittle" in " ".join(cells):
                        continue
                    code = next((c for c in reversed(cells) if CODE.match(c.replace(" ", ""))), "")
                    if not code:
                        continue
                    body = cells[: cells.index(code)]
                    if body and body[0].isdigit():
                        rank, body = int(body[0]), body[1:]
                    else:
                        rank = None
                    status = ""
                    if body and body[-1].lower() in {"approved", "not approved"}:
                        status, body = body[-1], body[:-1]
                    # expected now: title, class, authors, publisher, year
                    title = body[0] if body else ""
                    cls_cell = next((b for b in body[1:3] if class_code(b)), "")
                    rest = [b for b in body[1:] if b != cls_cell]
                    year = year_of(rest[-1]) if rest and re.search(r"(19|20)\d\d", rest[-1]) else ""
                    if year:
                        rest = rest[:-1]
                    authors = rest[0] if rest else ""
                    publisher = " ".join(rest[1:]) if len(rest) > 1 else ""
                    rows.append({
                        "code": code.replace(" ", ""), "title": title, "authors": authors, "publisher": publisher,
                        "year": year, "subject": subject, "class_level": class_code(cls_cell) or cls_heading,
                        "rank": rank or "", "source": f"FME Ranked & Approved Textbooks 2026-2028, p.{pno}",
                        "status": status,
                    })
    seen, unique = set(), []
    for r in rows:
        if r["code"] not in seen:
            seen.add(r["code"])
            unique.append(r)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fields = ["code", "title", "authors", "publisher", "year", "subject", "class_level", "rank", "source"]
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows({k: r[k] for k in fields} for r in unique)

    # QA
    from collections import Counter
    print(f"{len(unique)} titles -> {OUT}")
    print("by class:", dict(Counter(r["class_level"] for r in unique)))
    print("missing:", {f: sum(not r[f] for r in unique) for f in ["title", "authors", "publisher", "year", "class_level"]})
    print("status:", dict(Counter(r["status"] for r in unique)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data/raw/official/fme_ranked_approved_2026_2028.pdf"))
