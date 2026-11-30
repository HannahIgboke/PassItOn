"""Match messy book-list entries to the official Ranked & Approved catalogue.

Hybrid scoring
- Lexical: RapidFuzz on normalised titles (abbreviations expanded), authors, publishers.
- Structural: class level must overlap; book/volume numbers must agree; subject sanity check.
- Semantic (optional, needs GEMINI_API_KEY): embedding cosine re-ranks borderline candidates.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from ..config import settings
from ..models import ApprovedTitle, ListItem, MatchResult
from ..normalize import (NON_TEXTBOOK, book_number, core_title, normalize_party, normalize_publisher,
                         normalize_subject, normalize_title, parse_class_levels, subject_family)

log = logging.getLogger(__name__)


@dataclass
class _Entry:
    row: ApprovedTitle
    title: str
    authors: str
    publisher: str
    subject: str
    family: str
    book_no: int | None


@dataclass
class CatalogueIndex:
    entries: list[_Entry] = field(default_factory=list)
    by_class: dict[str, list[_Entry]] = field(default_factory=dict)
    _emb_cache: dict[str, list[float]] = field(default_factory=dict)

    @classmethod
    def build(cls, rows: list[ApprovedTitle]) -> "CatalogueIndex":
        idx = cls()
        for r in rows:
            e = _Entry(r, core_title(r.title), normalize_party(r.authors), normalize_publisher(r.publisher),
                       normalize_subject(r.subject), subject_family(r.subject), book_number(r.title))
            idx.entries.append(e)
            idx.by_class.setdefault(r.class_level, []).append(e)
        return idx

    # ------------------------------------------------------------------
    def _score(self, item: ListItem, e: _Entry, n_title: str, n_auth: str, n_pub: str, n_subj: str) -> float:
        parts = [(title_similarity(n_title, e.title), 0.7)]
        if n_auth and e.authors:
            parts.append((fuzz.token_set_ratio(n_auth, e.authors), 0.2))
        if n_pub and e.publisher:
            parts.append((fuzz.token_set_ratio(n_pub, e.publisher), 0.1))
        total_w = sum(w for _, w in parts)
        score = sum(s * w for s, w in parts) / total_w

        item_no = book_number(item.title)
        if item_no and e.book_no and item_no != e.book_no:
            score -= 25
        # Generic titles ("History for Junior Secondary Schools") collide across publishers. When the list
        # names an author or publisher and it disagrees, it's a different book: never auto-approve.
        auth_s = fuzz.token_set_ratio(n_auth, e.authors) if n_auth and e.authors else None
        pub_s = fuzz.token_set_ratio(n_pub, e.publisher) if n_pub and e.publisher else None
        disagrees = (auth_s is not None and auth_s < 45) or (pub_s is not None and pub_s < 45)
        agrees = (auth_s or 0) >= 70 or (pub_s or 0) >= 70
        if disagrees and not agrees:
            score = min(score, settings.match_review - 1)
        elif not agrees and len(e.title.split()) <= 3:
            score = min(score, settings.match_accept - 1)   # generic title, nothing else to confirm it
        if n_subj and e.subject and subject_family(item.subject) != e.family \
                and fuzz.token_set_ratio(n_subj, e.subject) < 50:
            score -= 10
        return max(0.0, min(100.0, score))

    def _semantic(self, query: str, cands: list[_Entry]) -> list[float] | None:
        if not settings.ai_enabled:
            return None
        try:
            from . import gemini
            missing = [c.row.title for c in cands if c.row.title not in self._emb_cache]
            texts = [query] + missing
            vecs = gemini.embed(texts)
            for t, v in zip(missing, vecs[1:]):
                self._emb_cache[t] = v
            q = vecs[0]
            return [_cos(q, self._emb_cache[c.row.title]) for c in cands]
        except Exception:  # never let the optional layer break matching
            log.warning("Semantic re-rank skipped", exc_info=True)
            return None

    # ------------------------------------------------------------------
    def match(self, item: ListItem, focus_class: str | None = None) -> MatchResult:
        classes = parse_class_levels(item.title) or parse_class_levels(item.class_text)
        # "Book 2" on a list headed "JS1 - 3" is the JSS2 book.
        n = book_number(item.title)
        if n and len(classes) > 1:
            prefix = classes[0].rstrip("0123456789")
            if all(c.startswith(prefix) for c in classes) and f"{prefix}{n}" in classes:
                classes = [f"{prefix}{n}"]
        ranked = [c for c in classes if c in settings.ranked_classes]
        if focus_class:
            ranked = [c for c in ranked if c == focus_class] or ranked

        if classes and not ranked:
            return MatchResult(item=item, class_levels=classes, status="not_yet_ranked", score=0,
                               reason="This class is not covered by the current approved list yet "
                                      f"(phase 1 covers {', '.join(settings.ranked_classes)}).")

        if NON_TEXTBOOK.search(item.title) or NON_TEXTBOOK.search(item.subject or ""):
            return MatchResult(item=item, class_levels=classes, status="not_yet_ranked", score=0,
                               reason="Reference or exam-prep book: not part of the textbook ranking.")

        pool = [e for c in ranked for e in self.by_class.get(c, [])] if ranked else self.entries
        # Only judge a book against approved titles in its own subject; if that subject hasn't been ranked
        # for this class yet, the book can't be "not approved".
        family = subject_family(item.subject) or subject_family(item.title)
        if family and ranked:
            covered = {e.family for e in pool}
            if family not in covered:
                return MatchResult(item=item, class_levels=classes, status="not_yet_ranked", score=0,
                                   reason=f"{item.subject or 'This subject'} isn't on the approved list for "
                                          f"{', '.join(ranked)} yet.")
            pool = [e for e in pool if e.family == family]
        if not pool:
            return MatchResult(item=item, class_levels=classes, status="needs_review", score=0,
                               reason="No catalogue entries for this class.")

        n_title, n_auth = core_title(item.title), normalize_party(item.authors)
        n_pub, n_subj = normalize_publisher(item.publisher), normalize_subject(item.subject)
        scored = sorted(((self._score(item, e, n_title, n_auth, n_pub, n_subj), e) for e in pool),
                        key=lambda t: t[0], reverse=True)[:8]

        best_score, best = scored[0]
        if settings.match_review - 10 <= best_score < settings.match_accept:
            sims = self._semantic(item.title, [e for _, e in scored])
            if sims:
                scored = sorted(((0.65 * s + 0.35 * max(sim, 0) * 100, e) for (s, e), sim in zip(scored, sims)),
                                key=lambda t: t[0], reverse=True)
                best_score, best = scored[0]

        alternatives = [e.row for s, e in scored[1:4] if s >= settings.match_review - 15]
        best_score = round(best_score, 1)

        if not classes and best_score >= settings.match_accept:
            status, reason = "approved", "Matched an approved title (class not stated on the list)."
        elif not classes:
            status, reason = "needs_review", "Class not stated; please confirm the class."
        elif best_score >= settings.match_accept:
            status, reason = "approved", f"Matches approved title {best.row.code}."
        elif best_score >= settings.match_review:
            status, reason = "needs_review", "Close to an approved title; confirm it is the same book."
        else:
            status, reason = "not_approved", ("Not on the approved list for "
                                              f"{', '.join(ranked)}. Unranked titles are barred from classrooms.")
        return MatchResult(item=item, class_levels=classes, status=status, score=best_score,
                           match=best.row if status in ("approved", "needs_review") else None,
                           alternatives=alternatives if status != "approved" else [], reason=reason)

    def search(self, query: str, class_level: str | None = None, limit: int = 20) -> list[ApprovedTitle]:
        pool = self.by_class.get(class_level, []) if class_level else self.entries
        if not query.strip():
            return [e.row for e in pool[:limit]]
        q = normalize_title(query)
        scored = sorted(pool, key=lambda e: max(fuzz.partial_ratio(q, e.title),
                                                fuzz.token_set_ratio(q, e.title + " " + e.authors + " " + e.publisher)),
                        reverse=True)
        return [e.row for e in scored[:limit]]


def title_similarity(a: str, b: str) -> float:
    """Similarity of two *core* titles (see normalize.core_title), 0-100.

    - Edit-distance and word-order-insensitive similarity, averaged.
    - If every word of `a` appears in `b` ("Countdown English" vs "Countdown English Language"), trust the overlap.
    - Each distinctive word of `a` missing from `b` ("Living", "Smart Kids") costs 12 points: brand words
      are what tell two Social Studies books apart.
    """
    if not a or not b:
        return 0.0
    base = 0.5 * fuzz.ratio(a, b) + 0.5 * fuzz.token_sort_ratio(a, b)
    b_words = b.split()
    missing = [w for w in a.split() if len(w) >= 3 and not any(fuzz.ratio(w, x) >= 85 for x in b_words)]
    if not missing:
        base = max(base, fuzz.token_set_ratio(a, b))
    return max(0.0, base - 12 * min(len(missing), 3))


def _cos(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0
