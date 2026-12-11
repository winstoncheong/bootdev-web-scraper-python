import asyncio
from types import TracebackType
from typing import Self, TypedDict
from urllib.parse import urljoin, urlsplit

import aiohttp
from bs4 import BeautifulSoup, Tag


class FetchError(Exception):
    """Raised when fetching a page fails (bad status or non-HTML content)."""


def normalize_url(url: str) -> str:
    split_result = urlsplit(url)
    host = split_result.netloc.lower()
    path = split_result.path.rstrip("/")
    return f"{host}{path}"


def get_heading_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.find("h1")
    if heading is None:
        heading = soup.find("h2")
    return heading.get_text(strip=True) if isinstance(heading, Tag) else ""


def get_urls_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    urls: list[str] = []
    for anchor in soup.find_all("a"):
        if not isinstance(anchor, Tag):
            continue
        href = anchor.get("href")
        if isinstance(href, str) and href:
            urls.append(urljoin(base_url, href))
    return urls


def get_images_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    urls: list[str] = []
    for img in soup.find_all("img"):
        if not isinstance(img, Tag):
            continue
        src = img.get("src")
        if isinstance(src, str) and src:
            urls.append(urljoin(base_url, src))
    return urls


class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]


def extract_page_data(html: str, page_url: str) -> PageData:
    return {
        "url": page_url,
        "heading": get_heading_from_html(html),
        "first_paragraph": get_first_paragraph_from_html(html),
        "outgoing_links": get_urls_from_html(html, page_url),
        "image_urls": get_images_from_html(html, page_url),
    }


def get_first_paragraph_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main")
    paragraph = main.find("p") if isinstance(main, Tag) else None
    if paragraph is None:
        paragraph = soup.find("p")
    return paragraph.get_text(strip=True) if isinstance(paragraph, Tag) else ""


class AsyncCrawler:
    def __init__(
        self, base_url: str, max_concurrency: int = 5, max_pages: int = 100
    ) -> None:
        self.base_url: str = base_url
        self.base_domain: str = urlsplit(base_url).netloc.lower()
        self.page_data: dict[str, PageData] = {}
        self.visited: set[str] = set()
        self.lock: asyncio.Lock = asyncio.Lock()
        self.max_concurrency: int = max_concurrency
        self.semaphore: asyncio.Semaphore = asyncio.Semaphore(max_concurrency)
        self.session: aiohttp.ClientSession | None = None
        self.max_pages: int = max_pages
        self.should_stop: bool = False
        self.all_tasks: set[asyncio.Task[None]] = set()

    async def __aenter__(self) -> Self:
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self.session is not None:
            await self.session.close()

    async def add_page_visit(self, normalized_url: str) -> bool:
        async with self.lock:
            if self.should_stop:
                return False
            if normalized_url in self.visited:
                return False
            if len(self.visited) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl.")
                return False
            self.visited.add(normalized_url)
            return True

    async def get_html(self, url: str) -> str:
        if self.session is None:
            raise FetchError("aiohttp session is not open")
        headers = {"User-Agent": "BootCrawler/1.0"}
        async with self.session.get(url, headers=headers) as response:
            if response.status >= 400:
                raise FetchError(f"http error fetching {url}: {response.status}")
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type:
                raise ValueError(
                    f"non-html content fetching {url}: content-type is {content_type!r}"
                )
            return await response.text()

    async def crawl_page(self, current_url: str) -> None:
        if self.should_stop:
            return
        if urlsplit(current_url).netloc.lower() != self.base_domain:
            return
        normalized_url = normalize_url(current_url)
        if not await self.add_page_visit(normalized_url):
            return

        print(f"Actively crawling: {current_url}")
        async with self.semaphore:
            try:
                html = await self.get_html(current_url)
            except (FetchError, aiohttp.ClientError, ValueError, TimeoutError) as err:
                print(f"error fetching {current_url}: {err}")
                return

        data = extract_page_data(html, current_url)
        async with self.lock:
            self.page_data[normalized_url] = data

        tasks: list[asyncio.Task[None]] = []
        for next_url in data["outgoing_links"]:
            task = asyncio.create_task(self.crawl_page(next_url))
            self.all_tasks.add(task)
            tasks.append(task)
        try:
            if tasks:
                _ = await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                self.all_tasks.discard(task)

    async def crawl(self) -> dict[str, PageData]:
        await self.crawl_page(self.base_url)
        while self.all_tasks:
            _ = await asyncio.gather(*self.all_tasks, return_exceptions=True)
        return self.page_data


async def crawl_site_async(
    base_url: str, max_concurrency: int = 5, max_pages: int = 100
) -> dict[str, PageData]:
    async with AsyncCrawler(
        base_url, max_concurrency=max_concurrency, max_pages=max_pages
    ) as crawler:
        return await crawler.crawl()
