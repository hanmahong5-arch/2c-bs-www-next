"""Offline checks for interrupted download verification. No installation or network access."""

from contextlib import redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from runpy import run_path
import unittest
from unittest.mock import patch


module = run_path(str(Path(__file__).with_name("check-packages.py")))
verify = module["verify"]
URL = module["ORIGIN"] + "example/package.exe"
DATA = b"published bytes"
ITEM = (URL, len(DATA), sha256(DATA).hexdigest())


def response(data, status=200, start=None, url=URL):
    stream = BytesIO(data)
    stream.url = url
    stream.status = status
    stream.headers = {"Content-Range": f"bytes {start}-{len(DATA)-1}/{len(DATA)}"}
    return stream


class TestReleaseChecks(unittest.TestCase):
    def verify_requests(self, *responses):
        requests = []
        replies = iter(responses)

        def read(request, timeout):
            self.assertEqual(request.full_url, URL)
            requests.append(request.get_header("Range"))
            result = next(replies)
            if isinstance(result, Exception):
                raise result
            return result

        with patch.dict(verify.__globals__, urlopen=read), redirect_stdout(StringIO()):
            verify(ITEM)
        return requests

    def test_interrupted_download_reuses_only_the_verified_prefix_length(self):
        requests = self.verify_requests(response(DATA[:4]), TimeoutError(), response(DATA[4:], 206, 4))
        self.assertEqual(requests, [None, "bytes=4-", "bytes=4-"])

    def test_server_ignoring_range_restarts_from_zero(self):
        self.assertEqual(self.verify_requests(response(DATA[:3]), response(DATA)), [None, "bytes=3-"])

    def test_resume_position_must_match(self):
        with self.assertRaisesRegex(ValueError, "resume position"):
            self.verify_requests(response(DATA[:3]), response(DATA[3:], 206, 1))

    def test_different_bytes_same_size_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Package mismatch"):
            self.verify_requests(response(DATA[:-1]+b"!"))

    def test_larger_package_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.verify_requests(response(DATA+b"!"))

    def test_repeated_interruptions_stop(self):
        with self.assertRaises(TimeoutError):
            self.verify_requests(*[TimeoutError() for _ in range(4)])

    def test_unexpected_destination_is_rejected(self):
        with self.assertRaises(ValueError):
            self.verify_requests(response(DATA, url="https://example.org/file.exe"))


if __name__ == "__main__":
    unittest.main()
