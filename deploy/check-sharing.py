"""Verify static link previews and the guide step links, locally or on public HTTPS.

The clipboard is mocked inside an isolated tab. No system clipboard reads or writes.
"""

import json
from pathlib import Path
import sys
from urllib.parse import urljoin
from urllib.request import urlopen
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright

SITE = Path(__file__).resolve().with_name("company")
ROOT = "https://www.ailurus.top/"
GUIDES = ("switch", "forge", "kova", "memorus", "lux")
STEPS = ("one", "two", "three")
CLIPBOARD = """Object.defineProperty(navigator, 'clipboard', {value: {
  writeText: async link => {
    if (window.denyCopy) throw new Error('clipboard unavailable');
    if (window.pauseCopy) await new Promise(resolve => window.completeCopy = resolve);
    window.copiedLink = link;
  }
}})"""


def check_previews(browser, base):
    with urlopen(base + "robots.txt", timeout=45) as response:
        assert f"Sitemap: {ROOT}sitemap.xml" in response.read().decode().splitlines()
    with urlopen(base + "sitemap.xml", timeout=45) as response:
        sitemap = ElementTree.parse(response)
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    pages = [el.text for el in sitemap.findall(f"{ns}url/{ns}loc")]
    assert len(pages) == len(set(pages)) and ROOT in pages
    assert set(pages) == {ROOT + ("" if p.stem == "index" else p.name)
                          for p in SITE.glob("*.html") if p.stem != "founder"}
    page = browser.new_page(java_script_enabled=False, reduced_motion="reduce")
    covers = []
    loaded = []
    page.on("request", lambda req: loaded.append(req.url))
    for url in pages:
        path = url.removeprefix(ROOT)
        page.goto(base + (path or "index.html"), wait_until="domcontentloaded")
        assert page.locator('link[rel=canonical]').get_attribute("href") == url
        def prop(name):
            return page.locator(f'meta[property="og:{name}"]').get_attribute("content")
        assert prop("url") == url and prop("title") == page.title()
        assert prop("description") == page.locator('meta[name=description]').get_attribute("content")
        assert prop("image:width") == "1200" and prop("image:height") == "630"
        assert prop("image:type") == "image/jpeg" and prop("image:alt")
        assert prop("image").startswith(ROOT + "preview/")
        covers.append(urljoin(base, prop("image").removeprefix(ROOT)))
        if url == ROOT:
            company = json.loads(page.locator('script[type="application/ld+json"]').text_content())
            assert company["url"] == ROOT and company["name"] in page.inner_text("body")
    assert not [link for link in loaded if "/preview/" in link]
    assert len(covers) == len(set(covers)) == len(pages)
    page.close()
    # Decode independently. The pages themselves never fetch their preview art.
    page = browser.new_page()
    for image in covers:
        response = page.goto(image)
        if base.startswith("https:"):
            assert response.ok and response.headers["content-type"].startswith("image/jpeg")
        dimensions = page.locator("img").evaluate("async i => {await i.decode();return [i.naturalWidth,i.naturalHeight]}")
        assert dimensions == [1200, 630], (image, dimensions)
    page.close()
    print("Verified sitemap, static metadata and", len(covers), "decoded covers", flush=True)


def check_steps(browser, base):
    page = browser.new_page()
    page.add_init_script(CLIPBOARD)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    for width in (320, 390, 901, 1440):
        page.set_viewport_size({"width": width, "height": 860})
        for slug in GUIDES:
            url = f"{base}{slug}.html?campaign=ignored"
            copy = page.locator(".step-share button")
            status = page.locator(".step-share [role=status]")
            fallback = page.locator(".step-share textarea")
            for index, case in enumerate(STEPS, 1):
                page.goto(f"{url}#demo-{index}")
                expect(page.locator(f"#{case}")).to_be_checked()
                expect(page.locator(".reading p:visible")).to_have_attribute("data-case", str(index))
                intro = page.locator(".step-intro")
                assert intro.is_visible() == (width <= 860)
                assert page.inner_text("#product") in intro.text_content()
                page.wait_for_function("""() => {
                  const demo = document.querySelector('#demo').getBoundingClientRect();
                  const nav = document.querySelector('header').getBoundingClientRect();
                  return demo.top >= nav.bottom - 1 && demo.top <= 100;
                }""", timeout=5000)
                link = f"{ROOT}{slug}.html#demo-{index}"
                page.evaluate("window.denyCopy = false")
                copy.press("Enter")
                expect(status).to_have_text("链接已复制")
                assert page.evaluate("window.copiedLink") == link
                page.evaluate("window.denyCopy = true")
                copy.press("Enter")
                expect(fallback).to_be_focused()
                expect(fallback).to_have_value(link)
                assert fallback.evaluate("e => e.value === e.value.slice(e.selectionStart, e.selectionEnd)")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.goto(url + "#demo-2")
            page.evaluate("location.hash = '#demo-3'")
            expect(page.locator("#three")).to_be_checked()
            page.go_back()
            expect(page.locator("#two")).to_be_checked()
            # A late clipboard result must not describe a different step.
            page.evaluate("window.denyCopy = false; window.pauseCopy = true")
            copy.press("Enter")
            page.locator("#two").press("ArrowRight")
            expect(page.locator("#three")).to_be_checked()
            assert page.url == url + "#demo-3"
            page.evaluate("window.completeCopy(); window.pauseCopy = false")
            expect(status).to_have_text("")
            expect(fallback).to_be_hidden()
            page.go_forward()
            expect(page.locator("#three")).to_be_checked()
            page.locator('a[href="#start"]').click()
            page.locator('label[for="one"]').click()
            assert page.url == url + "#start"
            page.go_back()
            expect(page.locator("#three")).to_be_checked()
            if width <= 860:
                intro.click()
                expect(intro).to_be_hidden()
                assert page.url == url + "#product"
                expect(page.locator("#product")).to_be_in_viewport()
    assert not errors, errors
    page.close()
    basic = browser.new_page(java_script_enabled=False)
    for slug in GUIDES:
        basic.goto(f"{base}{slug}.html#demo-3")
        assert basic.locator(".step-share").count() == 0
        basic.locator('label[for="two"]').click()
        expect(basic.locator(".reading p:visible")).to_have_attribute("data-case", "2")
    basic.close()
    print("Verified 60 step links, clipboard fallback, history, keyboard and no-JS controls")


if __name__ == "__main__":
    base = (sys.argv[1] if len(sys.argv) > 1 else SITE.as_uri()).rstrip("/") + "/"
    if not base.startswith(("file://", "https://")):
        raise SystemExit("Use a local file URI or an HTTPS site root")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        check_previews(browser, base)
        check_steps(browser, base)
        browser.close()
