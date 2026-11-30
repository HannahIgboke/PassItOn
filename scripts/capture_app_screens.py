"""Capture phone-size screens of the running app for the explainer films.

Needs the API on :8000 and the web app on :3000 (fresh demo database), and Playwright:
  pip install playwright && playwright install chromium
  python scripts/capture_app_screens.py          -> scripts/film/screens/*.jpg
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://localhost:3000"
OUT = Path(__file__).resolve().parent / "film" / "screens"


def login(page, phone):
    r = page.request.post(f"{BASE}/api/auth/start", data={"phone": phone}).json()
    t = page.request.post(f"{BASE}/api/auth/verify", data={"phone": phone, "code": r["dev_code"]}).json()["token"]
    page.goto(f"{BASE}/start")
    page.evaluate(f"localStorage.setItem('pio-token', '{t}')")
    return t


def snap(page, name, path, wait=2200, scroll=0, click=None):
    page.goto(BASE + path)
    page.wait_for_timeout(wait)
    if click:
        page.get_by_text(click, exact=False).first.click()
        page.wait_for_timeout(700)
    if scroll:
        page.mouse.wheel(0, scroll)
        page.wait_for_timeout(500)
    page.evaluate("document.querySelectorAll('button').forEach(b=>{if(b.textContent.includes('Ask PassItOn'))b.style.display='none'})")
    page.screenshot(path=str(OUT / f"{name}.jpg"), type="jpeg", quality=92)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2).new_page()
        t = login(page, "08010000001")
        me = page.request.get(f"{BASE}/api/me", headers={"Authorization": "Bearer " + t}).json()
        cid = me["children"][0]["id"]
        snap(page, "home", "/home")
        snap(page, "get", f"/child/{cid}/get", scroll=250)
        snap(page, "give", f"/child/{cid}/give", scroll=300)
        snap(page, "tickets", "/tickets")
        login(page, "08010000002")
        snap(page, "office", "/school")
        snap(page, "lists", "/school/lists")
        snap(page, "swapday", "/school/swap-day")
        snap(page, "donations", "/school/donations")
        login(page, "08010000003")
        snap(page, "receive", "/receive")
        snap(page, "receive2", "/receive", scroll=700)
        b.close()
    print("saved to", OUT)


if __name__ == "__main__":
    main()
