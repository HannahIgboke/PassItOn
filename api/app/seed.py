"""Load schools and their class lists from data/processed/school_lists.json, add uniform lists, and (optionally)
seed clearly-labelled demo families so the dashboards aren't empty.

Real data: school book lists published online (two sessions for The International School, University of Ibadan;
one for DSC Technical High School). Demo data: families, listings, orders and public-school requests, all flagged
`is_demo`.
"""
from __future__ import annotations

import json
import random
import re
from datetime import date, timedelta

from sqlmodel import Session, select

from .config import DATA_DIR, PRICE_ASSUMPTIONS_NGN, UNIFORM_SIZES, UNIFORM_TEMPLATE, settings
from .models import (BookRequest, Child, Listing, ListItem, Order, School, SchoolItem, User)
from .normalize import NON_TEXTBOOK, book_number, normalize_title, parse_class_levels, school_stage, subject_family
from .services.matcher import title_similarity
from .normalize import core_title
from .services.relay import option_group

LISTS = DATA_DIR / "processed" / "school_lists.json"

# Keyed by the school named on the real list in school_lists.json. The demo shows the first list under a made-up
# school, Goodness and Mercy Secondary School, Kaduna; its book lists are two years of real lists from a Nigerian secondary school (see README).
SCHOOLS = {
    "The International School, University of Ibadan": dict(
        name="Goodness and Mercy Secondary School", slug="goodness-and-mercy-secondary", short_name="Goodness and Mercy Secondary School",
        city="Kaduna", state="Kaduna State", kind="private", colour="#1e4d3a", class_size=45,
        motto="Knowledge, service and grace", founded_year=1998, principal="Mrs Grace Audu", pupils=540,
        bio=("A private, co-educational secondary school (JSS 1 to SS 3) in Barnawa, Kaduna South, started in 1998 by "
             "a group of parents and teachers. About 540 pupils in three arms per class. Its PTA runs a book bank and "
             "an annual Swap Day, and partners with public schools in Kaduna South to pass on books nobody buys."),
        is_demo=True),
    "DSC Technical High School, Steel Town I": dict(
        slug="dsc-technical", short_name="DSC Technical", city="Ovwian-Aladja", state="Delta", kind="",
        colour="#b5761a", class_size=50,
        bio="A technical secondary school in Delta State. Its book list on PassItOn is the real 2025/26 list."),
}


def item_key(title: str) -> str:
    t = re.sub(r"\b(?:jss?|sss?|basic|pry|grade)\s*\d\b|\(.*?\)", " ", title, flags=re.I)
    return normalize_title(t)[:120]


def classes_for(item: ListItem) -> list[str]:
    classes = parse_class_levels(item.title) or parse_class_levels(item.class_text)
    n = book_number(item.title)
    if n and len(classes) > 1:
        prefix = classes[0].rstrip("0123456789")
        if all(c.startswith(prefix) for c in classes) and f"{prefix}{n}" in classes:
            classes = [f"{prefix}{n}"]
    return classes


def _clean_title(t: str) -> str:
    t = re.sub(r"\s+", " ", t).strip(" -–.;,")
    t = re.sub(r"^(?:\(?[a-h][.)]|\d{1,2}[.)])\s+", "", t, flags=re.I)      # "a. Ilu Alagbara", "3) ..."
    if t.isupper():
        t = t.title()
    return t[0].upper() + t[1:] if t else t


def load_schools(db: Session) -> None:
    if db.exec(select(School)).first():
        return
    lists = json.loads(LISTS.read_text(encoding="utf-8"))
    priced = priced_titles()
    first_sat_sept = date(2027, 9, 1) + timedelta(days=(5 - date(2027, 9, 1).weekday()) % 7)

    for name, meta in SCHOOLS.items():
        meta = dict(meta)
        school = School(name=meta.pop("name", name), invite_code=meta["slug"].upper().replace("-", "")[:8], **meta)
        school.swap_day = first_sat_sept + timedelta(days=7)
        school.swap_venue = "School hall, 9am to 1pm"
        db.add(school)
        db.commit()
        db.refresh(school)
        for l in (x for x in lists if x["school"] == name):
            add_list_items(db, school, l["session"], [ListItem(**raw) for raw in l["items"]], priced)
        for slug, title, price, _kg in UNIFORM_TEMPLATE:
            db.add(SchoolItem(school_id=school.id, session="all", class_level="ALL", kind="uniform",
                              key=f"uniform:{slug}", title=title, subject="Uniform", family="uniform", new_price=price))
        db.commit()


