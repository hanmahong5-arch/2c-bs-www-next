"""Check encoded and decoded website payloads over HTTPS.

By default only the corporate site's listed static assets are fetched.
Use --legacy to also check the public New API web shell in an isolated guest tab.
No sign-in or form submission is required.
"""

import argparse
import gzip
from hashlib import sha256
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen


SITE = Path(__file__).resolve().with_name("company")
WWW = "https://www.ailurus.top"
LEGACY = "https://newapi.ailurus.top"
ASSETS = ("atlas-v1.js", "ailurus-v1.glb", "product-v1.css", "share-step-v1.js", "share-step-v1.css",
          "finder-v1.js")
VERSIONED = re.compile(r"/static/(?:js/(?:async/)?[A-Za-z0-9_-]+[.][a-f0-9]{10}[.]js"
                       r"|css/(?:async/)?[A-Za-z0-9_-]+[.][a-f0-9]{10}[.]css)")


def fetch(url, encoding):
    with urlopen(Request(url, headers={"Accept-Encoding": encoding}), timeout=60) as res:
        assert res.status == 200 and res.url == url, (res.status, res.url)
        actual = res.headers.get("Content-Encoding", "identity")
        assert actual == encoding, (url, encoding, actual)
        if actual == "gzip":
            assert "accept-encoding" in ",".join(res.headers.get_all("Vary", [])).lower(), url
        data = res.read()
        return gzip.decompress(data) if actual == "gzip" else data, len(data)


def summary(label, sizes):
    original = sum(raw for raw, compressed in sizes)
    transferred = sum(compressed for raw, compressed in sizes)
    assert original > transferred > 0
    print(f"{label}: {len(sizes)} bodies, {original:,} -> {transferred:,} bytes "
          f"({100 * (1 - transferred / original):.1f}% smaller)", flush=True)


def company():
    sizes = []
    for name in ASSETS:
        url = WWW + "/" + name
        raw, _ = fetch(url, "identity")
        decoded, encoded = fetch(url, "gzip")
        assert raw == decoded == (SITE / name).read_bytes(), name
        assert 0 < encoded < len(raw), name
        sizes.append((len(raw), encoded))
    summary("Company assets", sizes)


def legacy():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 390, "height": 844})
        started = time.monotonic()
        response = page.goto(LEGACY + "/", wait_until="commit", timeout=60000)
        assert response.ok and page.url == LEGACY + "/"
        page.wait_for_function("document.body && document.body.innerText.trim().length > 50", timeout=90000)
        elapsed = time.monotonic() - started
        entries = page.evaluate("""() => performance.getEntriesByType('resource')
          .filter(e => e.name.startsWith(location.origin + '/static/'))
          .map(e => [new URL(e.name).pathname, e.decodedBodySize, e.encodedBodySize])""")
        print(f"Guest page had visible text after {elapsed:.2f}s in this browser run", flush=True)
        browser.close()
    files = {name: (raw, encoded) for name, raw, encoded in entries if VERSIONED.fullmatch(name)}
    assert files and any(f.endswith(".js") for f in files) and any(f.endswith(".css") for f in files)
    assert all(0 < encoded < raw for raw, encoded in files.values() if raw >= 1024), files
    # Compare the largest bundle directly. Raw and gzip requests must resolve to the same release.
    largest = max(files, key=lambda name: files[name][0])
    plain, _ = fetch(LEGACY + largest, "identity")
    decoded, _ = fetch(LEGACY + largest, "gzip")
    assert plain == decoded and len(plain) == files[largest][0], largest
    print(largest, "SHA-256", sha256(plain).hexdigest(), flush=True)
    summary("New API versioned JS and CSS", list(files.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true")
    args = parser.parse_args()
    company()
    if args.legacy:
        legacy()
