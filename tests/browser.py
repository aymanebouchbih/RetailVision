"""Run with both services available and Chrome installed."""

import time

from playwright.sync_api import sync_playwright

names = [
    "Overview",
    "Sales",
    "Products",
    "Customers",
    "Geography",
    "Retention",
    "Cancellations",
    "Quality",
    "Reports",
]
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    errors = []
    page.on("pageerror", lambda error: errors.append((page.url, error.stack)))
    page.on(
        "console", lambda msg: errors.append(msg.text) if msg.type == "error" else None
    )
    page.set_default_timeout(60000)
    for name in names:
        start = time.monotonic()
        with page.expect_response(
            lambda r, name=name: "/dashboard?page=" + name + "&" in r.url
        ) as result:
            if name == "Overview":
                page.goto("http://localhost:3000")
            else:
                page.locator('nav a[href="#' + name + '"]').click()
        assert result.value.ok, (name, result.value.status)
        page.locator(".gridMain section").first.wait_for()
        print(name, round(time.monotonic() - start, 2), flush=True)
        if name not in ["Quality", "Reports"]:
            page.locator(".chart svg").first.wait_for()
        page.wait_for_timeout(850)
        page.screenshot(path=f"docs/screens/{name}.png")
        for width in (768, 390):
            page.set_viewport_size({"width": width, "height": 844})
            page.wait_for_timeout(350)
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), (name, width)
            if width == 390:
                page.screenshot(path=f"docs/screens/{name}-mobile.png")
        page.set_viewport_size({"width": 1440, "height": 1000})
    page.get_by_label("Switch theme").click()
    page.get_by_label("Market", exact=True).select_option("France")
    page.locator(".gridMain section").first.wait_for()
    page.get_by_text("Overview", exact=True).first.click()
    page.locator(".atlas .chart svg").wait_for()
    page.wait_for_timeout(700)
    page.screenshot(path="docs/screens/Light.png")
    page.get_by_label("Fullscreen Net revenue trend").click()
    page.keyboard.press("Escape")
    page.get_by_label("Reset filters").click()
    browser.close()
    assert not errors, errors
