"""Build data/processed/approved_catalogue.csv from the official FME 2026-2028 Ranked & Approved list.

Usage:  python scripts/build_catalogue.py path/to/official_list.(pdf|xlsx|csv|docx)

Output columns: code,title,authors,publisher,year,subject,class_level,rank,source

How it reads the file
- CSV / XLSX: maps columns by header name (title, author, publisher, year, subject, class, code/QR, rank).
- PDF / DOCX: extracts tables; with GEMINI_API_KEY set, Gemini structures each page (most robust).
Always open the output CSV and spot-check it against the official document before using it.
"""
from __future__ import annotations

import csv
import io
import re
import sys
from pathlib import Path

from pydantic import BaseModel

from _common import PROCESSED

from app.config import settings  # noqa: E402
from app.normalize import parse_class_levels  # noqa: E402
from app.services import gemini  # noqa: E402
from app.services.extract import docx_to_text  # noqa: E402

OUT = PROCESSED / "approved_catalogue.csv"
FIELDS = ["code", "title", "authors", "publisher", "year", "subject", "class_level", "rank", "source"]
HEADER_MAP = {
    "code": r"(qr|code|ranking\s*code|tracking)",
    "title": r"(title|book)",
    "authors": r"(author)",
    "publisher": r"(publisher)",
    "year": r"(year|date)",
    "subject": r"(subject)",
    "class_level": r"(class|level|grade)",
    "rank": r"(rank|position|s/?n)",
}


class Row(BaseModel):
    code: str = ""
    title: str
    authors: str = ""
    publisher: str = ""
    year: int | None = None
    subject: str = ""
    class_level: str = ""
    rank: int | None = None


class Page(BaseModel):
    rows: list[Row]


PROMPT = """This is part of Nigeria's Federal Ministry of Education "2026-2028 Ranked and Approved Textbooks" list.
Return every textbook row. Keep the Ranking/QR tracking code exactly as printed. class_level must be the class the
book is approved for, e.g. "Primary 1", "Primary 4", "JSS 1", "SS 1" (copy it from the section heading if needed).
subject comes from the row or its section heading. rank is the book's rank number within its subject if shown.
Do not invent values; leave unknown fields empty.
"""


def map_headers(header: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for field, pat in HEADER_MAP.items():
        for i, h in enumerate(header):
            if i not in out.values() and re.search(pat, (h or "").lower()):
                out[field] = i
                break
    return out


def norm_class(text: str) -> str:
    levels = parse_class_levels(text)
    return levels[0] if levels else text.strip()


def from_table(rows: list[list[str]], source: str) -> list[dict]:
    header_idx = next((i for i, r in enumerate(rows) if sum(bool(re.search(r"title|author|publisher", (c or "").lower())) for c in r) >= 2), None)
    if header_idx is None:
        return []
    cols = map_headers(rows[header_idx])
    out, subject, cls = [], "", ""
    for r in rows[header_idx + 1:]:
        cells = [(c or "").strip() for c in r]
        filled = [c for c in cells if c]
        if len(filled) == 1:  # section heading such as "MATHEMATICS - JSS 1"
            cls = norm_class(filled[0]) if parse_class_levels(filled[0]) else cls
            subject = re.split(r"\s[-–]\s|\(|\bJSS?\b|\bSS\b|\bPRIMARY\b", filled[0], flags=re.I)[0].strip().title() or subject
            continue
        get = lambda k: cells[cols[k]] if k in cols and cols[k] < len(cells) else ""  # noqa: E731
        title = get("title")
        if not title:
            continue
        year = re.search(r"(19|20)\d\d", get("year"))
        rank = re.search(r"\d+", get("rank"))
        out.append({"code": get("code"), "title": title, "authors": get("authors"), "publisher": get("publisher"),
                    "year": year.group(0) if year else "", "subject": get("subject") or subject,
                    "class_level": norm_class(get("class_level") or cls), "rank": rank.group(0) if rank else "",
                    "source": source})
    return out


def read_rows(path: Path) -> list[dict]:
    src = f"FME 2026-2028 Ranked & Approved Textbooks ({path.name})"
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as fh:
            return from_table(list(csv.reader(fh)), src)
    if suffix in {".xlsx", ".xlsm"}:
        from openpyxl import load_workbook
        rows: list[dict] = []
        for ws in load_workbook(path, read_only=True, data_only=True).worksheets:
            rows += from_table([[("" if v is None else str(v)) for v in r] for r in ws.iter_rows(values_only=True)], src)
        return rows
    if suffix == ".pdf":
        import pdfplumber
        out: list[dict] = []
        with pdfplumber.open(path) as pdf:
            for n, page in enumerate(pdf.pages, 1):
                if settings.ai_enabled:
                    text = "\n".join(" | ".join((c or "") for c in row) for t in page.extract_tables() for row in t) \
                        or (page.extract_text() or "")
                    try:
                        res = gemini.generate_structured(PROMPT + "\n\nPAGE TEXT:\n" + text, Page) if text.strip() else \
                            gemini.generate_structured(PROMPT, Page, file_bytes=_page_png(page), mime_type="image/png")
                        out += [{**r.model_dump(), "class_level": norm_class(r.class_level), "source": src} for r in res.rows]
                        print(f"page {n}: {len(res.rows)} rows (gemini)")
                        continue
                    except Exception as exc:
                        print(f"page {n}: gemini failed ({exc}); falling back to table reader")
                for t in page.extract_tables():
                    out += from_table(t, src)
        return out
    if suffix == ".docx":
        text = docx_to_text(path.read_bytes())
        return from_table([line.split(" | ") for line in text.splitlines()], src)
    sys.exit(f"Unsupported file type: {suffix}")


def _page_png(page) -> bytes:
    buf = io.BytesIO()
    page.to_image(resolution=150).original.save(buf, format="PNG")
    return buf.getvalue()


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    rows = [r for r in read_rows(path) if r.get("title")]
    seen, unique = set(), []
    for r in rows:
        key = (r["code"] or r["title"].lower(), r["class_level"])
        if key not in seen:
            seen.add(key)
            unique.append(r)
    for i, r in enumerate(unique, 1):
        r["code"] = r["code"] or f"NOCODE-{i:04d}"
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in unique)
    by_class: dict[str, int] = {}
    for r in unique:
        by_class[r["class_level"]] = by_class.get(r["class_level"], 0) + 1
    print(f"\nWrote {len(unique)} approved titles to {OUT}")
    print("Per class:", by_class)
    print("Next: restart the API (or POST /api/admin/reload) to switch from the sample catalogue.")


if __name__ == "__main__":
    main()
