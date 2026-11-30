"""Book-list reader: photo / PDF / DOCX  ->  structured list of books.

Strategy
1. DOCX/PDF with a text layer  -> extract text -> Gemini structures it (cheap, accurate).
2. Photo or scanned PDF         -> Gemini vision reads the image directly.
3. No API key                   -> rule-based fallback for DOCX/PDF text (lower accuracy).
"""
from __future__ import annotations

import logging
import re

from pydantic import BaseModel

from ..models import ListItem, ParsedList
from ..normalize import parse_class_levels
from . import gemini
from .extract import IMAGE_TYPES, PDF_TYPES, file_to_text

log = logging.getLogger(__name__)

PROMPT = """You are reading a Nigerian school's textbook list ("book list") for parents.
Extract EVERY textbook, novel, dictionary or workbook a pupil must buy. For each book return:
- subject: the subject heading it sits under (e.g. "Mathematics", "Basic Science"), as written but in Title Case.
- title: the book title exactly as written, without the author or publisher.
- authors: authors as written ("" if absent). Keep "et al".
- publisher: publisher as written ("" if absent).
- edition_year: a 4-digit year if the list states an edition or publication year for that book, else null.
- class_text: the class(es) the book is for, exactly as written (e.g. "JSS 1", "JS1 - 3", "Primary 4", "SS 2 & 3").
  If the class only appears in a section heading, copy it from the heading. "" if unknown.
- is_workbook: true for workbooks, activity books, exercise/practice books meant to be written in.
- is_supplementary: true if listed under a "supplementary", "optional" or "recommended reading" heading.
- price_ngn: the price in naira as a whole number if the list shows one (e.g. "4,500" or "N4500" -> 4500), else null.

Rules:
- One entry per distinct book per class. If one line says "Books 1-3" for "JS1-3", keep it as one entry
  with class_text "JS1 - 3".
- Ignore stationery and equipment (exercise books, notebooks, graph books, mathematical sets, calculators,
  lab coats, crayons, pens, files, uniforms) and fees. Dictionaries and novels ARE books: keep them.
- Handwritten or photographed lists are common: read them carefully; a list may be tilted or unevenly lit.
- Do not invent books, authors or years. If a field is unreadable, leave it empty.
- Also return the school's name and the academic session (e.g. "2026/2027") if shown, else "".
"""


class _GeminiOut(BaseModel):
    school: str = ""
    session: str = ""
    items: list[ListItem]


def parse_upload(data: bytes, mime: str) -> ParsedList:
    text = file_to_text(data, mime)
    has_text = len(text.strip()) > 80

    if gemini.settings.ai_enabled:
        try:
            if has_text:
                out = gemini.generate_structured(
                    PROMPT + "\n\nBOOK LIST (tables shown as ' | ' separated rows):\n" + text[:60_000],
                    _GeminiOut,
                )
                method = "gemini-text"
            elif mime in IMAGE_TYPES or mime in PDF_TYPES:
                out = gemini.generate_structured(PROMPT, _GeminiOut, file_bytes=data, mime_type=mime)
                method = "gemini-vision"
            else:
                raise ValueError(f"Unsupported file type: {mime}")
            items = [_clean(i) for i in out.items if i.title.strip()]
            return ParsedList(school=out.school, session=out.session, items=items, method=method)
        except gemini.AIUnavailable:
            raise
        except Exception as exc:  # network / quota / schema errors -> fall back if we can
            log.exception("Gemini parsing failed")
            if not has_text:
                raise RuntimeError(f"AI could not read this file: {exc}") from exc
            parsed = heuristic_parse(text)
            parsed.warnings.append(f"AI parsing failed ({type(exc).__name__}); used rule-based reader.")
            return parsed

    if has_text:
        parsed = heuristic_parse(text)
        parsed.warnings.append("No GEMINI_API_KEY set: used the rule-based reader (less accurate).")
        return parsed
    raise gemini.AIUnavailable("Reading photos needs GEMINI_API_KEY in your .env file.")


