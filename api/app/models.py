"""PassItOn database tables (SQLModel) and API schemas."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field as PField
from sqlmodel import JSON, Column, Field, SQLModel


def now() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------
class ApprovedTitle(SQLModel, table=True):
    """FME 2026-2028 Ranked & Approved Textbooks (used for the quiet 'approved' badge)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(index=True)
    title: str
    authors: str = ""
    publisher: str = ""
    year: Optional[int] = None
    subject: str = ""
    class_level: str = Field(default="", index=True)
    rank: Optional[int] = None
    source: str = ""
    is_sample: bool = False


class School(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    slug: str = Field(index=True, unique=True)
    name: str
    short_name: str = ""
    city: str = ""
    state: str = ""
    kind: str = "private"                 # private / public / mission
    motto: str = ""
    colour: str = "#3567d6"               # uniform colour for the school's badge
    swap_day: Optional[date] = None
    swap_venue: str = ""
    invite_code: str = Field(default="", index=True)
    class_size: int = 40                  # pupils per class, for demand estimates
    is_demo: bool = False
    status: str = "live"                  # live / starting (added by a parent, still gathering families)
    founded_by: Optional[int] = None      # user who put the school on PassItOn
    bio: str = ""
    principal: str = ""
    founded_year: Optional[int] = None
    pupils: int = 0


class SchoolItem(SQLModel, table=True):
    """One thing a pupil in a class needs: a book from the school's list, or a uniform item."""
    id: Optional[int] = Field(default=None, primary_key=True)
    school_id: int = Field(foreign_key="school.id", index=True)
    session: str = Field(index=True)       # session the list was published for, e.g. 2026/2027
    class_level: str = Field(index=True)   # JSS1 ... SS3
    kind: str = "book"                     # book / uniform
    key: str = Field(index=True)           # stable identity across sessions (normalised title / uniform slug)
    title: str
    subject: str = ""
    family: str = ""                       # subject family (english, mathematics, ...)
    authors: str = ""
    publisher: str = ""
    edition_year: Optional[int] = None
    new_price: int = 0
    price_is_listed: bool = False          # price printed on the school's list (vs estimated)
    optional: bool = False
    option_group: str = ""                 # 'language' / 'religion' / 'stream:science' ... pupils pick one


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    phone: str = Field(index=True, unique=True)
    name: str = ""
    role: str = "parent"                   # parent / school_admin / receiver
    school_id: Optional[int] = Field(default=None, foreign_key="school.id")
    area: str = ""
    is_demo: bool = False
    created_at: datetime = Field(default_factory=now)


class LoginCode(SQLModel, table=True):
    phone: str = Field(primary_key=True)
    code: str
    expires_at: datetime


class AuthToken(SQLModel, table=True):
    token: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=now)


class Child(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    parent_id: int = Field(foreign_key="user.id", index=True)
    name: str
    school_id: int = Field(foreign_key="school.id")
    finished_class: str                    # class just completed (books to pass on)
    next_class: str                        # class starting in September (books to get)
    language: str = ""                     # yoruba / hausa / igbo / french ...
    religion: str = ""                     # crs / irs
    stream: str = ""                       # science / arts / commercial / technical (SS only)
    uniform_size: str = ""


class Listing(SQLModel, table=True):
    """An item a family is passing on."""
    id: Optional[int] = Field(default=None, primary_key=True)
    seller_id: int = Field(foreign_key="user.id", index=True)
    child_id: Optional[int] = Field(default=None, foreign_key="child.id")
    school_id: int = Field(foreign_key="school.id", index=True)
    item_key: str = Field(index=True)
    kind: str = "book"
    title: str
    class_level: str = Field(index=True)
    size: str = ""
    condition: str = "good"                # like_new / good / fair
    price: int = 0                         # 0 when donated
    donate: bool = False
    status: str = Field(default="available", index=True)  # available / reserved / collected / donated / delivered
    order_id: Optional[int] = Field(default=None, foreign_key="order.id")
    request_id: Optional[int] = Field(default=None, foreign_key="bookrequest.id")
    created_at: datetime = Field(default_factory=now)


class Order(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    buyer_id: int = Field(foreign_key="user.id", index=True)
    child_id: Optional[int] = Field(default=None, foreign_key="child.id")
    school_id: int = Field(foreign_key="school.id", index=True)
    items_total: int
    fee: int
    new_value: int                         # what the same items cost new
    pickup_code: str = Field(index=True)
    status: str = Field(default="paid", index=True)        # paid / collected / refunded
    created_at: datetime = Field(default_factory=now)
    collected_at: Optional[datetime] = None


class BookRequest(SQLModel, table=True):
    """A public school asking for books."""
    id: Optional[int] = Field(default=None, primary_key=True)
    requester_id: int = Field(foreign_key="user.id", index=True)
    school_name: str
    lga: str = ""
    state: str = ""
    class_level: str
    subject: str
    family: str = ""
    quantity: int
    pupils: int = 0
    allocated: int = 0
    received: int = 0
    status: str = Field(default="open", index=True)        # open / matched / delivered
    note: str = ""
    created_at: datetime = Field(default_factory=now)


# ---------------------------------------------------------------------------
# API schemas
# ---------------------------------------------------------------------------
class ListItem(BaseModel):
    """A book line read from a school's list (kept for the list reader)."""
    subject: str = ""
    title: str
    authors: str = ""
    publisher: str = ""
    edition_year: Optional[int] = None
    class_text: str = PField("", description="Class exactly as written, e.g. 'JS1 - 3'")
    is_workbook: bool = False
    is_supplementary: bool = False
    price_ngn: Optional[int] = None


class ParsedList(BaseModel):
    school: str = ""
    session: str = ""
    items: list[ListItem]
    method: str
    warnings: list[str] = []


class MatchResult(BaseModel):
    item: ListItem
    class_levels: list[str]
    status: str
    score: float
    match: Optional[ApprovedTitle] = None
    alternatives: list[ApprovedTitle] = []
    reason: str = ""
