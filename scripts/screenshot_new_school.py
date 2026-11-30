"""Parent adds their school by uploading its list, then adds a child; screenshots each step."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://localhost:3000"
DOCX = "/home/claude/passiton/data/raw/school_lists/isi_ui__junior_2025-2026.docx"
errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_context(viewport={"width": 390, "height": 844}).new_page()
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(f"{BASE}/start")
    r = page.request.post(f"{BASE}/api/auth/start", data={"phone": "08055550001"}).json()
    t = page.request.post(f"{BASE}/api/auth/verify", data={"phone": "08055550001", "code": r["dev_code"],
                                                             "name": "Mrs Bisi Ade", "role": "parent"}).json()["token"]
    page.evaluate(f"localStorage.setItem('pio-token', '{t}')")
    page.goto(f"{BASE}/home"); page.wait_for_timeout(1500)
    page.get_by_role("button", name="Add it with its book list").click()
    page.get_by_placeholder("e.g. Oakridge Model College").fill("Oakridge Model College")
    page.get_by_placeholder("Akure").fill("Akure")
    page.get_by_placeholder("Ondo").fill("Ondo")
    page.screenshot(path=str(OUT / "f1_add_school.png"), full_page=True)
    page.locator("input[type=file]").set_input_files(DOCX)
    page.wait_for_selector("text=Check the list before it goes live", timeout=30000)
    page.get_by_placeholder("2027/2028").fill("2027/2028")
    page.screenshot(path=str(OUT / "f2_review.png"), full_page=True)
    page.get_by_role("button", name="Publish").click()
    page.wait_for_timeout(2000)
    page.get_by_placeholder("e.g. Tolu").fill("Dayo")
    page.get_by_text("JSS 2", exact=True).click()
    page.screenshot(path=str(OUT / "f3_school_added.png"), full_page=True)
    page.get_by_role("button", name="Save child").click()
    page.wait_for_timeout(2500)
    page.screenshot(path=str(OUT / "f4_home_meter.png"), full_page=True)
    b.close()
print("\n".join(errors) or "no console errors")
