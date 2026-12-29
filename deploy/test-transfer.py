"""Offline scope checks for the two public asset compression rules."""

from pathlib import Path
import re
import runpy
import unittest


DEPLOY = Path(__file__).resolve().parent
CHECK = runpy.run_path(str(DEPLOY / "check-transfer.py"))


def location(file):
    contents = (DEPLOY / "nginx" / file).read_text(encoding="utf8")
    match = re.findall(r'^location ~ (.*) \{$', contents, re.M)
    assert len(match) == 1
    return contents, re.compile(match[0].strip('"'))


class TransferScope(unittest.TestCase):
    def test_local_only(self):
        text, pattern = location("ailurus-static-gzip.conf")
        self.assertIn("try_files $uri =404;", text)
        self.assertNotIn("proxy_pass", text)
        for name in CHECK["ASSETS"]:
            self.assertTrue(pattern.fullmatch("/" + name), name)
        for path in ("/", "/index.html", "/_next/main.js", "/switch/app.js", "/downloads.html",
                     "/guide-cost.png", "/ai-project-v1.xlsx", "/ailurus-contact.vcf", "/book.glb.txt"):
            self.assertFalse(pattern.search(path), path)

    def test_versioned_assets(self):
        text, pattern = location("ailurus-newapi-gzip.conf")
        self.assertEqual(pattern.pattern, "^" + CHECK["VERSIONED"].pattern + "$")
        # Compression defaults off in the group. Only the specific public host gets it.
        self.assertEqual(text.count("gzip on;"), 1)
        self.assertRegex(text, r"(?s)gzip off;.*if \(\$host = newapi\.ailurus\.top\) \{\s+gzip on;\s+\}")
        for path in ("/static/js/main.0123abc456.js", "/static/css/site.0123abc456.css",
                     "/static/js/async/vendor-a.0123abc456.js", "/static/css/async/7.0123abc456.css"):
            self.assertTrue(pattern.fullmatch(path), path)
        for path in ("/", "/api/status", "/account", "/static/js/abc.js", "/auth/sessions",
                     "/static/css/screen.css", "/static/js/main.0123abc456.css", "/static/js/main.abc.js",
                     "/prefix/static/js/main.0123abc456.js", "/static/js/main.0123abc456.js.map"):
            self.assertFalse(pattern.search(path), path)
        for directive in ("rewrite ", "return ", "proxy_set_header ", "proxy_cache ", "sub_filter "):
            self.assertFalse(any(line.strip().startswith(directive) for line in text.splitlines()))


if __name__ == "__main__":
    unittest.main()
