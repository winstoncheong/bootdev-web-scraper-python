import unittest

from crawl import (
    PageData,
    extract_page_data,
    get_first_paragraph_from_html,
    get_heading_from_html,
    get_images_from_html,
    get_urls_from_html,
    normalize_url,
)


class TestCrawl(unittest.TestCase):
    def test_normalize_url(self):
        input_url = "https://www.boot.dev/blog/path"
        actual = normalize_url(input_url)
        expected = "www.boot.dev/blog/path"
        self.assertEqual(actual, expected)

    def test_normalize_url_http(self):
        actual = normalize_url("http://www.boot.dev/blog/path")
        self.assertEqual(actual, "www.boot.dev/blog/path")

    def test_normalize_url_trailing_slash(self):
        actual = normalize_url("https://www.boot.dev/blog/path/")
        self.assertEqual(actual, "www.boot.dev/blog/path")

    def test_normalize_url_http_and_trailing_slash(self):
        actual = normalize_url("http://www.boot.dev/blog/path/")
        self.assertEqual(actual, "www.boot.dev/blog/path")

    def test_normalize_url_root(self):
        self.assertEqual(normalize_url("https://www.boot.dev/"), "www.boot.dev")
        self.assertEqual(normalize_url("https://www.boot.dev"), "www.boot.dev")

    def test_normalize_url_uppercase_host(self):
        actual = normalize_url("https://WWW.BOOT.DEV/Blog/Path/")
        self.assertEqual(actual, "www.boot.dev/Blog/Path")

    def test_normalize_url_query_and_fragment(self):
        actual = normalize_url("https://www.boot.dev/blog/path?page=2#top")
        self.assertEqual(actual, "www.boot.dev/blog/path")

    def test_get_heading_from_html_basic(self):
        input_body = "<html><body><h1>Test Title</h1></body></html>"
        actual = get_heading_from_html(input_body)
        self.assertEqual(actual, "Test Title")

    def test_get_heading_from_html_fallback_h2(self):
        input_body = "<html><body><h2>Fallback Title</h2></body></html>"
        actual = get_heading_from_html(input_body)
        self.assertEqual(actual, "Fallback Title")

    def test_get_heading_from_html_prefers_h1(self):
        input_body = "<html><body><h2>Second</h2><h1>First</h1></body></html>"
        actual = get_heading_from_html(input_body)
        self.assertEqual(actual, "First")

    def test_get_heading_from_html_none(self):
        input_body = "<html><body><p>Just a paragraph</p></body></html>"
        actual = get_heading_from_html(input_body)
        self.assertEqual(actual, "")

    def test_get_first_paragraph_from_html_basic(self):
        input_body = "<html><body><p>First paragraph.</p><p>Second.</p></body></html>"
        actual = get_first_paragraph_from_html(input_body)
        self.assertEqual(actual, "First paragraph.")

    def test_get_first_paragraph_from_html_main_priority(self):
        input_body = """<html><body>
            <p>Outside paragraph.</p>
            <main>
                <p>Main paragraph.</p>
            </main>
        </body></html>"""
        actual = get_first_paragraph_from_html(input_body)
        self.assertEqual(actual, "Main paragraph.")

    def test_get_first_paragraph_from_html_nested_fallback(self):
        input_body = "<html><body><div><p>Nested paragraph.</p></div></body></html>"
        actual = get_first_paragraph_from_html(input_body)
        self.assertEqual(actual, "Nested paragraph.")

    def test_get_first_paragraph_from_html_none(self):
        input_body = "<html><body><h1>Title only</h1></body></html>"
        actual = get_first_paragraph_from_html(input_body)
        self.assertEqual(actual, "")

    def test_get_urls_from_html_absolute(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><a href="https://crawler-test.com"><span>Boot.dev</span></a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://crawler-test.com"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_relative(self):
        input_url = "https://crawler-test.com"
        input_body = (
            '<html><body><a href="/path/one"><span>Boot.dev</span></a></body></html>'
        )
        actual = get_urls_from_html(input_body, input_url)
        expected = ["https://crawler-test.com/path/one"]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_find_all(self):
        input_url = "https://crawler-test.com"
        input_body = """<html><body>
            <a href="/one">One</a>
            <a href="https://other.com/two">Two</a>
            <a href="/three">Three</a>
        </body></html>"""
        actual = get_urls_from_html(input_body, input_url)
        expected = [
            "https://crawler-test.com/one",
            "https://other.com/two",
            "https://crawler-test.com/three",
        ]
        self.assertEqual(actual, expected)

    def test_get_urls_from_html_skips_missing_href(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><a name="anchor">No href</a><a href="/real">Real</a></body></html>'
        actual = get_urls_from_html(input_body, input_url)
        self.assertEqual(actual, ["https://crawler-test.com/real"])

    def test_get_urls_from_html_none(self):
        input_url = "https://crawler-test.com"
        input_body = "<html><body><p>No links</p></body></html>"
        self.assertEqual(get_urls_from_html(input_body, input_url), [])

    def test_get_images_from_html_relative(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><img src="/logo.png" alt="Logo"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        self.assertEqual(actual, ["https://crawler-test.com/logo.png"])

    def test_get_images_from_html_find_all(self):
        input_url = "https://crawler-test.com"
        input_body = """<html><body>
            <img src="/a.jpg" alt="A">
            <img src="https://other.com/b.jpg" alt="B">
        </body></html>"""
        actual = get_images_from_html(input_body, input_url)
        self.assertEqual(
            actual,
            ["https://crawler-test.com/a.jpg", "https://other.com/b.jpg"],
        )

    def test_get_images_from_html_skips_missing_src(self):
        input_url = "https://crawler-test.com"
        input_body = '<html><body><img alt="Missing src"><img src="/ok.png" alt="OK"></body></html>'
        actual = get_images_from_html(input_body, input_url)
        self.assertEqual(actual, ["https://crawler-test.com/ok.png"])

    def test_get_images_from_html_none(self):
        input_url = "https://crawler-test.com"
        input_body = "<html><body><p>No images</p></body></html>"
        self.assertEqual(get_images_from_html(input_body, input_url), [])

    def test_extract_page_data_basic(self):
        input_url = "https://crawler-test.com"
        input_body = """<html><body>
            <h1>Test Title</h1>
            <p>This is the first paragraph.</p>
            <a href="/link1">Link 1</a>
            <img src="/image1.jpg" alt="Image 1">
        </body></html>"""
        actual = extract_page_data(input_body, input_url)
        expected: PageData = {
            "url": "https://crawler-test.com",
            "heading": "Test Title",
            "first_paragraph": "This is the first paragraph.",
            "outgoing_links": ["https://crawler-test.com/link1"],
            "image_urls": ["https://crawler-test.com/image1.jpg"],
        }
        self.assertEqual(actual, expected)

    def test_extract_page_data_fallbacks(self):
        input_url = "https://crawler-test.com/page"
        input_body = (
            "<html><body><h2>Sub Title</h2><p>Only paragraph.</p></body></html>"
        )
        actual = extract_page_data(input_body, input_url)
        expected: PageData = {
            "url": "https://crawler-test.com/page",
            "heading": "Sub Title",
            "first_paragraph": "Only paragraph.",
            "outgoing_links": [],
            "image_urls": [],
        }
        self.assertEqual(actual, expected)

    def test_extract_page_data_empty_page(self):
        input_url = "https://crawler-test.com/blank"
        input_body = "<html><body></body></html>"
        actual = extract_page_data(input_body, input_url)
        expected: PageData = {
            "url": "https://crawler-test.com/blank",
            "heading": "",
            "first_paragraph": "",
            "outgoing_links": [],
            "image_urls": [],
        }
        self.assertEqual(actual, expected)

    def test_extract_page_data_relative_resolution(self):
        input_url = "https://crawler-test.com/blog/post"
        input_body = """<html><body>
            <h1>Post</h1><p>Text.</p>
            <a href="../about">About</a>
            <img src="images/pic.png" alt="Pic">
        </body></html>"""
        actual = extract_page_data(input_body, input_url)
        self.assertEqual(actual["outgoing_links"], ["https://crawler-test.com/about"])
        self.assertEqual(
            actual["image_urls"],
            ["https://crawler-test.com/blog/images/pic.png"],
        )


if __name__ == "__main__":
    _ = unittest.main()
