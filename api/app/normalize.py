"""Text normalisation for Nigerian school book lists.

Book lists are messy: "NGM Bk 2", "New Gen. Maths for JSS 2", "Basic 8", "JS1 - 3".
Everything that compares titles or classes goes through these helpers.
"""
from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------------------
# Class levels
# ---------------------------------------------------------------------------
CLASS_ORDER = [f"P{i}" for i in range(1, 7)] + [f"JSS{i}" for i in range(1, 4)] + [f"SS{i}" for i in range(1, 4)]

_DASH = r"\s*(?:-|–|—|to|&|and|/)\s*"

_PATTERNS: list[tuple[re.Pattern, str]] = [
    # Senior secondary: SS1, SSS 2, S.S.3, Senior Secondary 1, SS 1 - 3
    (re.compile(rf"\b(?:s\.?\s?s\.?\s?s?\.?|senior\s+sec(?:ondary)?(?:\s+school)?)\s*([1-3])(?:{_DASH}(?:s\.?s\.?s?\.?\s*)?([1-3]))?\b", re.I), "SS"),
    # Junior secondary: JSS1, JS 2, J.S.S 3, Junior Secondary 1, JS1 - 3
    (re.compile(rf"\b(?:j\.?\s?s\.?\s?s?\.?|junior\s+sec(?:ondary)?(?:\s+school)?)\s*([1-3])(?:{_DASH}(?:j\.?s\.?s?\.?\s*)?([1-3]))?\b", re.I), "JSS"),
    # Primary: Primary 4, Pry 1, Pri. 2, P4, Basic 1-6
    (re.compile(rf"\b(?:primary|pry|pri)\.?\s*([1-6])(?:{_DASH}([1-6]))?\b", re.I), "P"),
    (re.compile(rf"\bp\s?([1-6])(?:{_DASH}p?\s?([1-6]))?\b", re.I), "P"),
]
_BASIC = re.compile(rf"\bbasic\s*([1-9])(?:{_DASH}([1-9]))?\b", re.I)


def _expand(prefix: str, a: str, b: str | None) -> list[str]:
    lo, hi = int(a), int(b) if b else int(a)
    if hi < lo:
        lo, hi = hi, lo
    return [f"{prefix}{i}" for i in range(lo, hi + 1)]


def _basic_to_class(n: int) -> str:
    return f"P{n}" if n <= 6 else f"JSS{n - 6}"


def parse_class_levels(text: str | None) -> list[str]:
    """Return every class code mentioned in `text`, in school order.

    >>> parse_class_levels("JS1 – 3")
    ['JSS1', 'JSS2', 'JSS3']
    >>> parse_class_levels("Basic 7")
    ['JSS1']
    """
    if not text:
        return []
    found: set[str] = set()
    for pattern, prefix in _PATTERNS:
        for m in pattern.finditer(text):
            found.update(_expand(prefix, m.group(1), m.group(2)))
    for m in _BASIC.finditer(text):
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        for n in range(min(lo, hi), max(lo, hi) + 1):
            found.add(_basic_to_class(n))
    return [c for c in CLASS_ORDER if c in found]


def school_stage(class_code: str | None) -> str:
    if not class_code:
        return "default"
    if class_code.startswith("P"):
        return "primary"
    if class_code.startswith("JSS"):
        return "junior_secondary"
    if class_code.startswith("SS"):
        return "senior_secondary"
    return "default"


# ---------------------------------------------------------------------------
# Titles, authors, publishers
# ---------------------------------------------------------------------------
_ABBREVIATIONS = {
    r"\bngm\b": "new general mathematics",
    r"\bnew\s+gen\.?\b": "new general",
    r"\bmaths?\b": "mathematics",
    r"\bbk?s?\b\.?": "book",
    r"\bbks\b": "book",
    r"\beng\.?\b": "english",
    r"\bsch\.?\b": "school",
    r"\bsec\.?\b": "secondary",
    r"\bpry\.?\b": "primary",
    r"\bnig\.?\b": "nigerian",
    r"\bsci\.?\b": "science",
    r"\btech\.?\b": "technology",
    r"\bj\.?\s?s\.?\s?s\.?\b": "junior secondary school",
    r"\bs\.?\s?s\.?\s?s\.?\b": "senior secondary school",
    r"\bjs\b": "junior secondary school",
    r"\bss\b": "senior secondary school",
    r"\bvol\.?\b": "volume",
    r"\bed(?:n)?\.?\b": "edition",
    r"&": " and ",
}
_ROMAN = {" i ": " 1 ", " ii ": " 2 ", " iii ": " 3 ", " iv ": " 4 ", " v ": " 5 ", " vi ": " 6 "}
_STOP = {"for", "the", "of", "a", "an", "in", "to", "and", "series", "new", "edition", "revised", "school", "schools"}
_PUBLISHER_NOISE = {"ltd", "limited", "plc", "nig", "nigeria", "publishers", "publisher", "publishing",
                    "press", "books", "book", "company", "co", "inc", "educational", "education", "and"}


def _ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def normalize_title(title: str | None) -> str:
    """Lower-case, expand abbreviations, drop punctuation and filler words."""
    if not title:
        return ""
    t = " " + _ascii(title).lower() + " "
    for pat, rep in _ABBREVIATIONS.items():
        t = re.sub(pat, rep, t)
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    t = " " + re.sub(r"\s+", " ", t).strip() + " "
    for roman, digit in _ROMAN.items():
        t = t.replace(roman, digit)
    tokens = [_singular(w) for w in t.split() if w not in _STOP]
    return " ".join(tokens)


