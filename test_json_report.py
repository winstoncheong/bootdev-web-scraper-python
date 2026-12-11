import json
import tempfile
import unittest
from pathlib import Path
from typing import cast

from crawl import PageData
from json_report import write_json_report


def _page(url: str, heading: str) -> PageData:
    return {
        "url": url,
        "heading": heading,
        "first_paragraph": "",
        "outgoing_links": [],
        "image_urls": [],
    }


class TestWriteJsonReport(unittest.TestCase):
    def test_writes_sorted_json_array(self):
        page_data = {
            "b.com": _page("https://b.com/", "B Title"),
            "a.com": _page("https://a.com/", "A Title"),
        }
        with tempfile.TemporaryDirectory() as tmp:
            filename = str(Path(tmp) / "report.json")
            write_json_report(page_data, filename)
            written = cast(
                list[PageData],
                json.loads(Path(filename).read_text(encoding="utf-8")),
            )
        self.assertEqual(
            [p["url"] for p in written],
            ["https://a.com/", "https://b.com/"],
        )
        self.assertEqual(written[0]["heading"], "A Title")


if __name__ == "__main__":
    _ = unittest.main()
