"""End-to-end test of the customer portal, including the hand-over to staff (Playwright + Edge).

    python e2e/portal_test.py --url http://localhost:5173 --email admin@rido.in --password <admin pw>
Creates one customer (portal-e2e-XXXX@example.com) and a few bookings for them.
"""
import argparse
import random
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

SHOTS = Path(__file__).parent / "screens"
SHOTS.mkdir(exist_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5173")
    ap.add_argument("--email", required=True)
    ap.add_argument("--password", required=True)
    a = ap.parse_args()
    tag = f"{random.randint(0, 9999):04d}"
    email, pw, name = f"portal-e2e-{tag}@example.com", f"portal-{tag}-pass", f"Portal E2E {tag}"

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(20000)
        expect.set_options(timeout=20000)            # real AI answers take a few seconds
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        dialog = page.get_by_role("dialog")
        n = 0

        def done(label):
            nonlocal n
            n += 1
            page.screenshot(path=str(SHOTS / f"portal-{n:02d}.png"))
            print(f"PASS  {label}")

        def sign_in(e, secret):
            page.goto(a.url + "/login")
            page.get_by_label("Email").fill(e)
            page.get_by_label("Password").fill(secret)
            page.get_by_role("button", name="Sign in").click()
            expect(page.get_by_role("button", name="Sign out")).to_be_visible()

        page.goto(a.url + "/login")
        page.get_by_role("link", name="Create an account").click()
        page.get_by_label("Full name").fill(name)
        page.get_by_label("Email").fill(email)
        page.get_by_label("Phone").fill("+91 9876501234")
        page.get_by_label("Driving licence no.").fill(f"TS09E2E{tag}77")
        page.get_by_label("Password").fill(pw)
        page.get_by_role("button", name="Create account").click()
        expect(page.get_by_role("heading", name=re.compile("where to next"))).to_be_visible()
        expect(page.locator("article.vcard").first.get_by_role("button", name="Book")).to_be_visible()
        done("customer registers and sees free vehicles")

        for label in ("Dashboard", "Customers", "Payments", "Pricing", "Settings"):
            expect(page.get_by_role("link", name=label)).to_have_count(0)
        page.goto(a.url + "/customers")
        expect(page.get_by_role("heading", name=re.compile("where to next"))).to_be_visible()
        done("no admin menu; admin pages send the customer back home")

        def book_from_drawer():
            """Trip -> Confirm -> success screen -> Done."""
            dialog.get_by_role("button", name="Continue").click()
            dialog.get_by_role("button", name="Confirm booking").click()
            expect(dialog.get_by_role("heading", name="You're booked")).to_be_visible()
            text = dialog.locator(".success").inner_text()
            dialog.get_by_role("button", name="Done").click()
            expect(dialog).to_have_count(0)
            return re.search(r"#(\d+)", text)[1]

        bookings = page.locator(".vcard.bk")
        page.get_by_label("Pick-up").fill(page.get_by_label("Pick-up").get_attribute("min"))       # today
        card = page.locator("article.vcard").first
        car = card.locator("h3").inner_text().splitlines()[-1]
        card.get_by_role("button", name="Book").click()
        rental_id = book_from_drawer()
        expect(page.get_by_role("heading", name="My bookings")).to_be_visible()
        mine = bookings.filter(has_text=f"#{rental_id}")
        expect(mine).to_contain_text(car)
        expect(mine).to_contain_text("Reserved")
        done(f"customer books {car} (#{rental_id}), status Reserved")

        mine.get_by_role("button", name="Invoice").click()
        expect(dialog.get_by_text(name)).to_be_visible()
        dialog.get_by_role("button", name="Close").last.click()
        done("customer opens own invoice")

        page.goto(a.url + "/assistant")
        page.get_by_label("Message").fill("I need a car for 2 days from tomorrow. Please book the cheapest one for me")
        page.get_by_role("button", name="Send").click()
        page.get_by_role("button", name="Review and book").click()
        second = book_from_drawer()
        expect(page.get_by_text("You'll find it under My bookings")).to_be_visible()
        done("customer books through the AI assistant")

        page.goto(a.url + "/my-bookings")
        expect(bookings).to_have_count(2)
        bookings.filter(has_text=f"#{second}").get_by_role("button", name="Cancel").click()
        dialog.get_by_role("button", name="Cancel booking").click()
        expect(bookings.filter(has_text=f"#{second}").locator(".badge", has_text="Cancelled")).to_be_visible()
        done("customer cancels the second booking")

        page.get_by_role("link", name="Smart search").click()
        page.get_by_label("Describe the vehicle you need").fill("any car for 5 people next weekend")
        page.get_by_role("button", name="Search", exact=True).click()
        page.locator("article.vcard").first.get_by_role("button", name="Book").click()
        book_from_drawer()
        done("customer books from smart search")

        page.get_by_role("link", name="Recommendations").click()
        expect(page.get_by_label("Customer")).to_have_count(0)
        page.get_by_role("button", name="Recommend", exact=True).click()
        expect(page.get_by_text("/100").first).to_be_visible()
        page.locator(".rec").first.get_by_role("button", name="Book").click()
        book_from_drawer()
        page.goto(a.url + "/my-bookings")
        expect(bookings.locator(".badge", has_text="Reserved")).to_have_count(3)
        done("customer books from recommendations")

        page.get_by_role("button", name="Sign out").click()
        sign_in(a.email, a.password)
        expect(page.get_by_role("link", name="Dashboard")).to_be_visible()
        page.goto(a.url + "/rentals")
        page.get_by_label("Search rentals").fill(name)
        staff_row = page.locator("tbody tr", has_text=name).filter(has_text=f"#{rental_id}")
        staff_row.get_by_role("button", name="Start").click()
        if dialog.count():
            dialog.locator(".btn-primary").click()
        expect(page.locator("tbody tr", has_text=name).filter(has_text="Ongoing")).to_have_count(1)
        done("admin sees the booking and hands over the vehicle")

        page.goto(a.url + "/customers")
        page.get_by_label("Search customers").fill(name)
        page.locator("tbody tr", has_text=name).get_by_role("button", name="Login").click()
        dialog.get_by_label("New password").fill(pw + "-new")
        dialog.get_by_role("button", name="Set password").click()
        expect(dialog).to_have_count(0)
        page.get_by_role("button", name="Sign out").click()
        sign_in(email, pw + "-new")
        page.goto(a.url + "/my-bookings")
        expect(bookings.locator(".badge", has_text="Ongoing")).to_have_count(1)
        done("admin resets the password; customer signs in and sees Ongoing")

        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(a.url + "/")
        expect(page.locator("article.vcard").first).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "page scrolls sideways on a phone"
        done("portal fits a phone screen")

        browser.close()
        assert not errors, errors
    print(f"\n{n}/{n} steps passed (customer {email})")


if __name__ == "__main__":
    main()
