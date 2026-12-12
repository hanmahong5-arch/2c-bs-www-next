"""Run against the static release without sending email or changing the clipboard."""

import csv
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright


def check_costs(page):
    page.locator('.hero a[href="cost.html"]').click()
    page.wait_for_url("**/cost.html")
    for width in (1440, 961, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 940})
        assert page.evaluate("document.documentElement.scrollWidth") == width
    for months in (3, 12, 24, 36):
        page.locator(f'input[value="{months}"] + span').click()
        with page.expect_download() as export:
            page.click("#download")
        with export.value.path().open(encoding="utf-8-sig", newline="") as source:
            rows = list(csv.reader(source))
        assert len(rows) == 4
        for row, initial, monthly in zip(rows[1:], (36000, 3000, 15000), (3000, 5500, 4250)):
            assert row[0] == "含演示数据"
            assert int(row[2]) == months
            total = initial + monthly * months
            assert float(row[8]) == total
            assert abs(float(row[10]) - total / (months * 1000)) < 1e-8
            assert f"{total:,.2f}" in page.locator("#chart").inner_text()
    page.fill("#tasks", "0")
    assert page.locator("#chart").inner_text().count("暂无单项成本") == 3
    first = page.locator("#costs input").first
    first.fill("")
    assert "待补充" in page.locator("#chart").inner_text()
    assert "仅比较已填齐的方案" in page.locator("#summary").inner_text()
    for bad in ("-5", "1e5", "2.309", "=1+2"):
        first.fill(bad)
        assert page.locator("#download").is_disabled()
    first.fill("0.01")
    assert page.locator("#download").is_enabled()
    page.click("#clear")
    assert page.locator("#download").is_disabled()
    page.click("#undo")
    assert first.input_value() == "0.01"
    page.click("#sample")
    assert first.input_value() == "36000"
    page.go_back()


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
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    page.goto(Path(__file__).resolve().with_name("company").joinpath("index.html").as_uri())
    check_costs(page)
    for layer, scene in (("middle", "access"), ("lower", "ops"), ("upper", "connect")):
        page.locator(f".{layer} .number").tap()
        assert page.locator(f"article.{scene}").is_visible()
        assert page.locator(f"#{scene}").is_checked()
    page.locator("#connect").press("ArrowRight")
    assert page.locator("article.access").is_visible()
    for width in (1440, 1280, 1101, 1024, 901, 768, 650, 390, 320):
        page.set_viewport_size({"width": width, "height": 940})
        lines = page.locator("h1").evaluate("el => el.offsetHeight / parseFloat(getComputedStyle(el).lineHeight)")
        assert round(lines) == 2, width
        if width <= 900:
            page.locator(".mobile-index summary").click()
            page.locator('.mobile-index a[href="#plan"]').click()
            assert not page.locator(".mobile-index").evaluate("node => node.open")
        else:
            page.locator('.links > a[href="#plan"]').click()
        assert page.evaluate("document.documentElement.scrollWidth") == width
    for case in ("support", "models", "knowledge"):
        page.locator(f'.choices-list a[href="#case-{case}"]').click()
        assert page.locator(".story:visible").count() == 1
        page.locator(f'[data-case="{case}"]').click()
        assert page.locator("#usecase").input_value() == case
    for environment in ("private", "hybrid", "cloud"):
        page.locator(f'[data-env="{environment}"]').click()
        assert page.locator("#environment").input_value() == environment
    with page.expect_download() as workbook:
        page.locator("#resources [download]").click()
    assert workbook.value.path().read_bytes() == Path(__file__).resolve().with_name("company").joinpath("ai-project-v1.xlsx").read_bytes()
    names = set()
    for scenario in range(3):
        page.select_option("#usecase", index=scenario)
        for environment in range(4):
            page.select_option("#environment", index=environment)
            names.add(check_plan(page))
    assert len(names) == 12
    page.reload()
    assert page.locator("#usecase").input_value() == "models"
    assert page.locator("#environment").input_value() == "hybrid"
    assert page.locator(".task input").first.is_checked()
    page.click("#reset")
    assert not page.locator(".task input").first.is_checked()
    page.click("#undo")
    assert page.locator(".task input").first.is_checked()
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
    page.add_init_script("Object.defineProperty(window, 'sessionStorage', {get(){throw Error('unavailable')}})")
    page.reload()
    assert "无法保存" in page.locator("#storage-note").inner_text()
    check_plan(page)
    assert not errors, errors
    browser.close()
