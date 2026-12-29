"""Verify all linked packages against their HTTPS release manifests, without executing them."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import IncompleteRead
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


ORIGIN = "https://releases.ailurus.top/"
LUMEN = "https://github.com/hanmahong5-arch/lumen/releases/"
TAG = "lumen-cli-v0.3.2"
BINARIES = f"{LUMEN}download/{TAG}/"


class Packages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}
        self.manifests = set()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag != "a":
            return
        url = fields.get("href", "")
        if url.endswith(("/manifest.json", "/SHA256SUMS")) or url.startswith(LUMEN + "tag/"):
            self.manifests.add(url)
            return
        if "data-bytes" in fields or "data-sha256" in fields or url.endswith((".apk", ".exe")):
            if url in self.links:
                raise ValueError(f"Duplicate package link: {url}")
            self.links[url] = int(fields["data-bytes"]), fields["data-sha256"]


def check_response(response, url, status=200):
    actual = urlsplit(response.url)
    github_asset = (url.startswith(BINARIES) and actual.scheme == "https"
                    and actual.hostname == "release-assets.githubusercontent.com")
    if response.status != status or not (response.url == url or github_asset):
        raise ValueError(url)


def verify(item):
    url, size, digest = item
    checksum = sha256()
    length = 0
    for attempt in range(4):
        request = Request(url, headers={"Accept-Encoding": "identity"})
        if length:
            request.add_header("Range", f"bytes={length}-")
        try:
            with urlopen(request, timeout=90) as response:
                if length and response.status == 206:
                    check_response(response, url, 206)
                    if response.headers.get("Content-Range") != f"bytes {length}-{size-1}/{size}":
                        raise ValueError(f"Unexpected resume position: {url}")
                else:
                    check_response(response, url)
                    # A full response to a range request must replace the partial stream.
                    checksum, length = sha256(), 0
                while chunk := response.read(256 * 1024):
                    length += len(chunk)
                    if length > size:
                        raise ValueError(f"Package exceeds manifest size: {url}")
                    checksum.update(chunk)
                    if length % (16*1024*1024) == 0:
                        print(url.rsplit("/", 1)[-1], f"{length}/{size} bytes", flush=True)
            if length == size:
                break
            raise IncompleteRead(b"", size-length)
        except HTTPError:
            raise
        except (OSError, IncompleteRead) as error:
            if attempt == 3:
                raise
            if length >= size:
                checksum, length = sha256(), 0
            print(f"Retry {attempt+1} at {length} bytes after {type(error).__name__}: {url}", flush=True)
    if length != size or checksum.hexdigest() != digest:
        raise ValueError(f"Package mismatch: {url}, {length} bytes")
    print("Verified", url, length, digest, flush=True)


def lumen_packages():
    api = f"https://api.github.com/repos/hanmahong5-arch/lumen/releases/tags/{TAG}"
    with urlopen(api, timeout=40) as response:
        check_response(response, api)
        release = json.load(response)
    if release["tag_name"] != TAG or release["draft"] or release["prerelease"]:
        raise ValueError(TAG)
    assets = {asset["name"]: asset for asset in release["assets"]}
    sums_url = BINARIES + "SHA256SUMS"
    with urlopen(sums_url, timeout=40) as response:
        check_response(response, sums_url)
        raw = response.read(65536)
    if "sha256:" + sha256(raw).hexdigest() != assets["SHA256SUMS"]["digest"]:
        raise ValueError(sums_url)
    result = {}
    for line in raw.decode("utf-8").splitlines():
        digest, name = line.split()
        if not name.startswith("lumen-"):
            continue
        asset = assets[name]
        url = BINARIES + name
        if (not re.fullmatch(r"lumen-[a-zA-Z0-9_.-]+", name) or not re.fullmatch("[a-f0-9]{64}", digest)
                or asset["browser_download_url"] != url or asset["digest"] != "sha256:" + digest
                or url in result or asset["size"] <= 0):
            raise ValueError(name)
        result[url] = asset["size"], digest
    if not result or {BINARIES + name for name in assets if name.startswith("lumen-")} != result.keys():
        raise ValueError("Incomplete Lumen checksums")
    return result


def check_page(html):
    parser = Packages()
    parser.feed(html)
    packages = {}
    manifests = set()
    for product, field in (("lurus-switch", "files"), ("lutu", "abis")):
        base = f"{ORIGIN}{product}/"
        manifest = base + "manifest.json"
        manifests.add(manifest)
        with urlopen(manifest, timeout=30) as response:
            if response.status != 200 or response.url != manifest:
                raise ValueError(manifest)
            release = json.load(response)
        expected = base + "v" + release["version"] + "/"
        if (release["product"] != product or release["baseUrl"] != expected
                or not re.fullmatch(r"[0-9][0-9a-zA-Z.-]*", release["version"])
                or not release[field]):
            raise ValueError(product)
        for entry in release[field]:
            url = expected + entry["filename"]
            if (url in packages or not re.fullmatch(r"[\w.-]+\.(?:exe|apk)", entry["filename"])
                    or not re.fullmatch("[a-f0-9]{64}", entry["sha256"]) or entry["size"] <= 0):
                raise ValueError(f"Invalid release entry: {url}")
            packages[url] = entry["size"], entry["sha256"]
    packages.update(lumen_packages())
    manifests.update([BINARIES + "SHA256SUMS", LUMEN + "tag/" + TAG])
    if parser.links != packages or parser.manifests != manifests:
        raise ValueError("Update the versions, manifests, links, sizes and SHA-256 on downloads.html")
    return [(url, *info) for url, info in packages.items()]


def run():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--metadata-only", action="store_true", help="Compare manifests without streaming packages")
    parser.add_argument("--product", choices=("lurus-switch", "lutu", "lumen"), help="Limit file downloads")
    args = parser.parse_args()
    html = Path(__file__).with_name("company").joinpath("downloads.html").read_text(encoding="utf8")
    packages = check_page(html)
    print(f"Matched {len(packages)} published files with their manifests", flush=True)
    if args.metadata_only:
        return
    if args.product:
        prefix = BINARIES if args.product == "lumen" else f"{ORIGIN}{args.product}/"
        packages = [item for item in packages if item[0].startswith(prefix)]
        if not packages:
            raise ValueError(args.product)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(verify, packages))


if __name__ == "__main__":
    run()
