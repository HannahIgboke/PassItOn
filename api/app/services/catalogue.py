"""The FME approved catalogue (for the quiet 'approved' badge) and its in-memory matching index."""
from __future__ import annotations

import csv
import logging

from sqlmodel import Session, delete, select

from ..config import DATA_DIR
from ..models import ApprovedTitle
from .matcher import CatalogueIndex

log = logging.getLogger(__name__)
CATALOGUE = DATA_DIR / "processed" / "approved_catalogue.csv"
_index: CatalogueIndex | None = None


def _int(v):
    try:
        return int(str(v).strip()) if v not in (None, "") else None
    except ValueError:
        return None


def load_catalogue(session: Session, force: bool = False) -> int:
    if session.exec(select(ApprovedTitle)).first() and not force:
        return 0
    if not CATALOGUE.exists():
        log.warning("No approved catalogue at %s", CATALOGUE)
        return 0
    session.exec(delete(ApprovedTitle))
    with CATALOGUE.open(newline="", encoding="utf-8") as fh:
        rows = [ApprovedTitle(code=r["code"], title=r["title"] or "(title not given in the official list)",
                              authors=r.get("authors", ""), publisher=r.get("publisher", ""), year=_int(r.get("year")),
                              subject=r.get("subject", ""), class_level=r["class_level"], rank=_int(r.get("rank")),
                              source=r.get("source", "")) for r in csv.DictReader(fh)]
    session.add_all(rows)
    session.commit()
    return len(rows)


def get_index(session: Session, refresh: bool = False) -> CatalogueIndex:
    global _index
    if _index is None or refresh:
        # detached plain copies, so the index outlives the session it was built in
        _index = CatalogueIndex.build([ApprovedTitle(**r.model_dump()) for r in session.exec(select(ApprovedTitle)).all()])
    return _index
