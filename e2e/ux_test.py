"""Interactions of the redesigned UI, as a customer: filters, sorting, live prices, keyboard use, themes, and the rule
that the success screen appears only after the server has saved the booking. Creates one test customer, no bookings.

    python e2e/ux_test.py [--url http://localhost:5173]
"""
import argparse
import random
import re
import sys
import time
from datetime import date, timedelta

from playwright.sync_api import expect, sync_playwright

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")


def rupees(t):
    return int(re.search(r"₹([\d,]+)", t)[1].replace(",", ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5173")
    a = ap.parse_args()
    tag = f"{random.randint(0, 9999):04d}"
    n = 0

    def done(label):
        nonlocal n
        n += 1
        print(f"PASS  {label}")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        expect.set_options(timeout=15000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        cards, dialog = page.locator("article.vcard"), page.get_by_role("dialog")

        page.goto(a.url + "/register")
        for label, val in (("Full name", f"UX E2E {tag}"), ("Email", f"portal-e2e-{tag}@example.com"), ("Phone", "+91 9876501234"),
                           ("Driving licence no.", f"TS09UXUX{tag}"), ("Password", f"portal-{tag}-pass")):
            page.get_by_label(label).fill(val)
        page.get_by_role("button", name="Create account").click()
        expect(cards.first).to_be_visible()
        total = cards.count()

        page.get_by_role("button", name="SUV", exact=True).click()
        expect(cards.filter(has_not_text="· SUV")).to_have_count(0)
        assert 0 < cards.count() < total
        page.get_by_label("Transmission").select_option("Automatic")
        expect(cards.filter(has_text="Manual")).to_have_count(0)
        page.get_by_role("button", name="Clear filters").click()
        expect(cards).to_have_count(total)
        done("type and gearbox filters, clear filters")

        page.get_by_label("Maximum price per day").fill("3000")
        page.wait_for_timeout(600)
        assert all(rupees(t) <= 3000 for t in page.locator(".vprice b").all_inner_texts())
        page.get_by_label("Sort by").select_option("price_desc")
        page.wait_for_timeout(700)
        prices = [rupees(t) for t in page.locator(".vprice b").all_inner_texts()]
        assert prices == sorted(prices, reverse=True) and prices, prices
        page.get_by_label("Sort by").select_option("price_asc")
        page.wait_for_timeout(700)
        prices = [rupees(t) for t in page.locator(".vprice b").all_inner_texts()]
        assert prices == sorted(prices), prices
        done("price limit and sorting in both directions")

        page.get_by_label("Search vehicles").fill("zzzz")
        expect(page.get_by_text("Nothing matches")).to_be_visible()
        page.get_by_role("main").get_by_role("button", name="Clear filters").last.click()
        expect(cards.first).to_be_visible()
        done("search and empty state")

        start = date.fromisoformat(page.get_by_label("Pick-up").input_value())
        with page.expect_response(lambda r: "/portal/vehicles" in r.url and f"to={start + timedelta(days=5)}" in r.url) as got:
            page.get_by_label("Return").fill((start + timedelta(days=5)).isoformat())
        api = {v["model"]: v["estimate"] for v in got.value.json()}
        page.wait_for_timeout(1000)
        for t in cards.all()[:5]:
            model = t.locator("h3").inner_text().splitlines()[-1]
            line = t.locator(".vprice div").inner_text()
            assert rupees(line) == api[model]["total_amount"] and "5 days" in line, (model, line, api[model])
        done("prices recount to the server's totals when dates change")

        book = cards.first.get_by_role("button", name="Book")
        book.focus()
        page.keyboard.press("Enter")
        expect(dialog).to_be_visible()
        for _ in range(14):
            page.keyboard.press("Tab")
            assert page.evaluate("!!document.activeElement.closest('[role=dialog]')"), "focus left the drawer"
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        assert page.evaluate("document.activeElement.getAttribute('aria-label')").startswith("Book "), "focus did not return"
        done("drawer opens by keyboard, traps focus, Escape closes it and focus returns")

        posts = []

        def slow_conflict(route):
            posts.append(1)
            time.sleep(1.2)
            route.fulfill(status=409, json={"error": {"code": "booking_conflict", "message": "Sorry, this vehicle is no longer free for those dates", "details": {}}})
        page.route(re.compile(r"/api/portal/rentals$"), lambda r: slow_conflict(r) if r.request.method == "POST" else r.continue_())
        cards.first.get_by_role("button", name="Book").click()
        dialog.get_by_role("button", name="Continue").click()
        confirm = dialog.get_by_role("button", name="Confirm booking")
        confirm.dblclick()
        expect(dialog.get_by_role("alert")).to_contain_text("no longer free")
        assert page.locator(".success").count() == 0, "success shown although the server refused"
        assert len(posts) == 1, f"double click sent {len(posts)} requests"
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        done("refused booking: one request, clear message, no success screen")

        page.unroute_all()
        page.get_by_role("button", name="Switch to light theme").click()
        assert page.evaluate("document.documentElement.dataset.theme") == "light"
        page.reload()
        expect(cards.first).to_be_visible()
        assert page.evaluate("document.documentElement.dataset.theme") == "light"
        page.get_by_role("button", name="Switch to dark theme").click()
        done("theme switch survives a reload")

        page.route("**/vehicles/*.webp", lambda r: r.abort())
        page.reload()
        expect(page.locator(".vcard .vphoto svg").first).to_be_visible()
        expect(page.locator(".vcard .vphoto img")).to_have_count(0)
        page.unroute_all()
        done("drawn fallback when photos can't load")

        calm = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce", storage_state=ctx.storage_state())
        ph = calm.new_page()
        ph.goto(a.url + "/")
        expect(ph.locator("article.vcard").first).to_be_visible()
        assert ph.evaluate("getComputedStyle(document.querySelector('.road-lane')).animationDuration") in ("1e-05s", "0.00001s")
        ph.locator("article.vcard").first.get_by_role("button", name="Book").click()
        box = ph.get_by_role("dialog").bounding_box()
        assert box["x"] >= 0 and box["width"] <= 390
        ph.get_by_role("button", name="Close").click()
        ph.get_by_role("button", name="Open menu").click()
        ph.get_by_role("link", name="My bookings").click()
        expect(ph.get_by_text("No bookings yet")).to_be_visible()
        done("phone with reduced motion: booking drawer fits, menu works, empty state")

        browser.close()
        assert not errors, errors
    print(f"\n{n}/{n} steps passed (customer portal-e2e-{tag}@example.com)")


if __name__ == "__main__":
    main()
