"""Drive the running app through each user's flow, start to finish, and save a phone screenshot of every step with
the button to tap next ringed. These become the walkthrough films (scripts/make_films.py).

Needs the API on :8000 and the web app on :3000 with a FRESH demo database (delete api/passiton.db first), and
Playwright (pip install playwright && playwright install chromium).

  python scripts/capture_walkthroughs.py            -> scripts/film/walk/<flow>/NN.jpg
"""
from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

BASE = "http://localhost:3000"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "scripts" / "film" / "walk"
DOCX = ROOT / "data" / "raw" / "school_lists" / "isi_ui__junior_2025-2026.docx"

RING_JS = """([x, y, w, h]) => {
  document.querySelectorAll('.pio-ring').forEach(e => e.remove());
  const r = document.createElement('div');
  r.className = 'pio-ring';
  Object.assign(r.style, {position: 'fixed', left: (x - 6) + 'px', top: (y - 6) + 'px', width: (w + 12) + 'px',
    height: (h + 12) + 'px', border: '4px solid #e2a13b', borderRadius: '18px', zIndex: 99999, pointerEvents: 'none',
    boxShadow: '0 0 0 6px rgba(226,161,59,.28), 0 0 24px rgba(226,161,59,.6)'});
  const dot = document.createElement('div');
  dot.className = 'pio-ring';
  Object.assign(dot.style, {position: 'fixed', left: (x + w / 2 - 14) + 'px', top: (y + h / 2 - 14) + 'px', width: '28px',
    height: '28px', borderRadius: '50%', background: 'rgba(226,161,59,.55)', border: '3px solid #fff', zIndex: 99999,
    pointerEvents: 'none'});
  document.body.append(r, dot);
}"""


class Flow:
    def __init__(self, page: Page, name: str):
        self.page, self.dir, self.n = page, OUT / name, 0
        self.dir.mkdir(parents=True, exist_ok=True)
        for f in self.dir.glob("*.jpg"):
            f.unlink()

    def hide_helper(self):
        self.page.evaluate("document.querySelectorAll('button').forEach(b=>{if((b.getAttribute('aria-label')||'').includes('Ask PassItOn'))b.style.display='none'})")

    def shot(self, target=None, wait=600):
        """Screenshot the current screen; ring `target` (a locator) if given."""
        self.page.wait_for_timeout(wait)
        self.hide_helper()
        if target is not None:
            target.evaluate("e => e.scrollIntoView({block: 'center'})")
            self.page.wait_for_timeout(350)
            b = target.bounding_box()
            if b:
                self.page.evaluate(RING_JS, [b["x"], b["y"], b["width"], b["height"]])
        self.n += 1
        self.page.screenshot(path=str(self.dir / f"{self.n:02d}.jpg"), type="jpeg", quality=90)
        self.page.evaluate("document.querySelectorAll('.pio-ring').forEach(e => e.remove())")

    def tap(self, target, wait=900):
        self.shot(target)
        target.click()
        self.page.wait_for_timeout(wait)


def sign_in(f: Flow, phone: str, role: str, name: str | None = None):
    p = f.page
    p.goto(f"{BASE}/start?as={role}")
    p.wait_for_timeout(900)
    p.get_by_placeholder("0803 123 4567").fill(phone)
    f.tap(p.get_by_role("button", name="Send my code"))
    p.wait_for_selector("text=your code")
    code = re.search(r"code:\s*(\d{6})", p.inner_text("body")).group(1)
    p.get_by_placeholder("••••••").fill(code)
    if name and p.get_by_placeholder("e.g. Mrs Ngozi Eze").count():
        p.get_by_placeholder("e.g. Mrs Ngozi Eze").fill(name)
    f.tap(p.get_by_role("button", name="Sign in", exact=True), wait=1800)


