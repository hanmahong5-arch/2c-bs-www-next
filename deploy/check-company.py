"""Run against the static release without sending email or changing the clipboard."""

import csv
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright


def check_flow(page):
    home = page.url
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("#pilot-open")
    page.click("[data-goal=knowledge]")
    page.click("[data-boundary=cloud]")
    page.click("#pilot-flow")
    assert page.url.endswith("#flow")
    assert page.is_checked('input[name=layout][value=cloud]')
    assert not page.is_visible("#pilot")
    for width, mode, stop in ((320, "private", None), (390, "hybrid", "second"), (1440, "cloud", "first")):
        page.set_viewport_size({"width": width, "height": 850})
        page.click('.hero a[href="#flow"]')
        page.click(f'input[name=layout][value={mode}] + span')
        assert page.is_visible("#cloud-label") == (mode != "private")
        assert page.locator("#route").evaluate("el => el.getAnimations({subtree:true}).length") == 0
        page.click("#flow-toggle")
        assert page.get_attribute("#flow", "data-stop") == stop
        assert page.locator(".halt:visible").count() == int(bool(stop))
        assert "已断开" in page.inner_text("#flow-state")
        assert page.evaluate("document.documentElement.scrollWidth") == width
        page.click("#flow-toggle")
        assert page.locator(".halt:visible").count() == 0
        assert "已连接" in page.inner_text("#flow-state")
        page.click("#flow-plan")
        assert page.input_value("#environment") == mode
        assert page.input_value("#usecase") == "knowledge"
    page.select_option("#environment", "undecided")
    page.goto(home)


def check_pilot(page):
    home = page.url
    dialog = page.locator("#pilot")
    page.set_viewport_size({"width": 320, "height": 568})
    page.locator("#pilot-open").press("Enter")
    page.click("[data-goal=models]")
    page.click("[data-boundary=private]")
    page.click("#pilot-back")
    assert page.locator("#pilot-limits").is_visible()
    page.click("#pilot-back")
    page.keyboard.press("Escape")
    assert not dialog.is_visible()
    assert page.evaluate("document.activeElement.id") == "pilot-open"
    assert page.input_value("#usecase") == "knowledge"
    page.click("#pilot-open")
    page.click("#pilot-skip")
    assert not dialog.is_visible() and page.url.endswith("#plan")
    page.locator(".task input").first.check()
    for index, goal in enumerate(("support", "models", "knowledge")):
        page.set_viewport_size({"width": (320, 390, 1440)[index], "height": 660})
        for boundary in ("private", "hybrid", "cloud", "undecided"):
            page.click("#pilot-open")
            page.click(f"[data-goal={goal}]")
            page.click(f"[data-boundary={boundary}]")
            assert dialog.evaluate("d => d.scrollWidth === d.clientWidth")
            assert page.get_attribute("#pilot-practice", "href") == "practice.html#" + goal
            assert page.inner_text("#pilot-evidence")
            page.click("#pilot-apply")
            assert not dialog.is_visible()
            assert page.input_value("#usecase") == goal
            assert page.input_value("#environment") == boundary
            assert page.locator(".task input").count() == 8
    assert page.locator(".task input").first.is_checked()
    page.locator(".task input").first.uncheck()
    page.goto(home)