def priced_titles(db: Session | None = None) -> list[tuple[str, int | None, int]]:
    """(core title, book number, price) for every price printed on any school's list."""
    lists = json.loads(LISTS.read_text(encoding="utf-8")) if LISTS.exists() else []
    return [(core_title(i["title"]), book_number(i["title"]), i["price_ngn"]) for l in lists for i in l["items"]
            if i.get("price_ngn") and i["price_ngn"] < 15_000]


def add_list_items(db: Session, school: School, session: str, items: list[ListItem],
                   priced: list[tuple[str, int | None, int]] | None = None) -> int:
    """Store one session's book list for a school: one SchoolItem per (class, book). Returns rows added."""
    priced = priced if priced is not None else priced_titles()
    existing = {(r.class_level, r.key) for r in db.exec(select(SchoolItem).where(
        SchoolItem.school_id == school.id, SchoolItem.session == session)).all()}
    added = 0
    for it in items:
        if NON_TEXTBOOK.search(it.title) or NON_TEXTBOOK.search(it.subject) or len(it.title) < 6:
            continue
        fam = subject_family(it.subject) or subject_family(it.title)
        for cls in classes_for(it):
            key = item_key(it.title)
            if (cls, key) in existing or not key:
                continue
            existing.add((cls, key))
            price, listed = it.price_ngn, bool(it.price_ngn)
            if not price:   # price printed for the same title on another school's list?
                ct, bn = core_title(it.title), book_number(it.title)
                price = next((p for t, b, p in priced if (bn is None or b == bn) and title_similarity(ct, t) >= 90), None)
            price = price or PRICE_ASSUMPTIONS_NGN.get(school_stage(cls), PRICE_ASSUMPTIONS_NGN["default"])
            db.add(SchoolItem(
                school_id=school.id, session=session, class_level=cls, kind="book", key=key,
                title=_clean_title(it.title), subject=it.subject.title() if it.subject.isupper() else it.subject,
                family=fam, authors=it.authors, publisher=it.publisher, edition_year=it.edition_year,
                new_price=int(price), price_is_listed=listed,
                optional=it.is_supplementary or fam == "literature" and "reading" in it.class_text.lower(),
                option_group=option_group(fam, cls)))
            added += 1
    db.commit()
    return added


# ---------------------------------------------------------------------------
# Demo families
# ---------------------------------------------------------------------------
FIRST = ["Adaeze", "Tunde", "Chioma", "Ibrahim", "Funmi", "Emeka", "Halima", "Segun", "Ngozi", "Bola", "Musa",
         "Kemi", "Uche", "Yetunde", "Aisha", "Femi", "Ifeoma", "Sani", "Bisi", "Obinna", "Zainab", "Tola", "Nkechi"]
LAST = ["Adebayo", "Okeke", "Bello", "Okafor", "Adeyemi", "Musa", "Eze", "Ogunleye", "Nwosu", "Abubakar",
        "Olawale", "Chukwu", "Afolabi", "Danjuma", "Oladipo", "Obi", "Salami", "Ibe"]
NEXT = {"JSS1": "JSS2", "JSS2": "JSS3", "JSS3": "SS1", "SS1": "SS2", "SS2": "SS3"}


def _phone(n: int) -> str:
    return f"0809{n:07d}"