def parents(page: Page) -> str:
    f = Flow(page, "parents")
    import random
    sign_in(f, f"0805{random.randint(1000000, 9999999)}", "parent", "Mrs Ngozi Eze")   # a new parent each run
    p = page
    p.get_by_placeholder("e.g. Tolu").fill("Amina")
    p.get_by_text("Goodness and Mercy Secondary School", exact=False).first.click()
    p.wait_for_timeout(900)
    p.get_by_text("JSS 2", exact=True).first.click()
    for label in ["Hausa", "IRS", "Age 11-12"]:
        loc = p.get_by_text(label, exact=True)
        if loc.count():
            loc.first.click()
    f.tap(p.get_by_role("button", name="Save child"), wait=2500)
    f.tap(p.get_by_role("link", name=re.compile("See Amina")), wait=2500)
    p.mouse.wheel(0, 300)
    f.tap(p.get_by_role("button", name="Reserve", exact=True))
    f.tap(p.get_by_role("button", name=re.compile(r"^Pay ")), wait=2500)
    f.shot(wait=800)                                        # the ticket
    p.goto(f"{BASE}/home")
    p.wait_for_timeout(2500)
    f.tap(p.get_by_role("link", name="Tick what you have"), wait=2500)
    boxes = p.get_by_role("checkbox")
    for i in range(min(3, boxes.count())):
        boxes.nth(i).click()
        p.wait_for_timeout(150)
    why = p.get_by_role("button", name=re.compile("Why")).first
    why.click()
    f.shot(why)
    f.tap(p.get_by_role("button", name="Pass them on"), wait=2000)
    f.shot()                                                # well done
    orders = p.evaluate("""async () => (await (await fetch('/api/orders/mine', {headers: {Authorization: 'Bearer ' + localStorage.getItem('pio-token')}})).json())""")
    return orders[0]["pickup_code"] if orders else ""


def schools(page: Page, code: str):
    f = Flow(page, "schools")
    sign_in(f, "08010000002", "school_admin")
    p = page
    p.goto(f"{BASE}/school")
    p.wait_for_timeout(2500)
    f.shot(p.get_by_role("heading", name="Swap Day forecast"))
    p.goto(f"{BASE}/school/lists")
    p.wait_for_timeout(2000)
    f.tap(p.get_by_role("button", name="Upload new list"))
    p.locator("input[type=file]").set_input_files(str(DOCX))
    p.wait_for_selector("text=What this list means", timeout=30000)
    f.shot(p.get_by_text("What this list means for families"), wait=900)
    f.shot(p.get_by_role("button", name=re.compile(r"^Publish ")))
    p.goto(f"{BASE}/school/swap-day")
    p.wait_for_timeout(1800)
    f.shot(p.get_by_role("button", name="Save Swap Day"))
    if code:
        p.get_by_placeholder("Code").fill(code)
        f.tap(p.get_by_role("button", name="Find"), wait=1500)
        btn = p.get_by_role("button", name=re.compile("Items handed over"))
        if btn.count():
            f.tap(btn, wait=1500)
            f.shot()
    p.goto(f"{BASE}/school/donations")
    p.wait_for_timeout(1800)
    f.tap(p.get_by_role("button", name="Match to schools"), wait=2000)
    f.shot()


def public_schools(page: Page):
    f = Flow(page, "public-schools")
    sign_in(f, "08010000003", "receiver")
    p = page
    p.goto(f"{BASE}/receive")
    p.wait_for_timeout(2000)
    f.tap(p.get_by_role("button", name="Request books"))
    p.get_by_placeholder("e.g. Government Secondary School, Kakuri").fill("Government Secondary School, Kakuri")
    p.get_by_label("Local government").fill("Kaduna South")
    p.get_by_label("State").fill("Kaduna")
    p.get_by_role("combobox").nth(0).select_option("JSS2")
    p.get_by_role("combobox").nth(1).select_option(index=1)
    p.get_by_label("Books needed").fill("30")
    p.get_by_label("Pupils in the class").fill("90")
    f.tap(p.get_by_role("button", name="Send request"), wait=2000)
    p.get_by_label("Progress").first.scroll_into_view_if_needed()
    f.shot(p.get_by_label("Progress").first)
    btn = p.get_by_role("button", name="Confirm delivery")
    if btn.count():
        f.shot(btn.first)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for flow in ["parents", "schools", "public-schools"]:
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            page = ctx.new_page()
            if flow == "parents":
                code = parents(page)
            elif flow == "schools":
                schools(page, code)
            else:
                public_schools(page)
            ctx.close()
            print(flow, len(list((OUT / flow).glob("*.jpg"))), "screens")
        b.close()


if __name__ == "__main__":
    main()