def check_transfer(browser, url):
    source = browser.new_page()
    target = browser.new_page(viewport={"width": 390, "height": 860})
    for page in (source, target):
        page.set_default_timeout(7000)
        page.goto(url, timeout=35000)
        page.locator("#lab").wait_for()
    for mode in ("lost", "missing", "unknown"):
        source.select_option("#scenario", mode)
        source.click("#advance")
        source.locator("#snapshot").wait_for()
        assert ("3 张" if mode == "missing" else "4 张") in source.inner_text("#direct")
        source.focus("#tries")
        source.keyboard.press("End")
        assert ("6 张" if mode == "missing" else "7 张") in source.inner_text("#direct")
        assert "1 张" in source.inner_text("#verify")
        assert source.inner_text("#submits") == "1"
        source.keyboard.press("Home")
        source.keyboard.press("ArrowRight")
        source.keyboard.press("ArrowRight")
        with source.expect_download() as saved:
            source.click("#snapshot")
        path = saved.value.path()
        data = json.loads(path.read_bytes())
        def upload(record):
            target.set_input_files("#file", {
                "name": "lab.json", "mimeType": "application/json",
                "buffer": json.dumps(record).encode()
            })
        upload(dict(data, writes=8))
        target.get_by_text("无法读取", exact=False).wait_for()
        upload(data)
        target.click("#cancel")
        assert target.inner_text("#key") != data["key"]
        for _ in range(2):
            upload(data)
            target.click("#confirm")
            target.locator('dialog[aria-labelledby="import-title"]').wait_for(state="hidden")
            assert target.inner_text("#key") == data["key"]
            assert target.inner_text("#writes") == "1"
        target.reload(timeout=35000)
        target.locator("#lab").wait_for()
        assert target.inner_text("#key") == data["key"]
        target.click("#advance")
        if mode != "lost":
            target.get_by_text("已确认未送达" if mode == "missing" else "无法回查，暂停派单", exact=True).wait_for()
            target.click("#advance")
        target.get_by_text("已完成，只建了一张工单", exact=True).wait_for()
        upload(data)
        target.get_by_text("本机已有更新", exact=False).wait_for()
        assert target.inner_text("#count") == "1"
        assert target.evaluate("document.documentElement.scrollWidth") == 390
    source.close()
    target.close()


def check_finder(page):
    home = page.url
    query = page.locator("#find-input")
    dialog = page.locator("#finder")
    entries = dialog.locator(".found")
    for width in (1440, 1181, 981, 901, 390, 320):
        page.set_viewport_size({"width": width, "height": 860})
        page.locator("#find-open").click()
        assert query.evaluate("el=>el===document.activeElement")
        assert entries.count() == 6
        assert dialog.evaluate("el=>el.scrollWidth===el.clientWidth")
        for text, url in (("下载 Switch", "downloads.html#switch"), ("怎么计费", "products.html"),
                          ("费用测算", "cost.html"), ("恢复演练", "durable.html"),
                          ("Switch MCP", "https://docs.ailurus.top/switch/mcp-servers")):
            query.fill(text)
            assert entries.first.get_attribute("href") == url, text
        query.fill("不存在的产品123")
        assert entries.count() == 0
        page.locator("#find-suggest button").first.click()
        assert entries.count() > 0
        query.press("Escape")
        assert not dialog.is_visible()
        assert page.locator("#find-open").evaluate("el=>el===document.activeElement")
    page.keyboard.press("Control+k")
    query.fill("下载Switch")
    query.dispatch_event("keydown", {"key": "Enter", "isComposing": True})
    assert dialog.is_visible()
    query.press("ArrowDown")
    assert entries.first.evaluate("el=>el===document.activeElement")
    page.keyboard.press("Enter")
    page.wait_for_url("**/downloads.html#switch")
    page.goto(home)
    page.locator("#find-open").tap()
    query.fill("验收清单")
    query.press("Enter")
    page.wait_for_url("**/#plan" if home.endswith("/") else "**/index.html#plan")
    assert not dialog.is_visible()
    page.goto(home)
    page.set_viewport_size({"width": 1280, "height": 900})


