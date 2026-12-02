"""Opens every page as admin and customer, on desktop and phone, in both themes. Saves screenshots to e2e/screens/tour/
and fails on console errors, failed requests, broken images, sideways scrolling or an error box.

    python e2e/visual_tour.py --email admin@rido.in --password <admin pw> [--url http://localhost:5173] [--only dashboard,vehicles]
"""
import argparse
import random
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")
OUT = Path(__file__).parent / "screens" / "tour"
OUT.mkdir(parents=True, exist_ok=True)

ADMIN = ["/", "/rentals", "/vehicles", "/customers", "/payments", "/maintenance", "/reports", "/ai/assistant", "/ai/search",
         "/ai/recommend", "/ai/pricing", "/ai/insights", "/settings", "/credits"]
CUSTOMER = ["/", "/my-bookings", "/assistant", "/search", "/recommend"]
SIZES = {"desktop": (1440, 900), "tablet": (820, 1100), "phone": (390, 844)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5173")
    ap.add_argument("--email", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    only = {x for x in a.only.split(",") if x}
    problems: list[str] = []
    seen = 0
    tag = f"{random.randint(0, 9999):04d}"

    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        for role, paths in (("admin", ADMIN), ("customer", CUSTOMER)):
            ctx = b.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            here = {"at": ""}
            page.on("console", lambda m: m.type == "error" and problems.append(f"{here['at']}: console: {m.text[:200]}"))
            page.on("pageerror", lambda e: problems.append(f"{here['at']}: exception: {str(e)[:200]}"))
            page.on("response", lambda r: r.status >= 400 and problems.append(f"{here['at']}: HTTP {r.status} {r.url}"))
            page.goto(a.url + "/login")
            if role == "admin":
                page.screenshot(path=OUT / "login-desktop.png")
                page.get_by_label("Email").fill(a.email)
                page.get_by_label("Password").fill(a.password)
                page.get_by_role("button", name="Sign in").click()
            else:
                page.goto(a.url + "/register")
                for label, val in (("Full name", f"Portal E2E {tag}"), ("Email", f"portal-e2e-{tag}@example.com"), ("Phone", "+91 9876501234"),
                                   ("Driving licence no.", f"TS09TOUR{tag}"), ("Password", f"portal-{tag}-pass")):
                    page.get_by_label(label).fill(val)
                page.get_by_role("button", name="Create account").click()
            page.get_by_role("button", name="Sign out").wait_for()
            for size, (w, h) in SIZES.items():
                page.set_viewport_size({"width": w, "height": h})
                for theme in (("dark", "light") if size == "desktop" else ("dark",)):
                    page.evaluate("t => localStorage.setItem('rido.theme', t)", theme)
                    for path in paths:
                        name = path.strip("/").replace("/", "-") or ("dashboard" if role == "admin" else "browse")
                        if only and name not in only:
                            continue
                        here["at"] = f"{role} {name} {size} {theme}"
                        page.goto(a.url + path)
                        page.wait_for_load_state("networkidle", timeout=90000)
                        page.locator("h1").first.wait_for()
                        page.locator("[aria-label=Loading]").first.wait_for(state="detached", timeout=30000)
                        page.wait_for_timeout(1300)
                        if page.locator(".alert-error").count():
                            problems.append(f"{here['at']}: error box: {page.locator('.alert-error').first.inner_text()[:120]}")
                        if page.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                            problems.append(f"{here['at']}: scrolls sideways ({page.evaluate('document.documentElement.scrollWidth')}px)")
                        page.evaluate("async () => { for (let y = 0; y < document.body.scrollHeight; y += 700) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); } scrollTo(0, 0); }")
                        page.wait_for_timeout(250)
                        broken = page.evaluate("[...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.src)")
                        if broken:
                            problems.append(f"{here['at']}: broken images {broken}")
                        page.screenshot(path=OUT / f"{role}-{name}-{size}-{theme}.png", full_page=size != "desktop" or name in ("dashboard", "ai-insights"))
                        seen += 1
            ctx.close()
        b.close()
    for x in dict.fromkeys(problems):
        print("PROBLEM", x)
    print(f"{seen} page views, {len(set(problems))} problems (test customer portal-e2e-{tag}@example.com)")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
