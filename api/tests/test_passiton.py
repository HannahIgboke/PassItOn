import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OTP_DEV_MODE"] = "1"

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.normalize import parse_class_levels
from app.services.relay import suggest_price


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def login(c, phone, **extra):
    code = c.post("/api/auth/start", json={"phone": phone}).json()["dev_code"]
    r = c.post("/api/auth/verify", json={"phone": phone, "code": code, **extra})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_class_parsing():
    assert parse_class_levels("JS1 – 3") == ["JSS1", "JSS2", "JSS3"]
    assert parse_class_levels("SSS 2") == ["SS2"]


def test_price_rules():
    assert suggest_price(4000, "like_new", 30, 0) > suggest_price(4000, "fair", 30, 0)
    assert suggest_price(4000, "good", 30, 0) >= suggest_price(4000, "good", 2, 20)   # scarce sells higher


def test_auth_rejects_bad_code_and_phone(client):
    assert client.post("/api/auth/start", json={"phone": "123"}).status_code == 400
    client.post("/api/auth/start", json={"phone": "08011112222"})
    assert client.post("/api/auth/verify", json={"phone": "08011112222", "code": "000000"}).status_code == 400
    assert client.get("/api/me").status_code == 401


def test_new_parent_adds_child_and_sees_plan(client):
    h = login(client, "+234 803 555 1212", name="Ada", role="parent")
    school = client.get("/api/schools", params={"q": "kaduna"}).json()[0]
    kid = client.post("/api/children", headers=h, json={"name": "Obi", "school_id": school["id"], "next_class": "JSS2",
                                                         "language": "igbo", "religion": "crs", "uniform_size": "Age 11-12"}).json()
    assert kid["finished_class"] == "JSS1"
    plan = client.get(f"/api/children/{kid['id']}/plan", headers=h).json()
    assert plan["required"] > 5 and plan["new_total"] >= plan["relay_total"]
    assert not any(l["subject"].lower().startswith("yoruba") for l in plan["lines"])   # language filter


def test_full_relay_cycle(client):
    mum = login(client, "08010000001")
    kids = client.get("/api/me", headers=mum).json()["children"]
    tolu = kids[0]["id"]
    plan = client.get(f"/api/children/{tolu}/plan", headers=mum).json()
    ids = [l["best"]["listing_id"] for l in plan["lines"] if l["best"]][:3]
    order = client.post("/api/orders", headers=mum, json={"child_id": tolu, "listing_ids": ids}).json()
    assert len(order["pickup_code"]) == 6 and order["saved"] > 0
    # same items can't be bought twice
    assert client.post("/api/orders", headers=mum, json={"child_id": tolu, "listing_ids": ids}).status_code == 409

    pass_on = client.get(f"/api/children/{tolu}/pass-on", headers=mum).json()
    items = [{"item_id": l["item_id"], "condition": "good"} for l in pass_on["lines"][:3]]
    assert client.post(f"/api/children/{tolu}/pass-on", headers=mum, json={"items": items}).json()["for_sale"] == 3

    pta = login(client, "08010000002")
    found = client.post("/api/admin/checkin", headers=pta, json={"code": order["pickup_code"]}).json()
    assert found["id"] == order["id"]
    assert client.post(f"/api/admin/checkin/{order['id']}/confirm", headers=pta).json()["status"] == "collected"
    assert client.post(f"/api/admin/checkin/{order['id']}/confirm", headers=pta).status_code == 409
    assert client.get("/api/admin/overview", headers=pta).json()["impact"]["items_reused"] > 0


def test_roles_are_enforced(client):
    mum = login(client, "08010000001")
    assert client.get("/api/admin/overview", headers=mum).status_code == 403
    assert client.post("/api/requests", headers=mum, json={"school_name": "x", "class_level": "JSS1",
                                                           "subject": "Maths", "quantity": 1}).status_code == 403


