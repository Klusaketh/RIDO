"""End-to-end smoke test of the 15 required flows through the real UI (Playwright).

    pip install playwright
    python e2e/smoke_test.py --url http://localhost:5173 --email admin@rido.in --password <pw> [--headed]
Uses the installed Microsoft Edge (channel "msedge"), so no browser download is needed on Windows.
Screenshots of every step go to e2e/screens/.
"""
import argparse
import random
import re
import string
import sys
import traceback
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

SHOTS = Path(__file__).parent / "screens"
SHOTS.mkdir(exist_ok=True)
results: list[tuple[str, bool, str]] = []


def step(page, name):
    def deco(fn):
        try:
            fn()
            results.append((name, True, ""))
            print(f"PASS  {name}")
        except Exception as e:  # keep going so one failure doesn't hide the rest
            results.append((name, False, f"{type(e).__name__}: {(str(e).splitlines() or [repr(e)])[0][:160]}"))
            print(f"FAIL  {name}: {results[-1][2]}")
            if "--trace" in sys.argv:
                traceback.print_exc()
            page.keyboard.press("Escape")
        finally:
            page.screenshot(path=str(SHOTS / f"{len(results):02d}-{name.split(' ')[0].lower()}.png"), full_page=True)
        return fn
    return deco


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5173")
    ap.add_argument("--email", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--api", default="", help="API origin when it differs from --url, e.g. https://rido-rental-api.onrender.com")
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--trace", action="store_true")
    a = ap.parse_args()
    tag = "".join(random.choices(string.digits, k=4))
    plate = f"TS09QA{tag}"
    cust = f"E2E Tester {tag}"
    today = date.today()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=not a.headed)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(20000)
        expect.set_options(timeout=20000)            # real AI answers take a few seconds
        dialog = page.get_by_role("dialog")

        @step(page, "01 Admin login")
        def _():
            page.goto(a.url + "/login")
            page.locator("input[type=email]").fill(a.email)
            page.locator("input[type=password]").fill(a.password)
            page.get_by_role("button", name="Sign in").click()
            page.wait_for_url(lambda u: "/login" not in u)
            expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
            expect(page.locator(".alert-error")).to_have_count(0)

        @step(page, "02 Add vehicle")
        def _():
            page.goto(a.url + "/vehicles")
            page.get_by_role("button", name="Add vehicle").click()
            dialog.get_by_label("Plate number").fill(plate)
            dialog.get_by_label("Brand").fill("Tata")
            dialog.get_by_label("Model").fill(f"Punch E2E{tag}")
            dialog.get_by_label("Type").select_option("SUV")
            dialog.get_by_label("Daily rate (₹)").fill("1900")
            dialog.get_by_label("Seats").fill("5")
            dialog.get_by_label("Transmission").select_option("Manual")
            dialog.get_by_role("button", name="Save").click()
            expect(dialog).to_have_count(0)
            page.get_by_label("Search vehicles").fill(plate)
            expect(page.get_by_text(plate).first).to_be_visible()

        @step(page, "03 Register customer")
        def _():
            page.goto(a.url + "/customers")
            page.get_by_role("button", name="Add customer").click()
            dialog.get_by_label("Full name").fill(cust)
            dialog.get_by_label("Email").fill(f"e2e{tag}@example.com")
            dialog.get_by_label("Phone").fill(f"+91 98765{tag}0")
            dialog.get_by_label("Driving licence no.").fill(f"TS0920240{tag}11")
            dialog.get_by_label("Address").fill("Madhapur, Hyderabad")
            dialog.get_by_role("button", name="Save").click()
            expect(dialog).to_have_count(0)
            page.get_by_label("Search customers").fill(cust)
            expect(page.get_by_text(cust).first).to_be_visible()

        @step(page, "04 Search vehicles (free between dates)")
        def _():
            page.goto(a.url + "/vehicles")
            dates = page.locator("input[type=date]")
            dates.nth(0).fill(today.isoformat())
            dates.nth(1).fill((today + timedelta(days=3)).isoformat())
            page.get_by_label("Search vehicles").fill(plate)
            expect(page.get_by_text(plate).first).to_be_visible()

        def open_booking():
            page.goto(a.url + "/rentals")
            page.get_by_role("button", name="New booking").click()
            dialog.get_by_label("Pick-up date").fill(today.isoformat())
            dialog.get_by_label("Return date").fill((today + timedelta(days=3)).isoformat())
            dialog.get_by_label("Search free vehicles").fill(f"E2E{tag}")

        @step(page, "05 Create rental + 07 amount = 1900 x 3")
        def _():
            open_booking()
            dialog.locator("label.pick", has_text=f"E2E{tag}").click()
            expect(dialog.locator(".price-total")).to_contain_text("₹5,700")
            dialog.get_by_role("button", name="Continue").click()
            dialog.get_by_label("Search customers").fill(cust)
            dialog.locator("label.pick", has_text=cust).click()
            dialog.get_by_role("button", name="Continue").click()
            dialog.get_by_role("button", name="Confirm booking").click()
            expect(dialog.get_by_role("heading", name="Booking confirmed")).to_be_visible()
            expect(dialog.get_by_text("Ongoing")).to_be_visible()
            dialog.get_by_role("button", name="Done").click()
            expect(dialog).to_have_count(0)

        @step(page, "06 Prevent overlapping booking")
        def _():
            open_booking()
            expect(dialog.get_by_text("No vehicle is free for this search")).to_be_visible()
            page.keyboard.press("Escape")
            # and the API itself returns 409 for a forced attempt
            out = page.evaluate("""async ([plate, from, to, api]) => {
                const h = {Authorization: 'Bearer ' + localStorage.getItem('rido.token'), 'Content-Type': 'application/json'};
                const v = await (await fetch(api + '/api/vehicles?q=' + plate, {headers: h})).json();
                const r = await fetch(api + '/api/rentals', {method: 'POST', headers: h,
                    body: JSON.stringify({customer_id: 1, vehicle_id: v[0].vehicle_id, rental_date: from, return_date: to})});
                return r.status; }""", [plate, (today + timedelta(days=1)).isoformat(), (today + timedelta(days=2)).isoformat(), a.api.rstrip("/")])
            assert out == 409, f"expected 409, got {out}"

        def my_row():
            page.goto(a.url + "/rentals")
            page.get_by_label("Search rentals").fill(plate)
            row = page.locator("tbody tr", has_text=plate).first
            expect(row).to_be_visible()
            return row

        @step(page, "08 Record payment")
        def _():
            my_row().get_by_role("button", name="Pay").click()
            dialog.get_by_role("button", name="UPI", exact=True).click()
            dialog.get_by_role("button", name="Record").click()
            expect(page.locator(".toast-success").first).to_be_visible()

        @step(page, "09 Return vehicle")
        def _():
            my_row().get_by_role("button", name="Return").click()
            dialog.get_by_role("button", name="Complete return").click()
            dialog.get_by_role("button", name="Done").click()          # appears once the server has saved the return
            expect(dialog).to_have_count(0)
            expect(my_row()).to_contain_text(re.compile("completed", re.I))

        @step(page, "10 Availability updated")
        def _():
            page.goto(a.url + "/vehicles")
            page.get_by_label("Search vehicles").fill(plate)
            expect(page.locator(".vcard", has_text=plate)).to_contain_text("Available")

        @step(page, "11 Create maintenance record")
        def _():
            page.goto(a.url + "/maintenance")
            page.get_by_role("button", name="Log maintenance").click()
            sel = dialog.locator("select").first
            expect(sel.locator("option", has_text=plate)).to_have_count(1)      # the list has loaded
            label = next(t for t in sel.locator("option").all_inner_texts() if plate in t)
            sel.select_option(label=label)
            dialog.get_by_label("Service date").fill((today + timedelta(days=10)).isoformat())
            dialog.get_by_label("Description").fill("E2E first free service")
            dialog.get_by_label("Cost (₹)").fill("0")
            dialog.get_by_role("button", name="Save").click()
            expect(dialog).to_have_count(0)
            expect(page.get_by_text("E2E first free service").first).to_be_visible()

        @step(page, "12 AI smart search")
        def _():
            page.goto(a.url + "/ai/search")
            page.get_by_label("Describe the vehicle you need").fill(
                "Show available automatic cars under 3000 for 5 people tomorrow")
            page.get_by_role("button", name="Search", exact=True).click()
            expect(page.get_by_text("Understood as")).to_be_visible()

        @step(page, "13 AI recommendations")
        def _():
            page.goto(a.url + "/ai/recommend")
            page.get_by_label("Budget per day (₹)").fill("3000")
            page.get_by_label("Passengers").fill("5")
            page.get_by_role("button", name="Recommend", exact=True).click()
            expect(page.get_by_text("/100").first).to_be_visible()

        @step(page, "14 AI pricing")
        def _():
            page.goto(a.url + "/ai/pricing")
            expect(page.get_by_role("button", name="Apply").first).to_be_visible()

        @step(page, "15 AI business insights")
        def _():
            page.goto(a.url + "/ai/insights")
            expect(page.locator(".stat", has_text="Fleet utilisation")).to_be_visible()

        @step(page, "16 AI assistant chat + draft")
        def _():
            page.goto(a.url + "/ai/assistant")
            page.get_by_label("Message").fill(
                "I need an SUV for five people for three days under 3500 per day. Please book the cheapest one")
            page.get_by_role("button", name="Send").click()
            expect(page.get_by_role("button", name="Review and book").first).to_be_visible()

        @step(page, "17 Persistence after reload + all pages render")
        def _():
            for path in ["/", "/rentals", "/vehicles", "/customers", "/payments", "/maintenance", "/reports", "/settings"]:
                page.goto(a.url + path)
                page.reload()
                page.wait_for_load_state("networkidle")
                assert page.locator(".alert-error").count() == 0, f"error box on {path}"
            page.goto(a.url + "/vehicles")
            page.get_by_label("Search vehicles").fill(plate)
            expect(page.get_by_text(plate).first).to_be_visible()

        browser.close()

    ok = sum(1 for r in results if r[1])
    print(f"\n{ok}/{len(results)} steps passed")
    for n, good, err in results:
        if not good:
            print(f"  ✗ {n}: {err}")
    sys.exit(0 if ok == len(results) else 1)


if __name__ == "__main__":
    main()
