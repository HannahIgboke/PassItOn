"""Features for the 'will this book still be on next year's list?' model.

ONE place defines the features, used both by the notebook (training) and by the API (scoring), so the two can never
drift apart. Every feature is something we know at the moment a parent passes a book on.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from ..normalize import NON_TEXTBOOK, book_number, normalize_publisher, subject_family

# Subjects renamed or merged by the 2025 revised Basic Education Curriculum.
CURRICULUM_CHANGED = {"science", "citizenship", "digital", "basic technology", "prevocational", "cca"}
LANG = {"hausa", "yoruba", "igbo", "urhobo", "edo", "efik", "ibibio"}
REL = {"crs", "irs"}
MAJOR_PUBLISHERS = ("pearson", "longman", "learn africa", "evans", "university", "macmillan", "spectrum", "oxford",
                    "cambridge", "heinemann", "nelson", "tonad", "africana", "rasmed", "bounty", "extension")
CORE = {"english", "mathematics"}

NUMERIC = ["is_series", "has_year", "edition_age", "is_major_publisher", "has_publisher", "is_core",
           "curriculum_changed", "is_language", "is_religion", "is_literature", "is_senior", "class_no",
           "books_in_slot", "title_words", "says_new_edition", "is_workbook"]
CATEGORICAL = ["family_group"]
FEATURES = NUMERIC + CATEGORICAL


@dataclass
class BookRecord:
    """The minimum we know about a book on a school's list."""
    title: str
    subject: str
    class_level: str          # JSS1 ... SS3
    session: str              # session of the list it appears on, e.g. 2026/2027
    publisher: str = ""
    edition_year: int | None = None


def family_group(family: str) -> str:
    if family in CORE:
        return family
    if family in CURRICULUM_CHANGED:
        return "curriculum_changed"
    if family in LANG:
        return "language"
    if family in REL:
        return "religion"
    if family in {"literature"}:
        return "literature"
    if family.startswith("trade"):
        return "trade"
    return "other"


def featurise(records: list[BookRecord]) -> list[dict]:
    """Feature dicts for a batch of books (the batch is needed for 'books competing in the same slot')."""
    fams = [subject_family(r.subject) or subject_family(r.title) for r in records]
    slot = Counter((r.class_level, f) for r, f in zip(records, fams))
    out = []
    for r, fam in zip(records, fams):
        start = int(r.session[:4]) if r.session[:4].isdigit() else 2026
        pub = normalize_publisher(r.publisher)
        out.append({
            "is_series": int(book_number(r.title) is not None or bool(re.search(r"\bbooks?\s*\d", r.title, re.I))),
            "has_year": int(r.edition_year is not None),
            "edition_age": max(0, min(15, start - r.edition_year)) if r.edition_year else 0,
            "is_major_publisher": int(any(p in pub for p in MAJOR_PUBLISHERS)),
            "has_publisher": int(bool(pub)),
            "is_core": int(fam in CORE),
            "curriculum_changed": int(fam in CURRICULUM_CHANGED),
            "is_language": int(fam in LANG),
            "is_religion": int(fam in REL),
            "is_literature": int(fam == "literature"),
            "is_senior": int(r.class_level.startswith("SS")),
            "class_no": int(r.class_level[-1]) if r.class_level[-1:].isdigit() else 0,
            "books_in_slot": slot[(r.class_level, fam)],
            "title_words": len(r.title.split()),
            "says_new_edition": int(bool(re.search(r"\b(new edition|revised|20\d\d edition|\(20\d\d\))", r.title, re.I))),
            "is_workbook": int(bool(re.search(r"work\s?book|activity book", r.title, re.I))),
            "family_group": family_group(fam),
        })
    return out


_GENERIC = re.compile(r"\b(senior|junior|secondary|schools?|colleges?|for|and|the|of|literature|supplementary|"
                      r"textbooks?|books?|texts?|jss?\d?|sss?\d?|\d+)\b|[&,;:()\-]", re.I)


def is_textbook_title(title: str, subject: str) -> bool:
    """False for stationery, exam series, headings ("Literature") and fragments ("Senior Secondary Schools & Colleges")."""
    if NON_TEXTBOOK.search(title) or NON_TEXTBOOK.search(subject or "") or len(title) < 6:
        return False
    return bool(_GENERIC.sub(" ", title).strip())
