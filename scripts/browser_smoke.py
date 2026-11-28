"""Real Chromium smoke test against a disposable local database."""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
BASE="http://127.0.0.1:5001"
with tempfile.TemporaryDirectory() as folder:
    env={**os.environ,"DATABASE_URL":"sqlite:///"+str(Path(folder)/"smoke.db"),"SECRET_KEY":"local-browser-test-only"}
    server=subprocess.Popen([sys.executable,"-m","api.index"],cwd=ROOT,env=env)
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen(BASE+"/dashboard",timeout=1).close()
                break
            except OSError:
                if server.poll() is not None: raise RuntimeError("Server exited")
                time.sleep(.25)
        else: raise RuntimeError("Server did not start")
        with sync_playwright() as p:
            browser=p.chromium.launch()
            page=browser.new_page(viewport={"width":1280,"height":900})
            errors=[]
            page.on("pageerror",lambda error: errors.append(str(error)))
            page.goto(BASE+"/dashboard")
            expect(page.locator("#create-panel")).to_have_attribute("open","")
            page.locator('#create input[name="name"]').fill("Test flat")
            page.locator('#create textarea[name="members"]').fill("Alice\nBob")
            page.locator("#create button").click()
            expect(page.locator("#group-title")).to_have_text("Test flat")
            page.locator('#expense input[name="label"]').fill("November rent")
            page.locator('#expense input[name="amount"]').fill("100")
            page.locator('#expense input[name="date"]').fill("2026-11-01")
            page.locator("#save-expense").click()
            expect(page.locator("#metric-total")).to_have_text("₹100.00")
            expect(page.locator("#viewer-receives")).to_have_text("₹50.00")
            page.locator("#viewer").select_option(index=1)
            expect(page.locator("#viewer-owes")).to_have_text("₹50.00")
            page.locator("#expense-search").fill("missing")
            expect(page.locator("#entries")).to_contain_text("No expenses")
            expect(page.locator("#metric-total")).to_have_text("₹100.00")
            page.locator("#clear-filters").click()
            expect(page.locator("#entries")).to_contain_text("November rent")
            page.locator("#month-filter").fill("2026-10")
            expect(page.locator("#entries")).to_contain_text("No expenses")
            page.locator("#clear-filters").click()
            page.locator("#entries").get_by_role("button",name="Edit").click()
            page.locator('#expense input[name="label"]').fill("Updated rent")
            page.locator("#save-expense").click()
            expect(page.locator("#entries")).to_contain_text("Updated rent")
            expect(page.locator("#activity-list")).to_contain_text("updated · Updated rent")
            page.on("dialog",lambda dialog:dialog.accept())
            page.locator("#entries").get_by_role("button",name="Delete").click()
            expect(page.locator("#metric-total")).to_have_text("₹0.00")
            expect(page.locator("#activity-list")).to_contain_text("deleted · Updated rent")
            page.set_viewport_size({"width":375,"height":812})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"Mobile page overflows"
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