def seed_demo(db: Session) -> None:
    if not settings.seed_demo or db.exec(select(User).where(User.is_demo == True)).first():  # noqa: E712
        return
    rng = random.Random(7)
    from .services.relay import class_items, demand_for, suggest_price

    schools = db.exec(select(School)).all()
    isi = next(s for s in schools if s.slug == "goodness-and-mercy-secondary")

    # Ready-made accounts for the demo (log in with these numbers; the code shows on screen in dev mode)
    mum = User(phone="08010000001", name="Mrs Folake Adebayo", role="parent", school_id=isi.id, area="Barnawa, Kaduna", is_demo=True)
    pta = User(phone="08010000002", name="Alhaji Ibrahim Bello (PTA chair)", role="school_admin", school_id=isi.id, is_demo=True)
    head = User(phone="08010000003", name="Mrs Halima Musa", role="receiver", area="Kaduna South, Kaduna", is_demo=True)
    db.add_all([mum, pta, head])
    db.commit()
    for u in (mum, pta, head):
        db.refresh(u)
    db.add_all([
        Child(parent_id=mum.id, name="Tolu", school_id=isi.id, finished_class="JSS1", next_class="JSS2",
              language="yoruba", religion="crs", uniform_size="Age 11-12"),
        Child(parent_id=mum.id, name="Kemi", school_id=isi.id, finished_class="SS1", next_class="SS2",
              language="yoruba", religion="crs", stream="science", uniform_size="Age 15-16"),
    ])

    # Other families at each school, passing on what their children just finished
    pid = 1
    for school in schools:
        n_families = 120 if school.id == isi.id else 70
        for _ in range(n_families):
            u = User(phone=_phone(pid), name=f"{rng.choice(FIRST)} {rng.choice(LAST)}", role="parent",
                     school_id=school.id, is_demo=True)
            pid += 1
            db.add(u)
            db.commit()
            db.refresh(u)
            finished = rng.choice(list(NEXT))
            child = Child(parent_id=u.id, name=rng.choice(FIRST), school_id=school.id, finished_class=finished,
                          next_class=NEXT[finished], language=rng.choice(["hausa", "hausa", "yoruba", "igbo"]),
                          religion=rng.choice(["crs", "irs", "irs"]),
                          stream=rng.choice(["science", "arts", "commercial"]) if finished.startswith("SS") else "",
                          uniform_size=rng.choice(UNIFORM_SIZES[1:5]))
            db.add(child)
            db.commit()
            db.refresh(child)
            for it in class_items(db, school.id, finished, child):
                if it.optional or rng.random() > (0.22 if it.kind == "book" else 0.3):
                    continue
                cond = rng.choices(["like_new", "good", "fair"], [2, 5, 3])[0]
                donate = rng.random() < (0.35 if it.kind == "book" else 0.1)
                price = 0 if donate else suggest_price(it.new_price, cond, demand_for(it, school), 2)
                db.add(Listing(seller_id=u.id, child_id=child.id, school_id=school.id, item_key=it.key, kind=it.kind,
                               title=it.title, class_level="ALL" if it.kind == "uniform" else finished,
                               size=child.uniform_size if it.kind == "uniform" else "", condition=cond, price=price,
                               donate=donate, status="donated" if donate else "available"))
        db.commit()

    # Some items already bought and collected (last season's pilot), so impact isn't zero
    avail = db.exec(select(Listing).where(Listing.status == "available")).all()
    rng.shuffle(avail)
    buyers = db.exec(select(User).where(User.role == "parent", User.is_demo == True)).all()  # noqa: E712
    items_by_key = {(i.school_id, i.key): i for i in db.exec(select(SchoolItem)).all()}
    for chunk_start in range(0, int(len(avail) * 0.3), 4):
        chunk = avail[chunk_start:chunk_start + 4]
        if not chunk:
            break
        buyer = rng.choice(buyers)
        total = sum(l.price for l in chunk)
        new_value = sum(items_by_key.get((l.school_id, l.item_key)).new_price for l in chunk if items_by_key.get((l.school_id, l.item_key)))
        o = Order(buyer_id=buyer.id, school_id=chunk[0].school_id, items_total=total, fee=settings.service_fee_per_item * len(chunk),
                  new_value=new_value, pickup_code=f"{rng.randint(100000, 999999)}", status="collected")
        db.add(o)
        db.commit()
        db.refresh(o)
        for l in chunk:
            l.status, l.order_id = "collected", o.id
            db.add(l)
    db.commit()

    # Public schools asking for books
    requests = [
        ("Government Secondary School, Kakuri (demo)", "Kaduna South", "Kaduna", "JSS1", "Mathematics", 40, 112),
        ("Government Secondary School, Kakuri (demo)", "Kaduna South", "Kaduna", "JSS1", "English Language", 40, 112),
        ("Community Secondary School, Television (demo)", "Kaduna South", "Kaduna", "JSS2", "Intermediate Science", 35, 96),
        ("Community Secondary School, Television (demo)", "Kaduna South", "Kaduna", "SS1", "Mathematics", 30, 80),
        ("Ovwian Grammar School (demo)", "Udu", "Delta", "JSS3", "English Language", 30, 90),
    ]
    for sname, lga, state, cls, subj, qty, pupils in requests:
        db.add(BookRequest(requester_id=head.id, school_name=sname, lga=lga, state=state, class_level=cls, subject=subj,
                           family=subject_family(subj), quantity=qty, pupils=pupils))
    db.commit()
    # Last term's donations from the demo school already reached one public school (so its partner list isn't empty)
    from .models import BookRequest as _BR
    firsts = db.exec(select(_BR).order_by(_BR.id)).all()[:2]
    if firsts:
        from .services.relay import match_donations
        match_donations(db, isi, {r.id for r in firsts})
