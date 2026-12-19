"""Verify all linked packages against their HTTPS release manifests, without executing them."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.request import urlopen


class Packages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "a" and "data-bytes" in fields:
            self.links[fields["href"]] = int(fields["data-bytes"])


def verify(item):
    url, size, digest = item
    checksum = sha256()
    length = 0
    with urlopen(url, timeout=90) as response:
        if response.status != 200 or not response.url.startswith("https://"):
            raise ValueError(url)
        while chunk := response.read(1024 * 1024):
            length += len(chunk)
            checksum.update(chunk)
    if length != size or checksum.hexdigest() != digest:
        raise ValueError(f"Package mismatch: {url}, {length} bytes")
    print("Verified", url, length, digest, flush=True)


def run():
    packages = []
    for product, field in (("lurus-switch", "files"), ("lutu", "abis")):
        base = f"https://releases.lurus.cn/{product}/"
        with urlopen(base + "manifest.json", timeout=30) as response:
            release = json.load(response)
        expected = base + "v" + release["version"] + "/"
        if release["baseUrl"] != expected:
            raise ValueError(product)
        for entry in release[field]:
            packages.append((expected + entry["filename"], entry["size"], entry["sha256"]))
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(verify, packages))
    parser = Packages()
    parser.feed(Path(__file__).with_name("company").joinpath("downloads.html").read_text(encoding="utf8"))
    if parser.links != {url: size for url, size, _ in packages}:
        raise ValueError("Update the published version and package links before deploying")


if __name__ == "__main__":
    run()