# ---------------------------------------------------------------------------
# Rule-based fallback
# Handles the three layouts seen in real Nigerian lists:
#   A. table with TITLE | AUTHOR | PUBLISHER columns and subject headings as single-cell rows
#   B. table with a SUBJECT column, "Title by Author" in one cell and a PRICE column
#   C. free text: class headings (JSS 1), subject headings (MATHEMATICS), numbered "Title by Author" lines
# ---------------------------------------------------------------------------
_WORKBOOK = re.compile(r"\b(work\s?book|activity\s+book|practice\s+book|wk\.?\s*bk)\b", re.I)
_SUPP = re.compile(r"^\s*(supplementary|optional|recommended reading)\b", re.I)
_SESSION = re.compile(r"\b(20\d\d)\s*[/\-–]\s*(20\d\d)\b")
_YEAR = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")
_NUMBERED = re.compile(r"^\s*(\d{1,2})\s*[.)]?\s+(?=\S)(.*)$")
_BY = re.compile(r"\s+(?:by|par)\s*[:\-]?\s*", re.I)
_PRICE = re.compile(r"#?\s*(\d{1,3}(?:,\d{3})+|\d{3,6})\b")
_CLASS_ONLY = re.compile(r"^\s*(?:j\.?s\.?s?\.?|s\.?s\.?s?\.?|grade|basic|primary|pry)\s*\d(?:\s*(?:&|-|–|and|to)\s*\d)?\s*$", re.I)
_SUBHEADING = re.compile(r"(reading list|^prose$|^drama$|^poetry$|^art materials)", re.I)
_NOT_A_BOOK = re.compile(
    r"\b(note\s?books?|exercise\s+books?|\d+\s*leaves|pencils?|rulers?|mathematical\s+set|math\s+set|sketch\s*pad|"
    r"drawing\s+(?:book|board|broad|jacket)|jacket|tee\s*[-–]?\s*square|t[-\s]square|set\s*square|poster\s+colou?r|"
    r"water\s*colou?r|felt\s+tips?|palette|brush(?:es)?|crayons?|biros?|erasers?|sharpeners?|cardboard|glue|"
    r"scissors|kits?|apron|lab(?:oratory)?\s+coat|graph\s+(?:exercise\s+)?books?|copy\s+notebook|files?\b|"
    r"matchet|machete|cutlass|hoe\b|recorder\b|instruments?\b|manuscript\s+book|wellington|boots|gloves|calculator|metric\s+rule|\brule\b)", re.I)
_SKIP_LINE = re.compile(r"^(s/?no?|list of books|the international school|university of|session)\b", re.I)


def _clean(item: ListItem) -> ListItem:
    item.title = " ".join(item.title.split()).strip(" -–.;,")
    item.subject = " ".join(item.subject.split()).strip(" -–:")
    item.authors = " ".join(item.authors.split()).strip(" -–.;,")
    item.publisher = " ".join(item.publisher.split()).strip(" -–.;,")
    if not item.is_workbook and _WORKBOOK.search(item.title):
        item.is_workbook = True
    if not item.edition_year:
        m = _YEAR.search(item.title + " " + item.authors)
        item.edition_year = int(m.group(1)) if m else None
    return item


def _subject_from_heading(text: str) -> str:
    t = re.split(r"\(|\s[-–]\s|\s(?:j\.?\s?s|s\.?\s?s|pry|pri|primary|basic|grade)\.?\s*s?\.?\s*\d", text, maxsplit=1, flags=re.I)[0]
    t = re.sub(r"\b(compulsory|optional)\b", "", t, flags=re.I).strip(" -–:")
    return t.title() if t.isupper() else t


def _is_heading_text(text: str) -> bool:
    text = re.sub(r"\(.*?\)", "", text)   # "(Compulsory)" shouldn't stop a heading being a heading
    letters = [ch for ch in text if ch.isalpha()]
    return bool(letters) and sum(ch.isupper() for ch in letters) / len(letters) > 0.8 and 2 <= len(text) <= 90


def _split_title_author(text: str) -> tuple[str, str]:
    parts = _BY.split(text, maxsplit=1)
    return (parts[0], parts[1]) if len(parts) == 2 else (text, "")


def _split_merged(title: str, authors: str) -> list[tuple[str, str]]:
    """One cell sometimes holds two books: 'New Oxford ... School 1 & 2 Spectrum High standard English ... JS3'."""
    auth_parts = re.split(r"(?<=al\.)\s+(?=[A-Z])|(?<=al)\s+(?=[A-Z])", authors)
    if len(auth_parts) != 2:
        return [(title, authors)]
    m = re.search(r"(?:Schools?|School\s*\d(?:\s*&\s*\d)?(?:\s*\([A-Z0-9 ]+\))?\)?)\s+(?=[A-Z][a-z]+\s+[A-Z])", title)
    if not m or m.end() >= len(title) - 5:
        return [(title, authors)]
    return [(title[: m.end()].strip(), auth_parts[0]), (title[m.end():].strip(), auth_parts[1])]