def check_recovery(page):
    home = page.url
    page.locator('a[href="durable.html"]').click()
    page.wait_for_url("**/durable.html")
    page.locator("#lab").wait_for()
    for mode, width in (("lost", 1440), ("missing", 390), ("unknown", 320)):
        page.set_viewport_size({"width": width, "height": 850})
        page.select_option("#scenario", mode)
        page.click("#restart")
        page.click("#advance")
        page.get_by_text("回执缺失，任务中断", exact=True).first.wait_for()
        key = page.inner_text("#key")
        page.reload()
        page.locator("#lab").wait_for()
        assert page.locator("#scenario").input_value() == mode
        page.wait_for_function("k=>document.querySelector('#key').textContent===k", arg=key)
        assert page.inner_text("#writes") == "1"
        assert page.inner_text("#count") == "待核实"
        assert page.evaluate("document.documentElement.scrollWidth") == width
        page.click("#repeat")
        page.wait_for_function("document.querySelector('#submits').textContent==='4'")
        page.click("#advance")
        if mode != "lost":
            page.locator("#title").get_by_text("已确认未送达" if mode == "missing" else "无法回查，暂停派单").wait_for()
            assert page.inner_text("#writes") == "1"
            page.click("#advance")
        page.locator("#advance").get_by_text("导出演练记录").wait_for()
        page.click("#repeat")
        page.wait_for_function("document.querySelector('#submits').textContent==='7'")
        assert page.inner_text("#count") == "1"
        with page.expect_download() as export:
            page.click("#advance")
        record = json.loads(export.value.path().read_text(encoding="utf8"))
        assert record["writes"] == (2 if mode == "missing" else 1)
        assert record["key"] == key and record["ticket"] == "WO-" + key[4:]
        assert record["simulation"] and record["phase"] == "done"
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(home)


def check_library(page):
    home = page.url
    page.locator('.links > a[href="library.html"]').click()
    page.wait_for_url("**/library.html")
    assert page.locator('#list a[href^="https://docs.ailurus.top/"]').count() == 30
    page.locator("#query").fill("switch MCP")
    assert page.locator("#list a:visible").count() == 1
    page.get_by_role("button", name="回放").click()
    page.locator("#reset").click()
    assert page.locator("#list a:visible").count() == 44
    page.locator(".feature").click()
    page.wait_for_url("**/reports.html#recovery")
    assert page.locator("#recovery li:visible").count() == 12
    page.goto(page.url.split("#")[0])
    page.reload()
    assert page.locator("#joint").is_visible()
    for width in (1440, 390, 320):
        page.set_viewport_size({"width": width, "height": 850})
        for key in ("joint", "recovery", "service", "outcomes", "suite", "tickets"):
            page.locator(f'aside a[href="#{key}"]').click()
            page.locator(f"#{key}").wait_for(state="visible")
            assert page.locator("article:visible").count() == 1
            assert page.evaluate("document.documentElement.scrollWidth") == width
        for index, value in enumerate((2562, 4844, 2855, 2643)):
            page.select_option("#ticket", index=index)
            assert page.locator("#tickets .stage:visible em").last.inner_text() == f"{value} ms"
    page.set_viewport_size({"width": 1280, "height": 900})
    page.goto(home)


def check_guides(page):
    home = page.url
    for width in (1440, 901, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 800})
        page.locator('.hero a[href="guides.html"]').click()
        page.wait_for_url("**/guides.html")
        for name in ("switch", "creator", "learn", "stories", "rates", "cost"):
            page.locator(f'.contents a[href="#{name}"]').click()
            guide = page.locator(f"#{name}")
            assert guide.locator("li").count() == 3
            guide.locator(".shot img").evaluate("img => img.decode()")
            guide.locator(".shot").press("Enter")
            assert page.locator('dialog[aria-labelledby="caption"]').is_visible()
            assert page.locator("dialog img").get_attribute("src").endswith(
                guide.locator(".shot").get_attribute("href"))
            page.keyboard.press("Escape")
            assert not page.locator('dialog[aria-labelledby="caption"]').is_visible()
            assert guide.locator(".shot").evaluate("el=>el===document.activeElement")
            assert page.evaluate("document.documentElement.scrollWidth") == width
        page.locator("#switch figcaption a").tap()
        page.locator("#previous").click()
        assert page.inner_text("#position") == "6 / 6"
        page.keyboard.press("ArrowLeft")
        assert page.inner_text("#position") == "5 / 6"
        assert page.get_attribute("dialog img", "src").endswith("guide-rates.png")
        page.locator("dialog img").evaluate("img=>img.decode()")
        page.click("#fit")
        assert page.locator(".viewport").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        page.click("#next")
        page.click("#next")
        assert page.inner_text("#position") == "1 / 6"
        page.click("#close")
        page.locator("#switch .cta").click()
        page.wait_for_url("**/downloads.html#switch")
        page.locator('#switch a[href="guides.html#switch"]').click()
        page.wait_for_url("**/guides.html#switch")
        page.goto(home)


