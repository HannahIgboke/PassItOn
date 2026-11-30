from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from .config import settings

_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_connect_args)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)
    _add_missing_columns()


def _add_missing_columns() -> None:
    """Tiny migration for local SQLite files made by an older version: add any new columns with their defaults."""
    if not settings.database_url.startswith("sqlite"):
        return
    insp = inspect(engine)
    with engine.begin() as conn:
        for table in SQLModel.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            have = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in have:
                    continue
                default = col.default.arg if col.default is not None and not callable(col.default.arg) else None
                lit = "NULL" if default is None else repr(default) if isinstance(default, str) else str(int(default)) if isinstance(default, bool) else str(default)
                conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col.type.compile(engine.dialect)} DEFAULT {lit}'))


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


# Demo data from older versions that must not survive an upgrade (e.g. the demo school used to be "ISI Ibadan").
RETIRED_DEMO_SLUGS = {"isi-ibadan", "goodness-and-mercy"}


def reset_if_old_demo() -> bool:
    """If the database still holds an older version's demo data, wipe it so the current demo is seeded fresh.
    Only demo data is affected in practice: older versions had no real users. Returns True if it reset."""
    from sqlmodel import select

    from .models import School
    with Session(engine) as s:
        old = s.exec(select(School).where(School.slug.in_(RETIRED_DEMO_SLUGS))).first()  # type: ignore[attr-defined]
    if not old:
        return False
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    return True
