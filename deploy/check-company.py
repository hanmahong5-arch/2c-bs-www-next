"""Run against the static release without sending email or changing the clipboard."""

import csv
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright


def check_plan(page):
    assert page.locator(".task").count() == 8
    assert page.locator("#progress").evaluate("el => el.value") == 0
    page.locator(".task").first.tap()
    assert page.locator("#progress").evaluate("el => el.value") == 1
    with page.expect_download() as download:
        page.locator("#export").click()
    with download.value.path().open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.reader(source))
    assert len(rows) == 9 and all(len(row) == 9 for row in rows)
    assert rows[1][4] == "已核对" and rows[2][4] == "待核对"
    assert all(row[6] == "" for row in rows[1:])
    assert rows[1][0] == page.locator("#plan-name").inner_text()
    return rows[1][0]


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome")
    page = browser.new_page(reduced_motion="reduce", has_touch=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    page.goto(Path(__file__).resolve().with_name("company").joinpath("index.html").as_uri())
    for width in (1440, 1024, 901, 768, 650, 390, 320):
        page.set_viewport_size({"width": width, "height": 940})
        page.locator('a[href="#plan"]').first.click()
        assert page.evaluate("document.documentElement.scrollWidth") == width
    names = set()
    for scenario in range(3):
        page.select_option("#usecase", index=scenario)
        for environment in range(4):
            page.select_option("#environment", index=environment)
            names.add(check_plan(page))
    assert len(names) == 12
    page.select_option("#usecase", index=0)
    page.select_option("#environment", index=0)
    assert page.locator(".task input").first.is_checked()
    page.click("#discuss")
    href = urlsplit(page.locator("#write").get_attribute("href"))
    body = parse_qs(href.query)["body"][0]
    assert body == page.locator("#draft").text_content()
    name = page.locator("#plan-name").inner_text()
    assert name in body and "已核对" not in body
    page.click("#remove-plan")
    assert name not in page.locator("#draft").text_content()
    assert not errors, errors
    browser.close()
