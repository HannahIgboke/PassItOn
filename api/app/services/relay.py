"""The PassItOn engine.

- plan_for(child):      what the child needs for next class, what's available from families at the school, savings
- pass_on_for(child):   what the child finished with, suggested prices, demand, and how likely each book stays listed
- suggest_price(...):   fair second-hand price from new price, condition and supply/demand at the school
- keep_probability(...): chance a book is still on the school's list next session, learnt from the school's history
- impact(...):          naira saved, items reused, paper/textile kept in use, CO2e avoided, books donated
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field

from sqlmodel import Session, select

from ..config import CONDITION_FACTOR, IMPACT_ASSUMPTIONS, UNIFORM_TEMPLATE
from ..models import Child, Listing, School, SchoolItem
from ..ml import keep as keep_ml
from ..ml.features import BookRecord
from ..normalize import school_stage

LANGUAGES = {"hausa", "yoruba", "igbo", "urhobo", "edo", "efik", "ibibio"}
RELIGIONS = {"crs", "irs"}
STREAM_ONLY = {
    "science": {"chemistry", "physics", "further mathematics", "technical drawing"},
    "commercial": {"accounting", "commerce", "marketing"},
    "arts": {"literature", "government", "history", "cca"},
}
UNIFORM_KG = {f"uniform:{slug}": kg for slug, _, _, kg in UNIFORM_TEMPLATE}
HANDDOWN_SHARE = 0.7      # share of incoming pupils without an older sibling's copy (assumption)


def option_group(family: str, class_level: str) -> str:
    if family in LANGUAGES:
        return "language"
    if family in RELIGIONS:
        return "religion"
    if class_level.startswith("SS"):
        for stream, fams in STREAM_ONLY.items():
            if family in fams:
                return f"stream:{stream}"
    return ""


def fits_child(item: SchoolItem, child: Child) -> bool:
    g = item.option_group
    if g == "language":
        return not child.language or item.family == child.language
    if g == "religion":
        return not child.religion or item.family == child.religion
    if g.startswith("stream:"):
        return not child.stream or g == f"stream:{child.stream}"
    return True


def latest_session(db: Session, school_id: int) -> str:
    sessions = db.exec(select(SchoolItem.session).where(SchoolItem.school_id == school_id,
                                                         SchoolItem.kind == "book")).all()
    return max(sessions) if sessions else ""


def latest_session_for(db: Session, school_id: int, class_level: str) -> str:
    """Newest session that has a list for this class (junior and senior lists are often published separately)."""
    sessions = db.exec(select(SchoolItem.session).where(SchoolItem.school_id == school_id, SchoolItem.kind == "book",
                                                         SchoolItem.class_level == class_level)).all()
    return max(sessions) if sessions else ""


def class_items(db: Session, school_id: int, class_level: str, child: Child | None = None) -> list[SchoolItem]:
    session = latest_session_for(db, school_id, class_level)
    books = db.exec(select(SchoolItem).where(SchoolItem.school_id == school_id, SchoolItem.session == session,
                                             SchoolItem.class_level == class_level, SchoolItem.kind == "book")).all()
    uniforms = db.exec(select(SchoolItem).where(SchoolItem.school_id == school_id,
                                                SchoolItem.kind == "uniform")).all()
    items = list(books) + list(uniforms)
    return [i for i in items if child is None or fits_child(i, child)]


# ---------------------------------------------------------------------------
# Learning from a school's history: how often does a subject's book survive to the next session?
# ---------------------------------------------------------------------------
@dataclass
class KeepModel:
    by_family: dict[str, float]
    overall: float
    survivors: set[str]          # keys on the latest list that were also on the previous list
    ml: dict[int, float]         # SchoolItem.id -> probability from the trained model (empty if none loaded)
    why: dict[int, list[dict]] = field(default_factory=dict)   # SchoolItem.id -> main reasons for its score

    def reasons(self, item: SchoolItem) -> list[dict]:
        return self.why.get(item.id, []) if item.kind == "book" else []

    def p(self, item: SchoolItem) -> float:
        if item.kind == "uniform":
            return 0.95           # uniforms rarely change
        if item.id in self.ml:
            return round(self.ml[item.id], 2)
        base = self.by_family.get(item.family, self.overall)
        if item.key in self.survivors:
            base = min(0.95, base + 0.15)   # a book that already survived one change tends to stay
        return round(base, 2)


_keep_cache: dict[int, KeepModel] = {}


def keep_model(db: Session, school_id: int) -> KeepModel:
    if school_id in _keep_cache:
        return _keep_cache[school_id]
    rows = db.exec(select(SchoolItem).where(SchoolItem.school_id == school_id, SchoolItem.kind == "book")).all()
    prior, prior_n = 0.6, 4.0           # global prior (measured ~60% kept at the school with two years of lists)
    by_class: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        if r.session not in by_class[r.class_level]:
            by_class[r.class_level].append(r.session)
    latest_of = {c: max(ss) for c, ss in by_class.items()}
    prev_of = {c: sorted(ss)[-2] for c, ss in by_class.items() if len(ss) > 1}
    latest = [r for r in rows if latest_of.get(r.class_level) == r.session]
    if not prev_of:
        model = KeepModel({}, prior, set(), {})
    else:
        prev = {(r.class_level, r.key): r for r in rows if prev_of.get(r.class_level) == r.session}
        curr = {(r.class_level, r.key) for r in latest}
        kept, total = defaultdict(int), defaultdict(int)
        for (cls, key), r in prev.items():
            total[r.family] += 1
            kept[r.family] += (cls, key) in curr
        by_family = {f: (kept[f] + prior * prior_n) / (total[f] + prior_n) for f in total}
        overall = sum(kept.values()) / max(sum(total.values()), 1)
        survivors = {key for (cls, key) in curr if (cls, key) in prev}
        model = KeepModel(by_family, overall, survivors, {})
    # Trained model (notebooks/01_passiton_models.ipynb) scores each class's current list, if available.
    probs = keep_ml.predict([BookRecord(title=r.title, subject=r.subject, class_level=r.class_level, session=r.session,
                                        publisher=r.publisher, edition_year=r.edition_year) for r in latest])
    if probs:
        model.ml = {r.id: p for r, p in zip(latest, probs)}
        why = keep_ml.explain([BookRecord(title=r.title, subject=r.subject, class_level=r.class_level, session=r.session,
                                          publisher=r.publisher, edition_year=r.edition_year) for r in latest])
        model.why = {r.id: w for r, w in zip(latest, why or [])}
    for r in latest:   # a book that was on last year's list too: the strongest signal, said plainly
        if r.key in model.survivors:
            model.why.setdefault(r.id, []).insert(0, {"text": "Was on last year's list too", "effect": None, "feature": "history"})
    _keep_cache[school_id] = model
    return model


def keep_label(p: float) -> str:
    if p >= 0.75:
        return "very_likely"
    if p >= 0.5:
        return "likely"
    return "at_risk"


# ---------------------------------------------------------------------------
# Demand, supply, price
# ---------------------------------------------------------------------------
def demand_for(item: SchoolItem, school: School, options_in_group: int = 1) -> int:
    if item.kind == "uniform":
        return max(3, round(school.class_size * 6 * 0.12 / 7))   # whole school, spread over 7 sizes
    return max(1, round(school.class_size * HANDDOWN_SHARE / max(options_in_group, 1)))


def suggest_price(new_price: int, condition: str, demand: int, supply: int) -> int:
    base = new_price * CONDITION_FACTOR.get(condition, 0.5)
    ratio = demand / (supply + 1)
    mult = max(0.85, min(1.15, 0.9 + 0.08 * math.log2(ratio + 1)))
    return int(round(base * mult / 100.0) * 100) or 100


def group_sizes(items: list[SchoolItem]) -> dict[str, int]:
    sizes: dict[str, set[str]] = defaultdict(set)
    for i in items:
        if i.option_group:
            sizes[i.option_group].add(i.family)
    return {g: len(f) for g, f in sizes.items()}


def available(db: Session, school_id: int, key: str, class_level: str, size: str = "",
              exclude_seller: int | None = None) -> list[Listing]:
    q = select(Listing).where(Listing.school_id == school_id, Listing.item_key == key,
                              Listing.status == "available", Listing.donate == False)  # noqa: E712
    q = q.where(Listing.class_level == ("ALL" if key.startswith("uniform:") else class_level))
    if size:
        q = q.where(Listing.size == size)
    rows = [r for r in db.exec(q).all() if r.seller_id != exclude_seller]
    return sorted(rows, key=lambda r: (r.price, {"like_new": 0, "good": 1, "fair": 2}.get(r.condition, 3)))


# ---------------------------------------------------------------------------
# Buyer side
# ---------------------------------------------------------------------------
def plan_for(db: Session, child: Child, approval=None) -> dict:
    school = db.get(School, child.school_id)
    all_items = class_items(db, child.school_id, child.next_class)
    items = [i for i in all_items if fits_child(i, child)]
    groups = group_sizes(all_items)
    lines, new_total, relay_total, available_count = [], 0, 0, 0
    for it in items:
        size = child.uniform_size if it.kind == "uniform" else ""
        offers = available(db, child.school_id, it.key, child.next_class, size, exclude_seller=child.parent_id)
        best = offers[0] if offers else None
        if not it.optional:
            new_total += it.new_price
            relay_total += best.price if best else it.new_price
            available_count += bool(best)
        lines.append({
            "item_id": it.id, "key": it.key, "kind": it.kind, "title": it.title, "subject": it.subject,
            "authors": it.authors, "new_price": it.new_price, "price_is_listed": it.price_is_listed,
            "optional": it.optional, "size": size, "offers": len(offers),
            "best": {"listing_id": best.id, "price": best.price, "condition": best.condition} if best else None,
            "approval": approval(it) if approval and it.kind == "book" else None,
        })
    lines.sort(key=lambda l: (l["optional"], l["kind"] != "book", l["best"] is None, l["subject"], l["title"]))
    return {
        "child_id": child.id, "child": child.name, "school": school.name, "class_level": child.next_class,
        "list_session": latest_session_for(db, child.school_id, child.next_class),
        "swap_day": school.swap_day.isoformat() if school.swap_day else None, "swap_venue": school.swap_venue,
        "lines": lines, "required": sum(not l["optional"] for l in lines), "available": available_count,
        "new_total": new_total, "relay_total": relay_total, "savings": new_total - relay_total,
        "groups": groups,
    }


# ---------------------------------------------------------------------------
# Seller side
# ---------------------------------------------------------------------------
def pass_on_for(db: Session, child: Child) -> dict:
    school = db.get(School, child.school_id)
    all_items = class_items(db, child.school_id, child.finished_class)
    items = [i for i in all_items if fits_child(i, child)]
    groups = group_sizes(all_items)
    km = keep_model(db, child.school_id)
    mine = {(l.item_key, l.size): l for l in db.exec(select(Listing).where(Listing.child_id == child.id)).all()}
    lines = []
    for it in items:
        size = child.uniform_size if it.kind == "uniform" else ""
        demand = demand_for(it, school, groups.get(it.option_group, 1))
        supply = len(available(db, child.school_id, it.key, child.finished_class, size))
        p = km.p(it)
        listed = mine.get((it.key, size))
        lines.append({
            "item_id": it.id, "key": it.key, "kind": it.kind, "title": it.title, "subject": it.subject,
            "new_price": it.new_price, "size": size, "optional": it.optional,
            "prices": {c: suggest_price(it.new_price, c, demand, supply) for c in CONDITION_FACTOR},
            "demand": demand, "supply": supply, "keep_p": p, "keep": keep_label(p), "why": km.reasons(it),
            "listing": {"id": listed.id, "condition": listed.condition, "price": listed.price,
                        "donate": listed.donate, "status": listed.status} if listed else None,
        })
    lines.sort(key=lambda l: (l["kind"] != "book", -l["keep_p"], l["subject"], l["title"]))
    sellable = [l for l in lines if l["keep"] != "at_risk"]
    return {
        "child_id": child.id, "child": child.name, "school": school.name, "class_level": child.finished_class,
        "list_session": latest_session_for(db, child.school_id, child.finished_class), "lines": lines,
        "potential": sum(l["prices"]["good"] for l in sellable),
        "families_waiting": max((l["demand"] for l in lines if l["kind"] == "book"), default=0),
        "swap_day": school.swap_day.isoformat() if school.swap_day else None,
    }


# ---------------------------------------------------------------------------
# Impact
# ---------------------------------------------------------------------------
def item_kg(listing: Listing) -> tuple[float, float]:
    """(paper kg, textile kg) for one reused item."""
    if listing.kind == "uniform":
        return 0.0, UNIFORM_KG.get(listing.item_key, 0.4)
    stage = school_stage(listing.class_level)
    return IMPACT_ASSUMPTIONS["kg_paper_per_book"].get(stage, 0.4), 0.0


def impact(db: Session, school_id: int | None = None) -> dict:
    q = select(Listing).where(Listing.status.in_(["collected", "delivered"]))  # type: ignore[attr-defined]
    if school_id:
        q = q.where(Listing.school_id == school_id)
    reused = db.exec(q).all()
    items_new = {i.key: i.new_price for i in db.exec(select(SchoolItem)).all()}
    paper = textile = 0.0
    saved = 0
    books = uniforms = donated = 0
    for l in reused:
        p, t = item_kg(l)
        paper += p
        textile += t
        new_price = items_new.get(l.item_key, 0)
        saved += max(new_price - l.price, 0)
        books += l.kind == "book"
        uniforms += l.kind == "uniform"
        donated += l.status == "delivered"
    books_and_donated = books
    co2 = books_and_donated * IMPACT_ASSUMPTIONS["kg_co2e_per_book"] + textile * IMPACT_ASSUMPTIONS["kg_co2e_per_kg_textile"]
    return {"items_reused": len(reused), "books": books, "uniforms": uniforms, "donated": donated,
            "naira_saved": saved, "paper_kg": round(paper, 1), "textile_kg": round(textile, 1),
            "co2e_kg": round(co2, 1)}


def match_donations(db: Session, school, only_request_ids: set[int] | None = None) -> tuple[int, int]:
    """Match donated books at a school to open public-school requests (same class and subject).
    Returns (books matched, books left unmatched)."""
    from ..models import BookRequest, Listing, SchoolItem
    family_of = {i.key: i.family for i in db.exec(select(SchoolItem).where(SchoolItem.school_id == school.id)).all()}
    pool = [l for l in db.exec(select(Listing).where(Listing.school_id == school.id, Listing.status == "donated",
                                                       Listing.kind == "book")).all() if not l.request_id]
    requests = [r for r in db.exec(select(BookRequest).where(BookRequest.status != "delivered")).all()
                if only_request_ids is None or r.id in only_request_ids]
    matched = 0
    for r in sorted(requests, key=lambda r: -r.pupils):
        need = r.quantity - r.allocated
        for l in [l for l in pool if l.class_level == r.class_level and family_of.get(l.item_key) == r.family][:need]:
            l.request_id = r.id
            pool.remove(l)
            r.allocated += 1
            matched += 1
            db.add(l)
        if r.allocated:
            r.status = "matched"
        db.add(r)
    db.commit()
    return matched, len(pool)


# ---------------------------------------------------------------------------
# Swap Day forecast: how much of each class's list families will be able to supply
# ---------------------------------------------------------------------------
def forecast(db: Session, school: School) -> dict:
    """For each class: copies needed by families moving in, copies on offer now, copies expected by Swap Day, and
    the books most likely to run short. 'Expected' assumes families finishing a class who haven't listed yet will
    list at the same rate as those who already have (a simple extrapolation, stated in the UI)."""
    kids = db.exec(select(Child).where(Child.school_id == school.id)).all()
    listings = db.exec(select(Listing).where(Listing.school_id == school.id, Listing.kind == "book")).all()
    listed_children = {l.child_id for l in listings}
    out = []
    for cls in ["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"]:
        buyers = [k for k in kids if k.next_class == cls]
        finishers = [k for k in kids if k.finished_class == cls]
        books = [i for i in class_items(db, school.id, cls) if i.kind == "book"]
        if not books or not buyers or not finishers:
            continue
        joined = sum(1 for k in finishers if k.id in listed_children)
        growth = len(finishers) / joined if joined else 1.0
        rows, needed, now, expected = [], 0, 0, 0
        groups = group_sizes(books)
        for it in books:
            need = sum(1 for k in buyers if fits_child(it, k))
            if not need:
                continue
            offered = [l for l in listings if l.item_key == it.key and l.class_level == cls and not l.donate]
            have = sum(1 for l in offered if l.status == "available") + sum(1 for l in offered if l.status != "available")
            exp = min(need, round(have * growth))
            needed += need
            now += min(need, have)
            expected += exp
            rows.append({"title": it.title, "subject": it.subject, "needed": need, "now": min(need, have),
                         "expected": exp, "short": need - exp, "new_price": it.new_price})
        if not needed:
            continue
        rows.sort(key=lambda r: -r["short"] * r["new_price"])
        out.append({"class_level": cls, "families": len(buyers), "needed": needed, "now": now, "expected": expected,
                    "coverage_now": round(now / needed, 2), "coverage_expected": round(expected / needed, 2),
                    "growth": round(growth, 2), "short_books": rows[:5],
                    "naira_saved_expected": round(sum(r["expected"] * r["new_price"] * 0.5 for r in rows))})
    return {"classes": out}
