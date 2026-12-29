"""Browser regressions for task search on the home page and public guides."""

import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect, sync_playwright

SITE = Path(__file__).resolve().with_name("company")
PAGES = ("index", "products", "downloads", "guides", "switch", "forge", "kova", "memorus",
         "lux", "library", "atlas", "cost", "practice", "durable", "about", "privacy", "terms")
SPLIT = {"cost", "durable", "practice"}
WIDTHS = (320, 390, 901, 1440)


class LocalPage(SimpleHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        if str(code).startswith(("4", "5")):
            self.server.missing.add((self.path, int(code)))


@contextmanager
def site_root(remote):
    if remote:
        if not remote.startswith("https://"):
            raise SystemExit("Provide an HTTPS root, or omit the URL to test the local site")
        yield remote.rstrip("/") + "/"
        return
    # The interactive atlas fetches a model, which requires an HTTP origin in WebKit.
    handler = partial(LocalPage, directory=str(SITE))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        server.missing = set()
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            worker.join()
        assert not server.missing, server.missing


def focused(control):
    return control.evaluate("el=>el===el.getRootNode().activeElement")


def check_headers(page, base):
    opener = page.get_by_role("button", name="站内搜索", exact=True)
    dialog = page.locator("#finder")
    query = page.locator("#find-input")
    toggle = page.locator("#find-separate")
    for name in PAGES:
        page.goto(base + name + ".html")
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 800})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (name, width)
            expect(opener).to_be_visible()
            assert page.locator("nav").first.bounding_box()["height"] < 94, (name, width)
            opener.tap()
            assert focused(query)
            assert dialog.evaluate("d=>d.scrollWidth===d.clientWidth"), (name, width)
            assert toggle.evaluate("e=>getComputedStyle(e).opacity==='1'&&e.getBoundingClientRect().width>=16")
            assert toggle.is_checked() == (name in SPLIT)
            expected = 6 if name == "index" else 5
            assert dialog.locator(".found").count() == expected, name
            assert dialog.locator(".found").evaluate_all(
                "links=>links.every(a=>a.getAttribute('href')&&!a.getAttribute('href').includes('undefined'))")
            query.fill("请问 Switch 怎么下载？")
            assert dialog.locator(".found").first.get_attribute("href") == "downloads.html#switch"
            query.press("Escape")
            expect(dialog).to_be_hidden()
            assert focused(opener)
    print("Verified", len(PAGES) * len(WIDTHS), "header layouts, default destinations and focus return", flush=True)


def check_queries(page, base):
    page.goto(base + "switch.html#demo-2")
    page.keyboard.press("Control+k")
    query = page.locator("#find-input")
    first = page.locator("#find-results .found").first
    for text, url in (
        ("费用测算", "cost.html"), ("费用测算步骤", "guides.html#cost"),
        ("Switch 怎么用", "https://docs.ailurus.top/switch/usage"),
        ("在哪下载 Lumen", "downloads.html#lumen"),
        ("Ｌｕｍｅｎ在苹果电脑上怎么下载？", "downloads.html#lumen"),
        ("Switch 截图", "guides.html#switch"), ("怎么计费", "products.html"),
        ("验收清单", "index.html#plan"), ("Lumen CLI", "downloads.html#lumen")
    ):
        query.fill(text)
        assert first.get_attribute("href") == url, text
    query.fill("Switch 苹果电脑")
    assert not first.count()
    page.locator("#find-suggest button").first.click()
    assert focused(query) and first.count()
    query.fill("费用测算")
    query.dispatch_event("keydown", {"key": "Enter", "isComposing": True})
    assert focused(query)
    query.press("ArrowDown")
    assert focused(first)
    page.keyboard.press("Control+k")
    assert focused(query) and query.evaluate("e=>e.selectionEnd-e.selectionStart===e.value.length")
    query.press("Escape")
    assert page.is_checked("#two") and page.url.endswith("switch.html#demo-2")
    page.keyboard.press("Control+k")
    query.fill("验收清单")
    query.press("Enter")
    page.wait_for_url("**/index.html#plan")
    print("Verified natural queries, IME input, no platform substitution, keyboard and home anchors", flush=True)


def check_work(page, base):
    page.set_viewport_size({"width": 390, "height": 844})
    for name, prepare, selector in (
        ("cost.html#tokens", "#rate-sample", "#monthly"),
        ("practice.html", ".options button:first-child", "#next"),
        ("durable.html", "#restart", "#key")
    ):
        page.goto(base + name)
        page.click(prepare)
        if name.startswith("cost"):
            page.fill("#calls", "32109")
        if name.startswith("durable"):
            page.click("#advance")
        expect(page.locator(selector)).to_be_visible()
        previous = page.inner_text(selector)
        assert previous
        original = page.url
        requests = []
        def record(req):
            requests.append(req.url)
        page.on("request", record)
        page.keyboard.press("Control+k")
        page.fill("#find-input", "不应出现在网址中")
        page.fill("#find-input", "Switch 截图")
        assert page.is_checked("#find-separate")
        link = page.locator(".found").first
        assert link.get_attribute("target") == "_blank" and link.get_attribute("rel") == "noopener"
        with page.expect_popup() as next_tab:
            link.click()
        tab = next_tab.value
        tab.wait_for_url("**/guides.html#switch")
        tab.wait_for_load_state()
        assert tab.evaluate("window.opener===null")
        assert "?" not in tab.url
        tab.close()
        page.remove_listener("request", record)
        assert not requests, requests
        assert page.url == original and page.inner_text(selector) == previous
        if name.startswith("cost"):
            assert page.input_value("#calls") == "32109"
        page.keyboard.press("Control+k")
        page.locator("#find-separate").uncheck()
        assert page.locator(".found").first.get_attribute("target") is None
        page.keyboard.press("Escape")
    page.goto(base + "guides.html#switch")
    page.locator("#switch .shot").click()
    page.keyboard.press("Control+k")
    assert page.locator('dialog[aria-labelledby="caption"]').is_visible()
    assert not page.locator("#finder").is_visible()
    page.keyboard.press("Escape")
    print("Verified separate tabs, private queries, unchanged cost and exercise state, gallery dialog", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", help="Public HTTPS root. Defaults to a temporary loopback server.")
    parser.add_argument("--engine", choices=("chrome", "firefox", "webkit"), default="chrome")
    args = parser.parse_args()
    with site_root(args.root) as base, sync_playwright() as pw:
        browser = (pw.chromium.launch(channel="chrome") if args.engine == "chrome"
                   else getattr(pw, args.engine).launch())
        print("Engine", args.engine, browser.version, flush=True)
        page = browser.new_page(has_touch=True, reduced_motion="reduce")
        page.set_default_timeout(30000)
        page.set_default_navigation_timeout(60000)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        check_headers(page, base)
        check_queries(page, base)
        check_work(page, base)
        assert not errors, errors
        browser.close()