def _singular(w: str) -> str:
    """Crude plural folding so 'technologies'/'technology' and 'studies'/'study' compare equal."""
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


_LEVEL_WORDS = {"junior", "senior", "secondary", "primary", "book", "volume", "nursery", "basic", "pupils",
                "students", "learners", "nigeria", "nigerian"}


def core_title(title: str | None) -> str:
    """Normalised title without class/level words and numbers: the words that identify the book.

    Class is checked structurally elsewhere, so 'junior secondary book 1' would only inflate similarity.
    """
    t = re.sub(r"\b(?:jss?|sss?|basic|pry|grade)\s*\d\b", " ", title or "", flags=re.I)  # class tags: JS3, SS1
    words = [w for w in normalize_title(t).split() if w not in _LEVEL_WORDS and not w.isdigit()]
    return " ".join(words) or normalize_title(title)


def book_number(title: str | None) -> int | None:
    """Extract the volume number from titles like 'Book 2' / 'Bk 3' / 'Volume 1'."""
    if not title:
        return None
    m = re.search(r"\b(?:book|bk|volume|vol)\.?\s*([1-9])\b", title, re.I)
    return int(m.group(1)) if m else None


def normalize_party(text: str | None, noise: set[str] | None = None) -> str:
    """Normalise an author or publisher string for comparison."""
    if not text:
        return ""
    t = re.sub(r"[^a-z0-9 ]+", " ", _ascii(text).lower())
    t = re.sub(r"\bet\s*al\b", " ", t)
    words = [w for w in t.split() if len(w) > 1 and w not in (noise or set())]
    return " ".join(words)


def normalize_publisher(text: str | None) -> str:
    return normalize_party(text, _PUBLISHER_NOISE)


def normalize_subject(text: str | None) -> str:
    if not text:
        return ""
    t = _ascii(text).lower()
    t = re.sub(r"\(.*?\)", " ", t)
    t = re.sub(r"[^a-z ]+", " ", t)
    t = re.sub(r"\b(main text|supplementary|compulsory|optional|recommended|textbooks?|books?)\b", " ", t)
    t = re.sub(r"\bmaths?\b", "mathematics", t)
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------------------
# Subject families: schools and the official list name subjects differently.
# The 2025 revised Basic Education Curriculum merged/renamed several subjects, e.g. Social Studies + Civic
# Education -> Social and Citizenship Studies; Computer Studies -> Digital Technologies; Basic Science ->
# Intermediate Science (JSS). We compare subjects by family so a school's "Civic Education" book is checked
# against the approved "Social and Citizenship Studies" titles.
# ---------------------------------------------------------------------------
_SUBJECT_FAMILIES: list[tuple[str, str]] = [
    (r"further\s+math", "further mathematics"),
    (r"literature", "literature"),
    (r"math", "mathematics"),
    (r"english", "english"),
    (r"social|civic|citizenship|security\s+educ|national\s+value", "citizenship"),
    (r"digital|computer\s+stud|\bict\b|information\s+(and\s+communication\s+)?tech|data\s+process", "digital"),
    (r"basic\s+sci|intermediate\s+sci|integrated\s+sci|basic\s+science\s+and\s+tech", "science"),
    (r"basic\s+tech", "basic technology"),
    (r"histor", "history"),
    (r"christian|\bc\.?\s?r\.?\s?[sk]\b|bible\s+knowledge", "crs"),
    (r"islam|\bi\.?\s?r\.?\s?[sk]\b|arabic", "irs"),
    (r"business", "business"),
    (r"cultural|creative|visual\s+art|fine\s+art|\bcca\b|music", "cca"),
    (r"physical|\bp\.?\s?h\.?\s?e\b|health\s+educ", "phe"),
    (r"pre[-\s]?voc|home\s+econ|agric", "prevocational"),
    (r"fashion|garment", "trade fashion"),
    (r"beauty|cosmet", "trade beauty"),
    (r"livestock", "trade livestock"),
    (r"horticult|crop\s+prod", "trade horticulture"),
    (r"solar|photovoltaic", "trade solar"),
    (r"gsm|hardware", "trade gsm"),
    (r"hausa", "hausa"), (r"yoruba", "yoruba"), (r"igbo", "igbo"), (r"french|fran[cç]ais", "french"),
    (r"econom", "economics"), (r"govern", "government"), (r"marketing", "marketing"),
    (r"chemistry", "chemistry"), (r"physics", "physics"), (r"biology", "biology"),
    (r"geograph", "geography"), (r"account", "accounting"), (r"commerce", "commerce"),
    (r"technical\s+draw", "technical drawing"),
]

# Reference and exam-prep material is outside the textbook ranking exercise.
NON_TEXTBOOK = re.compile(
    r"\b(dictionar(y|ies)|past\s+questions?|wassce|bece|jsce|neco|ssce|exam\s+focus|exam\s+pack|"
    r"bible|qur'?an|hymn|atlas|thesaurus|reading\s+list|gateway\s+pack|statistical\s+tables?|mathematical\s+tables?|"
    r"waec|jamb|utme|tracing\s+paper|calligraphy|stadler|staedtler|french\s+curve|flexible\s+curve)\b", re.I)


def subject_family(text: str | None) -> str:
    if not text:
        return ""
    t = _ascii(text).lower()
    for pattern, family in _SUBJECT_FAMILIES:
        if re.search(pattern, t):
            return family
    return normalize_subject(text)