def test_donations_reach_requests(client):
    pta = login(client, "08010000002")
    head = login(client, "08010000003")
    req = client.post("/api/requests", headers=head, json={"school_name": "Test Community School", "class_level": "JSS1",
                                                            "subject": "Mathematics", "quantity": 500, "pupils": 120}).json()
    client.post("/api/admin/send-donations", headers=pta)
    mine = {r["id"]: r for r in client.get("/api/requests/mine", headers=head).json()}
    matched = [r for r in mine.values() if r["allocated"]]
    if matched:
        r = matched[0]
        done = client.post(f"/api/requests/{r['id']}/received", headers=head, json={"received": r["allocated"]}).json()
        assert done["received"] == r["allocated"]
    assert req["family"] == "mathematics"
    assert client.get("/api/impact").json()["totals"]["schools"] == 2


def test_school_uploads_a_new_list(client):
    from pathlib import Path
    pta = login(client, "08010000002")
    f = Path(__file__).resolve().parents[2] / "data/raw/school_lists/isi_ui__junior_2025-2026.docx"
    if not f.exists():
        pytest.skip("raw school lists are not in this checkout (data/raw is git-ignored)")
    parsed = client.post("/api/admin/lists/parse", headers=pta,
                         files={"file": (f.name, f.read_bytes(), "application/octet-stream")}).json()
    assert len(parsed["items"]) > 20
    saved = client.post("/api/admin/lists", headers=pta, json={"session": "2027/2028", "items": parsed["items"]}).json()
    assert saved["added"] > 20
    lists = client.get("/api/admin/lists", headers=pta).json()
    assert lists["session"] == "2027/2028" and lists["model"]["auc"]
    assert "SS1" in lists["classes"]          # a junior-only upload must not hide the senior lists
    assert client.post("/api/admin/lists", headers=pta, json={"session": "next year", "items": parsed["items"]}).status_code == 400


def test_parent_starts_a_school_from_its_list(client):
    """A parent whose school isn't listed uploads the list; the school appears as 'starting' with a launch meter."""
    from pathlib import Path
    h = login(client, "08077770000", name="Bisi", role="parent")
    docx = Path(__file__).resolve().parents[2] / "data" / "raw" / "school_lists" / "isi_ui__junior_2025-2026.docx"
    if not docx.exists():
        pytest.skip("raw school lists are not in this checkout (data/raw is git-ignored)")
    with docx.open("rb") as f:
        parsed = client.post("/api/lists/read", headers=h, files={"file": ("list.docx", f)}).json()
    assert len(parsed["items"]) > 20
    r = client.post("/api/schools", headers=h, json={"name": "Oakridge Model College", "city": "Akure", "state": "Ondo",
                                                     "session": "2027/2028", "items": parsed["items"]})
    assert r.status_code == 200, r.text
    school = r.json()["school"]
    assert school["status"] == "starting" and school["launch_target"] >= 10
    # duplicate name is refused; bad session refused
    assert client.post("/api/schools", headers=h, json={"name": "oakridge model college", "session": "2027/2028",
                                                        "items": parsed["items"]}).status_code == 409
    assert client.post("/api/schools", headers=h, json={"name": "Another School", "session": "next year",
                                                        "items": parsed["items"]}).status_code == 400
    kid = client.post("/api/children", headers=h, json={"name": "Dayo", "school_id": school["id"], "next_class": "JSS2",
                                                         "language": "yoruba", "religion": "crs"}).json()
    plan = client.get(f"/api/children/{kid['id']}/plan", headers=h).json()
    assert plan["required"] > 5
    listed = [s for s in client.get("/api/schools").json() if s["id"] == school["id"]][0]
    assert listed["families"] == 1


def test_impact_has_projection_and_fund_split(client):
    data = client.get("/api/impact").json()
    assert set(data["fee_split"]) == {"passiton", "pta_fund", "delivery_fund"}
    assert 0 < data["projection"]["share_still_on_list"] < 1
    assert data["funds"]["pta_fund"] == data["funds"]["items"] * data["fee_split"]["pta_fund"]


def test_old_sqlite_file_gets_new_columns(tmp_path):
    import sqlite3
    from sqlalchemy import create_engine, inspect
    from app import db as dbmod
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE school (id INTEGER PRIMARY KEY, slug VARCHAR, name VARCHAR)")
    con.commit()
    con.close()
    old_engine, dbmod.engine = dbmod.engine, create_engine(f"sqlite:///{path}")
    try:
        dbmod._add_missing_columns()
        cols = {c["name"] for c in inspect(dbmod.engine).get_columns("school")}
    finally:
        dbmod.engine = old_engine
    assert {"status", "founded_by", "class_size"} <= cols


