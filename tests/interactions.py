"""Smoke test the live filtered journey, including the exported file headers."""

from playwright.sync_api import sync_playwright, expect
from pathlib import Path

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1360, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(error.stack))
    page.set_default_timeout(60000)
    expect.set_options(timeout=60000)
    page.goto("http://localhost:3000/#Products")
    search = page.get_by_placeholder("Search…")
    expect(search).to_be_visible()
    expect(page.locator("tbody tr")).to_have_count(10)
    first = page.locator("tbody tr").first
    sku = first.locator("td").nth(1).inner_text()
    page.get_by_label("Next page").click()
    expect(first.locator("td").nth(1)).not_to_have_text(sku)
    search.fill(sku)
    expect(first.locator("td").nth(1)).to_have_text(sku)
    first.click()
    expect(page.get_by_text("SKU " + sku, exact=True)).to_be_visible()
    expect(page.locator("tbody tr")).to_have_count(1)
    page.get_by_label("Reset filters").click()
    expect(page.locator("tbody tr")).to_have_count(10)
    page.get_by_label("Market", exact=True).select_option("Germany")
    page.locator(".filters > button").first.click()
    page.get_by_role("button", name="1M", exact=True).click()
    page.locator('nav a[href="#Reports"]').click()
    page.locator("a[href*='/export/pdf']").wait_for()
    for fmt, magic in [("pdf", b"%PDF"), ("csv", b"\xef\xbb\xbfday"), ("xlsx", b"PK")]:
        link = page.locator(f"a[href*='/export/{fmt}']")
        assert "country=Germany" in link.get_attribute("href")
        with page.expect_download() as download:
            link.click()
        assert Path(download.value.path()).read_bytes().startswith(magic)
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_label("Toggle navigation").click()
    page.locator('nav a[href="#Overview"]').click()
    expect(page.get_by_label("Market", exact=True)).to_have_value("Germany")
    page.locator(".atlas .chart svg").wait_for()
    browser.close()
    assert not errors, errors
    print(
        "Pagination, search, item scope, period, market, exports, mobile navigation passed"
    )