def _price(text: str) -> int | None:
    m = _PRICE.search(text or "")
    return int(m.group(1).replace(",", "")) if m else None


def heuristic_parse(text: str) -> ParsedList:
    school, session = "", ""
    m = _SESSION.search(text)
    if m:
        session = f"{m.group(1)}/{m.group(2)}"

    items: list[ListItem] = []
    subject, class_text, supplementary = "", "", False
    cols: dict[str, int] = {}

    def add(title: str, authors: str = "", publisher: str = "", price: int | None = None, cls: str = ""):
        title = re.sub(r"^\s*[-–•]\s*", "", title)
        if len(re.findall(r"[A-Za-z]{2,}", title)) < 1 or _NOT_A_BOOK.search(title):
            return
        if not authors:
            title, authors = _split_title_author(title)
        own = cls or (title if parse_class_levels(title) else class_text)
        opt = supplementary or bool(re.search(r"\(optional\)", title + " " + authors, re.I))
        items.append(_clean(ListItem(subject=subject, title=re.sub(r"\(optional\)", "", title, flags=re.I),
                                     authors=authors, publisher=publisher, class_text=own,
                                     is_supplementary=opt, price_ngn=price)))

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if not school and "|" not in line and re.search(r"\b(school|college|academy)\b", line, re.I) \
                and not re.search(r"\b(list|junior|senior|for)\b", line, re.I):
            school = line.title() if line.isupper() else line
            continue

        if "|" in line:
            cells = [c.strip() for c in line.split("|")]
            low = [c.lower() for c in cells]
            if sum(bool(re.search(r"title|author|publisher|subject|price", c)) for c in low) >= 2:
                cols = {}
                for i, c in enumerate(low):
                    for key in ("subject", "title", "author", "publisher", "price"):
                        if key in c and key not in cols:
                            cols[key] = i
                if "title" not in cols and "author" in cols:
                    cols["title"] = cols["author"]
                continue
            get = lambda k: cells[cols[k]] if k in cols and cols[k] < len(cells) else ""  # noqa: E731
            if cols.get("subject") is not None and get("subject") and not get("subject").isdigit():
                subject, supplementary = _subject_from_heading(get("subject")), False
            title_cell = get("title") if cols else next((c for c in cells if c and not c.isdigit()), "")
            others = [c for i, c in enumerate(cells) if c and i != cols.get("title") and not re.fullmatch(r"\d{1,3}\s*\d?", c)]
            if not title_cell:
                continue
            if not others or (len(others) == 1 and others[0] == get("subject")):
                if _SUPP.search(title_cell):
                    supplementary = True
                    continue
                if _SUBHEADING.search(title_cell) or _CLASS_ONLY.match(title_cell):
                    if parse_class_levels(title_cell):
                        class_text = title_cell
                    continue
                if _is_heading_text(title_cell) and not get("subject"):
                    subject, supplementary = _subject_from_heading(title_cell), False
                    class_text = title_cell if parse_class_levels(title_cell) else class_text
                    continue
            same_cell = cols.get("title") == cols.get("author")
            authors = "" if same_cell else get("author")
            price = _price(get("price")) if "price" in cols else None
            for t, a in _split_merged(title_cell, authors):
                add(t, a, get("publisher"), price)
            continue

        # free-text layout
        if _SKIP_LINE.match(line):
            continue
        if _CLASS_ONLY.match(line):
            class_text, subject, supplementary = line, "", False
            continue
        num = _NUMBERED.match(line)
        if num:
            add(num.group(2))
            continue
        if _SUBHEADING.search(line):
            continue
        if _is_heading_text(line) and not _NOT_A_BOOK.search(line):
            subject, supplementary = _subject_from_heading(line), bool(re.search(r"optional", line, re.I))
            continue
        if items and not _is_heading_text(line) and len(line) < 90 and not re.match(r"^[A-Z][a-z]+ [A-Z]", line):
            items[-1].authors = (items[-1].authors + " " + line).strip()  # wrapped continuation line
    return ParsedList(school=school, session=session, items=items, method="heuristic")