def test_ai_falls_back_to_backup_model(monkeypatch):
    """A retired main model (404) must not break list reading: the next model in the chain answers."""
    from types import SimpleNamespace
    from app.services import gemini
    from app.models import ParsedList
    calls = []

    class FakeModels:
        def generate_content(self, model, contents, config):
            calls.append(model)
            if model == "retired-model":
                raise RuntimeError("404 NOT_FOUND: model is no longer available")
            return SimpleNamespace(parsed=ParsedList(items=[], method="x"), text="")

    monkeypatch.setattr(gemini.settings, "gemini_api_key", "test")
    monkeypatch.setattr(gemini.settings, "gemini_model", "retired-model")
    monkeypatch.setattr(gemini.settings, "gemini_backup_models", ["backup-model"])
    monkeypatch.setattr(gemini, "_client", lambda timeout_s: SimpleNamespace(models=FakeModels()))
    out = gemini.generate_structured("read", ParsedList)
    assert calls == ["retired-model", "backup-model"] and out.items == []


def test_school_profile_has_organogram_parts(client):
    p = client.get("/api/schools/goodness-and-mercy-secondary/profile").json()
    assert p["school"]["name"] == "Goodness and Mercy Secondary School" and p["principal"]
    assert p["pta"] and len(p["classes"]) == 6 and sum(c["families"] for c in p["classes"]) > 50
    assert client.get("/api/schools/nope/profile").status_code == 404


def test_helper_chat_answers_without_ai_key(client, monkeypatch):
    from app.services import assistant
    monkeypatch.setattr(assistant.settings, "gemini_api_key", "")
    monkeypatch.setattr(assistant.settings, "groq_api_key", "")
    r = client.post("/api/chat", json={"messages": [{"role": "user", "text": "What is the 200 naira fee for?"}]})
    assert r.status_code == 200 and "PTA" in r.json()["reply"]
    h = login(client, "08010000001")
    r = client.post("/api/chat", headers=h, json={"messages": [{"role": "user", "text": "When is swap day?"}]})
    assert "Swap Day" in r.json()["reply"]
    ctx = assistant.context_for(next(iter([None])) or None, None)
    assert "not signed in" in ctx
    r = client.post("/api/chat/voice", files={"audio": ("v.webm", b"1234", "audio/webm")}, data={"history": "[]"})
    assert r.status_code == 200 and r.json()["reply"]


def test_old_demo_school_is_replaced(tmp_path):
    """A database from v0.3 (demo school ISI Ibadan) is rebuilt so the new demo school appears."""
    from sqlalchemy import create_engine
    from sqlmodel import Session, SQLModel, select
    from app import db as dbmod
    from app.models import School
    eng = create_engine(f"sqlite:///{tmp_path/'old.db'}")
    SQLModel.metadata.create_all(eng)
    with Session(eng) as s:
        s.add(School(slug="isi-ibadan", name="The International School, University of Ibadan"))
        s.commit()
    old, dbmod.engine = dbmod.engine, eng
    try:
        assert dbmod.reset_if_old_demo() is True
        with Session(eng) as s:
            assert s.exec(select(School)).first() is None
        assert dbmod.reset_if_old_demo() is False
    finally:
        dbmod.engine = old


def test_list_check_compares_with_current_list(client):
    from pathlib import Path
    import pytest
    f = Path(__file__).resolve().parents[2] / "data/raw/school_lists/isi_ui__junior_2025-2026.docx"
    if not f.exists():
        pytest.skip("raw lists not in this checkout")
    h = login(client, "08010000002")
    with f.open("rb") as fh:
        items = client.post("/api/lists/read", headers=h, files={"file": ("l.docx", fh)}).json()["items"]
    r = client.post("/api/lists/check", headers=h, json={"items": items, "session": "2027/2028"}).json()
    s = r["summary"]
    assert s["books"] > 20 and s["carried_over"] > 5 and 0 < s["reusable_next_year"] < 1
    jss1 = [c for c in r["classes"] if c["class_level"] == "JSS1"][0]
    assert jss1["cost_per_pupil"] > 10_000 and jss1["dropped"] is not None
