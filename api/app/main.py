"""PassItOn API: parents, school/PTA admins, public-school receivers and the public impact page."""
from __future__ import annotations

import json
import logging
import random
import re
import secrets
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlmodel import Session, func, select

from .config import (ROOT_DIR, FEE_SPLIT_NGN, IMPACT_ASSUMPTIONS, IMPACT_SOURCES, LAUNCH_TARGET_FAMILIES, PROJECTION_BASIS,
                     UNIFORM_SIZES, UNIFORM_TEMPLATE, settings)
from .db import engine, get_session, init_db, reset_if_old_demo
from .models import (AuthToken, BookRequest, Child, Listing, ListItem, LoginCode, Order, School, SchoolItem, User)
from .normalize import subject_family
from .seed import add_list_items, load_schools, seed_demo
from .services import assistant, catalogue, gemini, listcheck, parser, relay
from .services.extract import guess_mime

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("passiton")
CLASSES = ["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"]


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if reset_if_old_demo():
        log.warning("Old demo data found (an older demo school); the demo database was rebuilt for Goodness and Mercy Secondary School.")
    with Session(engine) as s:
        catalogue.load_catalogue(s)
        catalogue.get_index(s, refresh=True)
        load_schools(s)
        seed_demo(s)
    yield


app = FastAPI(title="PassItOn API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])


# ---------------------------------------------------------------------------
# Auth: phone number + one-time code
# ---------------------------------------------------------------------------
def normalise_phone(raw: str) -> str:
    d = re.sub(r"\D", "", raw)
    if d.startswith("234"):
        d = "0" + d[3:]
    if len(d) != 11 or not d.startswith("0"):
        raise HTTPException(400, "Enter an 11-digit Nigerian phone number, e.g. 0803 123 4567.")
    return d


def current_user(authorization: str = Header(default=""), db: Session = Depends(get_session)) -> User:
    token = authorization.removeprefix("Bearer ").strip()
    row = db.get(AuthToken, token) if token else None
    user = db.get(User, row.user_id) if row else None
    if not user:
        raise HTTPException(401, "Please sign in again.")
    return user


def optional_user(authorization: str = Header(default=""), db: Session = Depends(get_session)) -> User | None:
    token = authorization.removeprefix("Bearer ").strip()
    row = db.get(AuthToken, token) if token else None
    return db.get(User, row.user_id) if row else None


class PhoneIn(BaseModel):
    phone: str


class VerifyIn(BaseModel):
    phone: str
    code: str
    name: str = ""
    role: str = "parent"


@app.post("/api/auth/start")
def auth_start(body: PhoneIn, db: Session = Depends(get_session)):
    phone = normalise_phone(body.phone)
    code = f"{secrets.randbelow(900000) + 100000}"
    db.merge(LoginCode(phone=phone, code=code, expires_at=datetime.now(timezone.utc) + timedelta(minutes=10)))
    db.commit()
    existing = db.exec(select(User).where(User.phone == phone)).first()
    # In production the code goes out by SMS/WhatsApp; in dev mode we return it so the demo works offline.
    return {"sent": True, "is_new": existing is None, "dev_code": code if settings.otp_dev_mode else None}


@app.post("/api/auth/verify")
def auth_verify(body: VerifyIn, db: Session = Depends(get_session)):
    phone = normalise_phone(body.phone)
    lc = db.get(LoginCode, phone)
    expires = lc.expires_at.replace(tzinfo=timezone.utc) if lc and lc.expires_at.tzinfo is None else (lc.expires_at if lc else None)
    if not lc or lc.code != body.code.strip() or expires < datetime.now(timezone.utc):
        raise HTTPException(400, "That code is wrong or has expired. Request a new one.")
    user = db.exec(select(User).where(User.phone == phone)).first()
    if not user:
        if not body.name.strip():
            raise HTTPException(400, "Tell us your name.")
        if body.role not in ("parent", "school_admin", "receiver"):
            raise HTTPException(400, "Unknown role.")
        user = User(phone=phone, name=body.name.strip(), role=body.role)
        db.add(user)
        db.commit()
        db.refresh(user)
    db.delete(lc)
    token = secrets.token_urlsafe(32)
    db.add(AuthToken(token=token, user_id=user.id))
    db.commit()
    return {"token": token, "user": me_payload(user, db)}


def wallet(user: User, db: Session) -> dict:
    mine = db.exec(select(Listing).where(Listing.seller_id == user.id)).all()
    return {"earned": sum(l.price for l in mine if l.status == "collected"),
            "pending": sum(l.price for l in mine if l.status == "reserved"),
            "listed": sum(1 for l in mine if l.status == "available"),
            "donated": sum(1 for l in mine if l.donate)}


def me_payload(user: User, db: Session) -> dict:
    school = db.get(School, user.school_id) if user.school_id else None
    kids = db.exec(select(Child).where(Child.parent_id == user.id)).all()
    return {"id": user.id, "name": user.name, "phone": user.phone, "role": user.role, "area": user.area,
            "school": school_payload(school, db) if school else None,
            "children": [child_payload(c, db) for c in kids], "wallet": wallet(user, db), "is_demo": user.is_demo}


@app.get("/api/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_session)):
    return me_payload(user, db)


# ---------------------------------------------------------------------------
# Schools (public)
# ---------------------------------------------------------------------------
def school_families(db: Session, school_id: int) -> int:
    """Families at a school on PassItOn: parents with a child there, plus anyone who has listed or bought."""
    parents = {c.parent_id for c in db.exec(select(Child).where(Child.school_id == school_id)).all()}
    sellers = {l.seller_id for l in db.exec(select(Listing).where(Listing.school_id == school_id)).all()}
    buyers = {o.buyer_id for o in db.exec(select(Order).where(Order.school_id == school_id)).all()}
    return len(parents | sellers | buyers)


def school_payload(s: School, db: Session | None = None) -> dict:
    out = {"id": s.id, "slug": s.slug, "name": s.name, "short_name": s.short_name or s.name, "city": s.city,
           "state": s.state, "colour": s.colour, "motto": s.motto, "status": s.status or "live",
           "swap_day": s.swap_day.isoformat() if s.swap_day else None, "swap_venue": s.swap_venue,
           "launch_target": LAUNCH_TARGET_FAMILIES, "bio": s.bio, "founded_year": s.founded_year,
           "pupils": s.pupils, "is_demo": s.is_demo}
    if db is not None:
        out["families"] = school_families(db, s.id)
    return out


@app.get("/api/schools")
def schools(q: str = "", db: Session = Depends(get_session)):
    rows = db.exec(select(School)).all()
    return [school_payload(s, db) for s in rows if q.lower() in (s.name + " " + s.city + " " + s.state).lower()]


@app.get("/api/schools/{slug}/profile")
def school_profile(slug: str, db: Session = Depends(get_session)):
    """Public page for a school: who runs it, its classes and families, and the public schools it supplies."""
    s = db.exec(select(School).where(School.slug == slug)).first()
    if not s:
        raise HTTPException(404, "School not found.")
    kids = db.exec(select(Child).where(Child.school_id == s.id)).all()
    passing: dict[str, set[int]] = {}
    getting: dict[str, set[int]] = {}
    for k in kids:
        passing.setdefault(k.finished_class, set()).add(k.parent_id)
        getting.setdefault(k.next_class, set()).add(k.parent_id)
    admins = db.exec(select(User).where(User.school_id == s.id, User.role == "school_admin")).all()
    donated = db.exec(select(Listing).where(Listing.school_id == s.id, Listing.request_id.is_not(None))).all()  # type: ignore[union-attr]
    partners: dict[int, dict] = {}
    for l in donated:
        r = db.get(BookRequest, l.request_id)
        if r:
            p = partners.setdefault(r.id, {"school": r.school_name, "lga": r.lga, "state": r.state, "books": 0})
            p["books"] += 1
    merged: dict[str, dict] = {}
    for p in partners.values():
        m = merged.setdefault(p["school"], {**p, "books": 0})
        m["books"] += p["books"]
    lists = db.exec(select(SchoolItem).where(SchoolItem.school_id == s.id, SchoolItem.kind == "book")).all()
    return {
        "school": school_payload(s, db),
        "principal": s.principal,
        "pta": [a.name.replace(" (PTA chair)", "") for a in admins],
        "classes": [{"class_level": c, "families": len(passing.get(c, set()) | getting.get(c, set())),
                     "passing_on": len(passing.get(c, set())), "getting": len(getting.get(c, set()))}
                    for c in ["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"]],
        "partners": sorted(merged.values(), key=lambda p: -p["books"]),
        "books_on_lists": len({i.key for i in lists}),
        "impact": relay.impact(db, s.id),
    }


SCHOOL_COLOURS = ["#3567d6", "#2f8f5b", "#c2557a", "#7a5bd1", "#d98a1f", "#2a8a9c"]


class NewSchoolIn(BaseModel):
    name: str
    city: str = ""
    state: str = ""
    session: str
    items: list[ListItem]


@app.post("/api/schools")
def start_school(body: NewSchoolIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """A parent (or PTA member) whose school isn't on PassItOn adds it by uploading the school's book list."""
    name = " ".join(body.name.split())
    if len(name) < 4:
        raise HTTPException(400, "Write the school's full name.")
    if not re.fullmatch(r"20\d\d/20\d\d", body.session.strip()):
        raise HTTPException(400, "Write the session like 2027/2028.")
    if not body.items:
        raise HTTPException(400, "There are no books to save.")
    slug_base = re.sub(r"[^a-z0-9]+", "-", f"{name} {body.city}".lower()).strip("-")[:48] or "school"
    slug, n = slug_base, 2
    while db.exec(select(School).where(School.slug == slug)).first():
        slug, n = f"{slug_base}-{n}", n + 1
    dup = db.exec(select(School).where(func.lower(School.name) == name.lower())).first()
    if dup:
        raise HTTPException(409, f"{dup.name} is already on PassItOn. Choose it from the list.")
    words = [w for w in re.split(r"\W+", name) if w and w.lower() not in {"the", "of", "and", "school", "college", "academy"}]
    s = School(slug=slug, name=name, short_name=" ".join(words[:2]) or name[:20], city=body.city.strip(),
               state=body.state.strip(), status="starting", founded_by=user.id,
               colour=SCHOOL_COLOURS[len(db.exec(select(School)).all()) % len(SCHOOL_COLOURS)],
               invite_code=secrets.token_hex(3).upper(), swap_venue="School hall")
    db.add(s)
    db.commit()
    db.refresh(s)
    added = add_list_items(db, s, body.session.strip(), body.items)
    for slug_u, title, price, _kg in UNIFORM_TEMPLATE:
        db.add(SchoolItem(school_id=s.id, session="all", class_level="ALL", kind="uniform",
                          key=f"uniform:{slug_u}", title=title, subject="Uniform", family="uniform", new_price=price))
    if user.role == "school_admin" and not user.school_id:
        user.school_id = s.id
        db.add(user)
    db.commit()
    if not added:
        raise HTTPException(422, "None of those lines looked like secondary-school books (JSS1 to SS3).")
    return {"school": school_payload(s, db), "added": added}


class CheckIn(BaseModel):
    items: list[ListItem]
    session: str = ""


@app.post("/api/lists/check")
def check_list(body: CheckIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """AI list check before publishing: approved-list status, changes from the current list, cost, and reuse."""
    school = db.get(School, user.school_id) if user.role == "school_admin" and user.school_id else None
    return listcheck.check(db, body.items, body.session or "2027/2028", school)


@app.post("/api/lists/read")
async def read_list(file: UploadFile = File(...), user: User = Depends(current_user)):
    """AI reads a school's book list (photo, PDF or Word). Any signed-in user: parents use it to add their school."""
    data = await file.read()
    if len(data) > 15_000_000:
        raise HTTPException(413, "That file is over 15 MB. Try a smaller photo.")
    try:
        return parser.parse_upload(data, guess_mime(file.filename or "", file.content_type))
    except gemini.AIUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/api/schools/{slug}/options")
def school_options(slug: str, db: Session = Depends(get_session)):
    s = db.exec(select(School).where(School.slug == slug)).first()
    if not s:
        raise HTTPException(404, "School not found")
    items = db.exec(select(SchoolItem).where(SchoolItem.school_id == s.id, SchoolItem.kind == "book")).all()
    langs = sorted({i.family for i in items if i.option_group == "language"})
    rels = sorted({i.family for i in items if i.option_group == "religion"})
    classes = [c for c in CLASSES if any(i.class_level == c for i in items)]
    return {"school": school_payload(s), "classes": classes, "languages": langs, "religions": rels,
            "streams": ["science", "commercial", "arts"], "sizes": UNIFORM_SIZES}


# ---------------------------------------------------------------------------
# Parents: children, plan (get), pass on (give), orders
# ---------------------------------------------------------------------------
def child_payload(c: Child, db: Session) -> dict:
    school = db.get(School, c.school_id)
    return {"id": c.id, "name": c.name, "finished_class": c.finished_class, "next_class": c.next_class,
            "language": c.language, "religion": c.religion, "stream": c.stream, "uniform_size": c.uniform_size,
            "school": school_payload(school, db)}


class ChildIn(BaseModel):
    name: str
    school_id: int
    next_class: str
    language: str = ""
    religion: str = ""
    stream: str = ""
    uniform_size: str = ""


def _owned_child(child_id: int, user: User, db: Session) -> Child:
    c = db.get(Child, child_id)
    if not c or c.parent_id != user.id:
        raise HTTPException(404, "Child not found")
    return c


@app.post("/api/children")
def add_child(body: ChildIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    if body.next_class not in CLASSES[1:] and body.next_class != "JSS1":
        raise HTTPException(400, "Choose the class your child is going into.")
    idx = CLASSES.index(body.next_class)
    c = Child(parent_id=user.id, name=body.name.strip() or "My child", school_id=body.school_id,
              next_class=body.next_class, finished_class=CLASSES[idx - 1] if idx else "",
              language=body.language, religion=body.religion, stream=body.stream if body.next_class.startswith("SS") else "",
              uniform_size=body.uniform_size)
    db.add(c)
    if not user.school_id:
        user.school_id = body.school_id
        db.add(user)
    db.commit()
    db.refresh(c)
    return child_payload(c, db)


@app.delete("/api/children/{child_id}")
def delete_child(child_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    db.delete(_owned_child(child_id, user, db))
    db.commit()
    return {"ok": True}


def approval_fn(db: Session):
    idx = catalogue.get_index(db)

    def check(item: SchoolItem):
        if item.class_level not in settings.ranked_classes:
            return None
        r = idx.match(ListItem(title=item.title, subject=item.subject, authors=item.authors,
                               publisher=item.publisher, class_text=item.class_level))
        return r.status if r.status in ("approved", "not_approved") else None
    return check


@app.get("/api/children/{child_id}/plan")
def child_plan(child_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    return relay.plan_for(db, _owned_child(child_id, user, db), approval_fn(db))


@app.get("/api/children/{child_id}/pass-on")
def child_pass_on(child_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    c = _owned_child(child_id, user, db)
    if not c.finished_class:
        return {"child_id": c.id, "child": c.name, "lines": [], "potential": 0, "families_waiting": 0,
                "class_level": "", "note": "Your child is starting JSS 1, so there's nothing to pass on yet."}
    return relay.pass_on_for(db, c)


class PassOnItem(BaseModel):
    item_id: int
    condition: str = "good"
    price: int | None = None
    donate: bool = False


class PassOnIn(BaseModel):
    items: list[PassOnItem]


@app.post("/api/children/{child_id}/pass-on")
def save_pass_on(child_id: int, body: PassOnIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    c = _owned_child(child_id, user, db)
    plan = {l["item_id"]: l for l in relay.pass_on_for(db, c)["lines"]}
    saved = []
    for p in body.items:
        line = plan.get(p.item_id)
        if not line:
            continue
        if p.condition not in ("like_new", "good", "fair"):
            raise HTTPException(400, "Unknown condition.")
        existing = db.exec(select(Listing).where(Listing.child_id == c.id, Listing.item_key == line["key"],
                                                 Listing.size == line["size"])).first()
        if existing and existing.status not in ("available", "donated"):
            continue  # already reserved or handed over
        price = 0 if p.donate else max(100, min(p.price or line["prices"][p.condition], line["new_price"]))
        row = existing or Listing(seller_id=user.id, child_id=c.id, school_id=c.school_id, item_key=line["key"],
                                  kind=line["kind"], title=line["title"],
                                  class_level="ALL" if line["kind"] == "uniform" else c.finished_class, size=line["size"])
        row.condition, row.price, row.donate = p.condition, price, p.donate
        row.status = "donated" if p.donate else "available"
        db.add(row)
        saved.append(row)
    db.commit()
    return {"saved": len(saved), "for_sale": sum(not r.donate for r in saved), "donated": sum(r.donate for r in saved),
            "value": sum(r.price for r in saved)}


@app.delete("/api/listings/{listing_id}")
def withdraw(listing_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    l = db.get(Listing, listing_id)
    if not l or l.seller_id != user.id:
        raise HTTPException(404, "Not found")
    if l.status not in ("available", "donated") or l.request_id:
        raise HTTPException(400, "This item is already reserved or on its way, so it can't be withdrawn.")
    db.delete(l)
    db.commit()
    return {"ok": True}


@app.get("/api/listings/mine")
def my_listings(user: User = Depends(current_user), db: Session = Depends(get_session)):
    rows = db.exec(select(Listing).where(Listing.seller_id == user.id).order_by(Listing.status)).all()
    return [r.model_dump() for r in rows]


class OrderIn(BaseModel):
    child_id: int
    listing_ids: list[int]


@app.post("/api/orders")
def create_order(body: OrderIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    c = _owned_child(body.child_id, user, db)
    rows = [db.get(Listing, i) for i in body.listing_ids]
    rows = [r for r in rows if r and r.status == "available" and not r.donate and r.seller_id != user.id]
    if not rows:
        raise HTTPException(409, "Those items were just taken by another parent. Refresh to see what's left.")
    items = {i.key: i.new_price for i in db.exec(select(SchoolItem).where(SchoolItem.school_id == c.school_id)).all()}
    order = Order(buyer_id=user.id, child_id=c.id, school_id=c.school_id, items_total=sum(r.price for r in rows),
                  fee=settings.service_fee_per_item * len(rows), new_value=sum(items.get(r.item_key, 0) for r in rows),
                  pickup_code=f"{random.SystemRandom().randint(100000, 999999)}")
    db.add(order)
    db.commit()
    db.refresh(order)
    for r in rows:
        r.status, r.order_id = "reserved", order.id
        db.add(r)
    db.commit()
    return order_payload(order, db)


def order_payload(o: Order, db: Session) -> dict:
    rows = db.exec(select(Listing).where(Listing.order_id == o.id)).all()
    school = db.get(School, o.school_id)
    child = db.get(Child, o.child_id) if o.child_id else None
    buyer = db.get(User, o.buyer_id)
    return {
        "id": o.id, "pickup_code": o.pickup_code, "status": o.status, "items_total": o.items_total, "fee": o.fee,
        "new_value": o.new_value, "saved": o.new_value - o.items_total, "created_at": o.created_at.isoformat(),
        "child": child.name if child else "", "class_level": child.next_class if child else "",
        "buyer": buyer.name if buyer else "", "school": school_payload(school),
        "items": [{"id": r.id, "item_key": r.item_key, "title": r.title, "kind": r.kind, "condition": r.condition, "price": r.price,
                   "size": r.size, "seller": (db.get(User, r.seller_id).name.split(" ")[0])} for r in rows],
    }


@app.get("/api/orders/mine")
def my_orders(user: User = Depends(current_user), db: Session = Depends(get_session)):
    rows = db.exec(select(Order).where(Order.buyer_id == user.id).order_by(Order.created_at.desc())).all()
    return [order_payload(o, db) for o in rows]


# ---------------------------------------------------------------------------
# School / PTA admin
# ---------------------------------------------------------------------------
def admin_school(user: User, db: Session) -> School:
    if user.role != "school_admin" or not user.school_id:
        raise HTTPException(403, "This page is for school and PTA admins.")
    return db.get(School, user.school_id)


class AdminJoinIn(BaseModel):
    school_id: int


@app.post("/api/admin/join")
def admin_join(body: AdminJoinIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    if user.role != "school_admin":
        raise HTTPException(403, "Only school or PTA admins can manage a school.")
    if not db.get(School, body.school_id):
        raise HTTPException(404, "School not found")
    user.school_id = body.school_id
    db.add(user)
    db.commit()
    return me_payload(user, db)


@app.get("/api/admin/overview")
def admin_overview(user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = admin_school(user, db)
    listings = db.exec(select(Listing).where(Listing.school_id == s.id)).all()
    orders = db.exec(select(Order).where(Order.school_id == s.id)).all()
    families = {l.seller_id for l in listings} | {o.buyer_id for o in orders}
    per_class = []
    for cls in CLASSES:
        ls = [l for l in listings if l.class_level == cls]
        per_class.append({"class_level": cls, "listed": len(ls),
                          "reserved": sum(l.status in ("reserved", "collected") for l in ls),
                          "donated": sum(l.donate for l in ls)})
    pending = [o for o in orders if o.status == "paid"]
    items_sold = sum(len(db.exec(select(Listing).where(Listing.order_id == o.id)).all()) for o in orders)
    return {
        "school": school_payload(s, db), "invite_code": s.invite_code, "families": school_families(db, s.id),
        "funds": fund_totals(items_sold),
        "listed": len(listings), "available": sum(l.status == "available" for l in listings),
        "reserved": sum(l.status == "reserved" for l in listings),
        "collected": sum(l.status == "collected" for l in listings),
        "donations_waiting": sum(l.status == "donated" and not l.request_id for l in listings),
        "orders_to_collect": len(pending), "per_class": per_class, "impact": relay.impact(db, s.id),
        "recent": [order_payload(o, db) for o in sorted(pending, key=lambda o: o.created_at, reverse=True)[:5]],
    }


class SwapDayIn(BaseModel):
    swap_day: date
    swap_venue: str = ""


@app.put("/api/admin/swap-day")
def set_swap_day(body: SwapDayIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = admin_school(user, db)
    s.swap_day, s.swap_venue = body.swap_day, body.swap_venue.strip() or s.swap_venue
    db.add(s)
    db.commit()
    return school_payload(s)


class CodeIn(BaseModel):
    code: str


@app.post("/api/admin/checkin")
def checkin_lookup(body: CodeIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = admin_school(user, db)
    o = db.exec(select(Order).where(Order.pickup_code == re.sub(r"\D", "", body.code), Order.school_id == s.id)).first()
    if not o:
        raise HTTPException(404, "No reservation with that code at this school. Check the number on the parent's ticket.")
    return order_payload(o, db)


@app.post("/api/admin/checkin/{order_id}/confirm")
def checkin_confirm(order_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = admin_school(user, db)
    o = db.get(Order, order_id)
    if not o or o.school_id != s.id:
        raise HTTPException(404, "Reservation not found")
    if o.status == "collected":
        raise HTTPException(409, "These items were already handed over.")
    o.status, o.collected_at = "collected", datetime.now(timezone.utc)
    for l in db.exec(select(Listing).where(Listing.order_id == o.id)).all():
        l.status = "collected"   # seller is paid out now
        db.add(l)
    db.add(o)
    db.commit()
    return order_payload(o, db)


@app.post("/api/admin/send-donations")
def send_donations(user: User = Depends(current_user), db: Session = Depends(get_session)):
    """Match donated books at this school to open public-school requests (same class and subject)."""
    s = admin_school(user, db)
    matched, pool = relay.match_donations(db, s)
    return {"matched": matched, "left_in_pool": pool}


@app.post("/api/admin/lists/parse")
async def admin_parse_list(file: UploadFile = File(...), user: User = Depends(current_user)):
    if user.role != "school_admin":
        raise HTTPException(403, "Only school admins can upload lists.")
    data = await file.read()
    try:
        return parser.parse_upload(data, guess_mime(file.filename or "", file.content_type))
    except gemini.AIUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc


class SaveListIn(BaseModel):
    session: str
    items: list[ListItem]


@app.post("/api/admin/lists")
def admin_save_list(body: SaveListIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """Save a list the admin uploaded and checked. It becomes the school's current list for that session."""
    s = admin_school(user, db)
    if not re.fullmatch(r"20\d\d/20\d\d", body.session.strip()):
        raise HTTPException(400, "Write the session like 2027/2028.")
    if not body.items:
        raise HTTPException(400, "There are no books to save.")
    added = add_list_items(db, s, body.session.strip(), body.items)
    relay._keep_cache.pop(s.id, None)   # re-score with the trained model
    return {"added": added, "session": body.session.strip()}


@app.get("/api/admin/forecast")
def admin_forecast(user: User = Depends(current_user), db: Session = Depends(get_session)):
    return relay.forecast(db, admin_school(user, db))


@app.get("/api/insights")
def insights(db: Session = Depends(get_session)):
    """Everything the AI and data do, with evidence, for the public 'AI and data' page."""
    from collections import Counter
    import csv
    from .ml import keep as keep_ml
    card = keep_ml.card() or {}
    demo = db.exec(select(School).where(School.slug == "goodness-and-mercy-secondary")).first() or db.exec(select(School)).first()
    importance: Counter = Counter()
    if demo:
        km = relay.keep_model(db, demo.id)
        for reasons in km.why.values():
            for r in reasons:
                if r.get("effect") is not None:
                    importance[r["feature"]] += abs(r["effect"])
    audit_path = ROOT_DIR / "data" / "processed" / "label_audit.csv"
    audit = Counter(r["human"] for r in csv.DictReader(audit_path.open())) if audit_path.exists() else Counter()
    books = audit.total() - audit.get("not_a_book", 0)
    total_imp = sum(importance.values()) or 1
    return {
        "model": {"name": card.get("model"), "auc": card.get("cv", {}).get("auc"),
                  "baseline_auc": card.get("cv_auc_baseline_by_subject"), "loco_auc": card.get("leave_one_class_out_auc"),
                  "n": card.get("n_examples"), "positive_rate": card.get("positive_rate"), "bands": card.get("bands", []),
                  "trained_at": card.get("trained_at"), "limitations": card.get("limitations")},
        "drivers": [{"feature": f, "share": round(v / total_imp, 3)} for f, v in importance.most_common(8)],
        "label_audit": {"checked": audit.total(), "correct": audit.get("correct", 0), "unsure": audit.get("unsure", 0),
                        "wrong": audit.get("wrong", 0), "not_a_book": audit.get("not_a_book", 0),
                        "accuracy": round(audit.get("correct", 0) / books, 2) if books else None},
        "forecast": relay.forecast(db, demo) if demo else {"classes": []},
        "school": school_payload(demo) if demo else None,
        "ai": {"enabled": settings.ai_enabled},
    }


@app.get("/api/admin/lists")
def admin_lists(user: User = Depends(current_user), db: Session = Depends(get_session)):
    s = admin_school(user, db)
    session = relay.latest_session(db, s.id)
    rows = [r for c in CLASSES for r in db.exec(select(SchoolItem).where(
        SchoolItem.school_id == s.id, SchoolItem.class_level == c,
        SchoolItem.session == relay.latest_session_for(db, s.id, c))).all()]
    km = relay.keep_model(db, s.id)
    out: dict[str, list] = {}
    for r in sorted(rows, key=lambda r: (r.subject, r.title)):
        out.setdefault(r.class_level, []).append({"title": r.title, "subject": r.subject, "new_price": r.new_price,
                                                  "keep_p": km.p(r), "survivor": r.key in km.survivors,
                                                  "why": km.reasons(r)})
    from .ml import keep as keep_ml
    card = keep_ml.card() or {}
    return {"session": session, "classes": out, "keep_overall": round(km.overall, 2),
            "model": {"name": card.get("model", "per-subject survival rate"), "auc": card.get("cv", {}).get("auc"),
                      "baseline_auc": card.get("cv_auc_baseline_by_subject"), "n": card.get("n_examples")}}


# ---------------------------------------------------------------------------
# Public-school receivers
# ---------------------------------------------------------------------------
class RequestIn(BaseModel):
    school_name: str
    lga: str = ""
    state: str = ""
    class_level: str
    subject: str
    quantity: int
    pupils: int = 0
    note: str = ""


def request_payload(r: BookRequest) -> dict:
    return r.model_dump()


@app.get("/api/requests/mine")
def my_requests(user: User = Depends(current_user), db: Session = Depends(get_session)):
    return [request_payload(r) for r in db.exec(select(BookRequest).where(BookRequest.requester_id == user.id)
                                                 .order_by(BookRequest.created_at.desc())).all()]


@app.post("/api/requests")
def create_request(body: RequestIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    if user.role != "receiver":
        raise HTTPException(403, "Book requests are for public-school heads and teachers.")
    if body.class_level not in CLASSES or body.quantity < 1:
        raise HTTPException(400, "Choose a class and how many books you need.")
    r = BookRequest(requester_id=user.id, family=subject_family(body.subject), **body.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    return request_payload(r)


class ReceivedIn(BaseModel):
    received: int


@app.post("/api/requests/{request_id}/received")
def confirm_received(request_id: int, body: ReceivedIn, user: User = Depends(current_user),
                     db: Session = Depends(get_session)):
    r = db.get(BookRequest, request_id)
    if not r or r.requester_id != user.id:
        raise HTTPException(404, "Request not found")
    allocated = db.exec(select(Listing).where(Listing.request_id == r.id, Listing.status == "donated")).all()
    n = max(0, min(body.received, len(allocated)))
    for l in allocated[:n]:
        l.status = "delivered"
        db.add(l)
    r.received += n
    r.status = "delivered" if r.received >= r.allocated else r.status
    db.add(r)
    db.commit()
    db.refresh(r)
    return request_payload(r)


# ---------------------------------------------------------------------------
# Helper chat (text and voice)
# ---------------------------------------------------------------------------
class ChatTurn(BaseModel):
    role: str
    text: str


class ChatIn(BaseModel):
    messages: list[ChatTurn]
    page: str = ""


@app.post("/api/chat")
def chat(body: ChatIn, user: User | None = Depends(optional_user), db: Session = Depends(get_session)):
    if not body.messages or not body.messages[-1].text.strip():
        raise HTTPException(400, "Type a question.")
    return assistant.answer(db, user, [m.model_dump() for m in body.messages], page=body.page)


@app.post("/api/chat/voice")
async def chat_voice(audio: UploadFile = File(...), history: str = Form("[]"), page: str = Form(""),
                     user: User | None = Depends(optional_user), db: Session = Depends(get_session)):
    data = await audio.read()
    if not data or len(data) > 8_000_000:
        raise HTTPException(400, "That voice note is empty or too long. Keep it under a minute.")
    try:
        turns = [t for t in json.loads(history) if isinstance(t, dict)]
    except ValueError:
        turns = []
    mime = (audio.content_type or "audio/webm").split(";")[0]
    return assistant.answer(db, user, turns, audio=data, audio_mime=mime, page=page)


# ---------------------------------------------------------------------------
# Public impact
# ---------------------------------------------------------------------------
def fund_totals(items_sold: int) -> dict:
    return {k: v * items_sold for k, v in FEE_SPLIT_NGN.items()} | {"items": items_sold}


@app.get("/api/impact")
def public_impact(db: Session = Depends(get_session)):
    schools = db.exec(select(School)).all()
    reqs = db.exec(select(BookRequest)).all()
    families = db.exec(select(func.count(func.distinct(Listing.seller_id)))).one()
    items_sold = db.exec(select(func.count()).select_from(Listing).where(Listing.order_id.is_not(None))).one()  # type: ignore[union-attr]
    return {
        "totals": relay.impact(db) | {"families": families, "schools": len(schools)},
        "funds": fund_totals(items_sold), "fee_split": FEE_SPLIT_NGN, "projection": PROJECTION_BASIS,
        "by_school": [{"school": school_payload(s, db), **relay.impact(db, s.id)} for s in schools],
        "requests": {"open": sum(r.status == "open" for r in reqs), "books_requested": sum(r.quantity for r in reqs),
                     "books_matched": sum(r.allocated for r in reqs), "books_delivered": sum(r.received for r in reqs),
                     "pupils_waiting": sum(r.pupils for r in reqs if r.status != "delivered")},
        "factors": {"kg_co2e_per_book": IMPACT_ASSUMPTIONS["kg_co2e_per_book"],
                    "kg_co2e_per_kg_textile": IMPACT_ASSUMPTIONS["kg_co2e_per_kg_textile"]},
        "sources": IMPACT_SOURCES,
    }


@app.get("/api/model-card")
def model_card():
    """What the 'stays on next year's list' model is, how it was trained and how well it validated."""
    from .ml import keep as keep_ml
    return keep_ml.card() or {"model": "frequency fallback (no trained model file found)"}


@app.get("/api/health/ai")
def health_ai():
    """Which AI models this server will try (asks Google which models the key can use)."""
    return {"ai_enabled": settings.ai_enabled, "will_try": gemini.gemini_models() + (["groq"] if settings.groq_api_key else []),
            "available": list(gemini.available_models())}


@app.get("/api/health")
def health(db: Session = Depends(get_session)):
    return {"ok": True, "ai_enabled": settings.ai_enabled, "ai_models": gemini.gemini_models() + (["groq"] if settings.groq_api_key else []), "otp_dev_mode": settings.otp_dev_mode,
            "schools": len(db.exec(select(School)).all()),
            "items": db.exec(select(func.count()).select_from(SchoolItem)).one(),
            "listings": db.exec(select(func.count()).select_from(Listing)).one()}