def check_downloads(page):
    home = page.url
    for width in (1440, 901, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 800})
        page.locator('.links > a[href="downloads.html"]').click()
        page.wait_for_url("**/downloads.html")
        assert page.locator(".products a[data-bytes]:visible").count() == 2
        assert page.locator("#lumen a[data-bytes]:visible").count() == 4
        for product in ("switch", "lutu"):
            page.locator(f'.shortcuts a[href="#{product}"]').click()
            page.locator(f"#{product} summary").press("Enter")
            assert page.locator(f"#{product} .extra").first.is_visible()
        assert page.locator("a[data-bytes]:visible").count() == 9
        assert page.evaluate("document.documentElement.scrollWidth") == width
        assert page.locator('#lumen a[href*="/releases/tag/"]').get_attribute("href").startswith("https://github.com/")
        page.locator("#lumen summary").press("Enter")
        assert page.locator("#lumen pre").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth") == width
        with page.expect_download() as download:
            page.locator("#tools [download]").click()
        assert download.value.suggested_filename == "ai-project-v1.xlsx"
        page.goto(home)
    page.add_init_script("Object.defineProperty(navigator,'userAgent',{value:'Android',configurable:true})")
    page.locator('.hero a[href="downloads.html"]').click()
    assert page.locator(".products article").first.get_attribute("id") == "lutu"
    page.locator('a[href="index.html#plan"]').click()
    page.wait_for_url("**/index.html#plan")
    page.goto(home)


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


def check_practice(page):
    home = page.url
    for case, keys in (("knowledge", [1, 2, 0]), ("support", [2, 0, 1]), ("models", [0, 1, 2])):
        page.locator(f'.choices-list a[href="#case-{case}"]').click()
        page.locator(f'a[href="practice.html#{case}"]').click()
        assert page.locator(".tabs [aria-current]").get_attribute("href") == "#" + case
        for index, key in enumerate(keys):
            page.set_viewport_size({"width": (320, 800, 1440)[index], "height": 800})
            options = page.locator(".options button")
            options.nth(key if index else (key + 1) % 3).tap()
            assert options.first.is_disabled()
            assert options.nth(key).inner_text() in page.locator("#verdict").inner_text()
            assert ("判断一致" in page.locator("#verdict").inner_text()) == bool(index)
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            page.click("#next")
        assert "2 项判断" in page.locator("#report").inner_text()
        assert page.locator("#report article").count() == 3
        page.click("#retry")
        assert page.locator(".options button").first.is_enabled()
        page.click("#back")
        assert page.locator("#case-" + case).is_visible()
    page.goto(home)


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
    page.set_default_navigation_timeout(45000)
    errors = []
    page.on("pageerror", lambda error: errors.append(error))
    page.goto(Path(__file__).resolve().with_name("company").joinpath("index.html").as_uri())
    page.locator(".engraving").evaluate("img => img.decode()")
    assert page.locator(".lineup a").evaluate_all(
        "links => links.map(link => link.getAttribute('href'))"
    ) == ["products.html#newhub", "switch.html", "forge.html"]
    check_finder(page)
    check_transfer(browser, page.url.replace("index.html", "durable.html"))
    check_recovery(page)
    check_library(page)
    check_flow(page)
    check_pilot(page)
    check_guides(page)
    check_downloads(page)
    check_costs(page)
    check_practice(page)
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
