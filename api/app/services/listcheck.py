"""AI list check: before a book list is published, show what it will mean for families.

For each book on the new list: is it on the Federal Ministry of Education approved list, was it on the school's
current list (so families already hold copies), and how likely is it to stay on next year's list (the trained model).
For each class: books carried over, new and dropped, the cost of the list per pupil, and how many copies families
already hold that the change makes unusable.
"""
from __future__ import annotations

from collections import defaultdict

from sqlmodel import Session, select

from ..config import PRICE_ASSUMPTIONS_NGN
from ..ml import keep as keep_ml
from ..ml.features import BookRecord, is_textbook_title
from ..models import Child, ListItem, School, SchoolItem
from ..normalize import core_title, school_stage
from . import relay
from .catalogue import get_index
from .matcher import title_similarity


def _price(item: ListItem, cls: str) -> int:
    return item.price_ngn or PRICE_ASSUMPTIONS_NGN.get(school_stage(cls), 4_100)


def check(db: Session, items: list[ListItem], session: str, school: School | None) -> dict:
    from ..seed import classes_for
    index = get_index(db)
    current: dict[str, list[SchoolItem]] = defaultdict(list)
    finishing: dict[str, int] = defaultdict(int)
    if school:
        for r in db.exec(select(SchoolItem).where(SchoolItem.school_id == school.id, SchoolItem.kind == "book")).all():
            if r.session == relay.latest_session_for(db, school.id, r.class_level):
                current[r.class_level].append(r)
        for c in db.exec(select(Child).where(Child.school_id == school.id)).all():
            finishing[c.finished_class] += 1

    rows, records, where = [], [], []
    for i, it in enumerate(items):
        classes = classes_for(it)
        if not classes or not is_textbook_title(it.title, it.subject):
            rows.append({"index": i, "classes": classes, "approval": "unknown", "carried": None, "keep_p": None,
                         "note": "Class not stated" if not classes else "Not a class textbook"})
            continue
        m = index.match(it)
        approval = {"approved": "approved", "not_approved": "not_approved"}.get(m.status, "not_ranked_yet")
        ct = core_title(it.title)
        carried = any(title_similarity(ct, core_title(r.title)) >= 85 for c in classes for r in current.get(c, []))
        rows.append({"index": i, "classes": classes, "approval": approval, "carried": carried if school else None,
                     "keep_p": None, "note": m.reason})
        records.append(BookRecord(title=it.title, subject=it.subject, class_level=classes[0], session=session,
                                  publisher=it.publisher, edition_year=it.edition_year))
        where.append(i)
    probs = keep_ml.predict(records) or []
    for i, p in zip(where, probs):
        rows[i]["keep_p"] = round(p, 2)

    per_class = []
    for cls in sorted({c for r in rows for c in r["classes"] if r["keep_p"] is not None}):
        mine = [(items[r["index"]], r) for r in rows if cls in r["classes"] and r["keep_p"] is not None]
        new_titles = {core_title(it.title) for it, _ in mine}
        cur = current.get(cls, [])
        dropped = [r for r in cur if all(title_similarity(core_title(r.title), t) < 85 for t in new_titles)]
        carried = sum(1 for _, r in mine if r["carried"])
        per_class.append({
            "class_level": cls, "books": len(mine), "carried_over": carried if school else None,
            "new": (len(mine) - carried) if school else None, "dropped": len(dropped) if school else None,
            "dropped_titles": [d.title for d in dropped][:8],
            "cost_per_pupil": sum(_price(it, cls) for it, _ in mine),
            "current_cost": sum(r.new_price for r in cur) if cur else None,
            "copies_made_unusable": len(dropped) * finishing.get(cls, 0) if school else None,
            "reusable_next_year": round(sum(r["keep_p"] for _, r in mine) / max(len(mine), 1), 2),
        })
    judged = [r for r in rows if r["approval"] in ("approved", "not_approved")]
    summary = {
        "books": sum(1 for r in rows if r["keep_p"] is not None),
        "approved": sum(1 for r in judged if r["approval"] == "approved"),
        "not_approved": sum(1 for r in judged if r["approval"] == "not_approved"),
        "not_ranked_yet": sum(1 for r in rows if r["approval"] == "not_ranked_yet"),
        "carried_over": sum(1 for r in rows if r["carried"]) if school else None,
        "copies_made_unusable": sum(c["copies_made_unusable"] or 0 for c in per_class) if school else None,
        "reusable_next_year": round(sum(r["keep_p"] for r in rows if r["keep_p"] is not None) /
                                    max(1, sum(1 for r in rows if r["keep_p"] is not None)), 2),
    }
    return {"summary": summary, "classes": per_class, "items": rows}
