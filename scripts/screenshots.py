"""Screenshot PassItOn pages. Usage: python shots2.py <outdir> [mobile] [names...]"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
MOBILE = len(sys.argv) > 2 and sys.argv[2] == "mobile"
ONLY = set(sys.argv[3:] if MOBILE else sys.argv[2:])
BASE = "http://localhost:3000"
errors = []


def login(page, phone):
    r = page.request.post(f"{BASE}/api/auth/start", data={"phone": phone}).json()
    t = page.request.post(f"{BASE}/api/auth/verify", data={"phone": phone, "code": r["dev_code"], "name": "Ngozi Eze", "role": "parent"}).json()["token"]
    page.goto(f"{BASE}/start")
    page.evaluate(f"localStorage.setItem('pio-token', '{t}')")
    return t


def shot(page, name, path, wait=1800):
    if ONLY and name not in ONLY:
        return
    page.goto(BASE + path)
    page.wait_for_timeout(wait)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844} if MOBILE else {"width": 1280, "height": 860})
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(f"{page.url}: {m.text}") if m.type == "error" else None)
    shot(page, "landing", "/")
    shot(page, "sdg", "/sdg")
    shot(page, "forschools", "/for-schools")
    shot(page, "school", "/schools/goodness-and-mercy-secondary")
    shot(page, "start", "/start")
    shot(page, "impact", "/impact")
    t = login(page, "08010000001")
    shot(page, "home", "/home", 2500)
    me = page.request.get(f"{BASE}/api/me", headers={"Authorization": "Bearer " + t}).json()
    cid = me["children"][0]["id"]
    shot(page, "get", f"/child/{cid}/get", 2500)
    shot(page, "give", f"/child/{cid}/give", 2500)
    shot(page, "tickets", "/tickets", 2000)
    login(page, "08010000002")
    shot(page, "office", "/school", 2500)
    shot(page, "lists", "/school/lists", 2500)
    shot(page, "swapday", "/school/swap-day", 2000)
    shot(page, "donations", "/school/donations", 2000)
    login(page, "08010000003")
    shot(page, "receive", "/receive", 2000)
    b.close()
print("\n".join(errors) or "no console errors")
