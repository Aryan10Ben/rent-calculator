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
            page.locator('#budget-form input[name="month"]').fill("2026-11")
            page.locator('#budget-form input[name="amount"]').fill("150")
            page.locator("#budget-form button").click()
            expect(page.locator("#budget-list")).to_contain_text("₹150.00")
            page.locator('#bill-form input[name="label"]').fill("Internet")
            page.locator('#bill-form input[name="amount"]').fill("50")
            page.locator("#bill-form button").click()
            expect(page.locator("#bill-list")).to_contain_text("Internet")
            page.locator('#generate-form input[name="month"]').fill("2026-11")
            page.locator("#generate-form button").click()
            expect(page.locator("#metric-total")).to_have_text("₹50.00")
            page.locator("#generate-form button").click()
            expect(page.locator("#finance-message")).to_have_text("0 bills generated.")
            page.goto(BASE+"/account")
            expect(page.locator("#account-status")).to_have_text("Guest session")
            page.locator('#credentials input[name="username"]').fill("browserowner")
            page.locator('#credentials input[name="password"]').fill("long-browser-test-password")
            page.get_by_role("button",name="Create account").click()
            expect(page.locator("#account-status")).to_have_text("Signed in as browserowner")
            page.goto(BASE+"/dashboard")
            expect(page.locator("#group-title")).to_have_text("Test flat")
            page.locator('#expense input[name="label"]').fill("Signed expense")
            page.locator('#expense input[name="amount"]').fill("25")
            page.locator("#save-expense").click()
            expect(page.locator("#metric-total")).to_have_text("₹75.00")
            page.goto(BASE+"/")
            page.locator(".roommate-name").nth(0).fill("Alice")
            page.locator(".roommate-name").nth(1).fill("Bob")
            page.locator(".expense-amount").first.fill("100")
            page.locator("#calculate-btn").click()
            expect(page.locator("#grand-total")).to_have_text("₹100.00")
            page.goto(BASE+"/history")
            expect(page.locator("#history-total")).to_have_text("₹100.00")
            page.goto(BASE+"/dashboard")
            expect(page.locator("#group-title")).to_have_text("Test flat")
            page.set_viewport_size({"width":375,"height":812})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"Mobile page overflows"
            assert not errors, errors
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)
