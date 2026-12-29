"""Exercise the interactive and static knowledge-base views over HTTP."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from threading import Thread
from playwright.sync_api import sync_playwright


def check(browser, root):
    for static in (False, True):
        page = browser.new_page(reduced_motion="reduce", viewport={"width": 1440, "height": 960})
        errors = []
        page.on("pageerror", lambda e: errors.append(e))
        if static:
            page.add_init_script("HTMLCanvasElement.prototype.getContext=()=>null")
        page.goto(root + "/index.html")
        page.locator(".model-link").click()
        page.wait_for_url("**/atlas.html")
        if static:
            assert page.locator("canvas").is_hidden()
        else:
            page.locator("canvas").wait_for(timeout=35000)
            assert not page.is_checked("#motion")
            page.locator("#right").click()
            page.locator("#home").click()
        for i,width in enumerate((1440,390,320)):
            page.set_viewport_size({"width": width, "height": 900})
            page.locator(".step").nth(i).click()
            assert page.locator("article:visible").count() == 1
            assert page.locator(f"#part{i+1}").is_visible()
            assert page.evaluate("document.documentElement.scrollWidth") == width
            if static:
                page.locator("#still").evaluate("e=>e.decode()")
                assert page.locator("#still").get_attribute("src") == f"atlas-{i+1}.webp"
        if not static:
            page.locator("canvas").evaluate("e=>e.getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()")
            page.locator("#still").wait_for()
            page.locator("#still").evaluate("e=>e.decode()")
        assert not errors, errors
        page.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
    if len(sys.argv) > 1:
        check(browser, sys.argv[1])
    else:
        site = Path(__file__).resolve().with_name("company")
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(site))) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            check(browser, f"http://127.0.0.1:{server.server_port}")
            server.shutdown()
    browser.close()
print("Atlas checks passed")
