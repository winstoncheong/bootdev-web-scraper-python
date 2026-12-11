# Build a Web Scraper in Python

A Boot.dev guided project: a command-line web crawler that maps the
internal links of a website and writes a JSON report of every page it
finds — its URL, heading, first paragraph, outgoing links, and images.

Built with Python, Beautiful Soup (HTML parsing), aiohttp (async HTTP),
and asyncio tasks/semaphores for bounded concurrency. This is the
Python counterpart of the TypeScript and Go versions
(`bootdev-web-crawler-typescript`, `bootdev-web-scraper-golang`), and
— unlike those two — it is on the Boot.dev Data Analyst path.

## Setup

Requires Python 3.13 (see `.python-version`) and
[uv](https://docs.astral.sh/uv/):

```sh
uv venv      # creates .venv
uv sync      # installs dependencies from pyproject.toml / uv.lock
```

## Usage

```sh
uv run main.py <URL> [maxConcurrency] [maxPages]
```

For example:

```sh
uv run main.py https://learnwebscraping.dev/practice/ecommerce/ 3 25
```

- `<URL>` — the page to start crawling from (only pages on the same
  host are followed)
- `maxConcurrency` — maximum simultaneous fetches (default 5)
- `maxPages` — maximum number of pages to visit (default 100)

The crawler prints each page as it visits it and writes the results
to `report.json`: a JSON array of page objects (`url`, `heading`,
`first_paragraph`, `outgoing_links`, `image_urls`), sorted by URL.

## Tests

```sh
uv run -m unittest          # all tests
uv run -m unittest -v       # verbose, one line per test
uv run ruff check .         # lint
uv run ruff format .        # format
uv run ty check             # type check (Astral ty)
uv run basedpyright         # type check (basedpyright)
```

Ruff, ty, and basedpyright are dev dependencies and all pass clean
(0 errors, 0 warnings) on this codebase.

## Course outline

This repo is a from-scratch redo of Boot.dev's
[Build a Web Scraper in Python](https://www.boot.dev/courses/build-web-scraper-python)
guided project (14 lessons, 4 chapters), written after completing the
TypeScript and Go versions. Chapters 1–2 build a synchronous crawler;
Chapter 3 rewrites it async. The finished code keeps only the end
state of each refactor (the sync `get_html`/`crawl_page` from Ch. 2
were replaced by `AsyncCrawler` methods in Ch. 3, and the `requests`
dependency — only needed by the sync fetcher — was removed).

### Ch. 1 — Setup: the individual pieces

| Lesson | What it adds | Where it lives |
|---|---|---|
| Welcome | Python 3 + uv toolchain check | — |
| Python Setup | `uv init` project, `.venv`, pinned deps (`beautifulsoup4==4.13.4`, `aiohttp==3.12.12`, `requests==2.32.4` for the sync stage) | `pyproject.toml`, `uv.lock` |
| Normalize URLs | `normalize_url()` — strips scheme/trailing slash so "the same page" compares equal; first unittest tests | `crawl.py`, `test_crawl.py` |
| Extract Page Content | `get_heading_from_html()` (h1 → h2 fallback), `get_first_paragraph_from_html()` (`<main>`-first) via Beautiful Soup | `crawl.py` |
| Extract Links and Images | `get_urls_from_html()` / `get_images_from_html()` — `urljoin` relative URLs against the page URL | `crawl.py` |
| Structure Page Data | `extract_page_data()` + the `PageData` TypedDict (`url`, `heading`, `first_paragraph`, `outgoing_links`, `image_urls`) | `crawl.py` |

### Ch. 2 — Crawling: sequential recursion

| Lesson | What it adds |
|---|---|
| Main | CLI argument handling in `main.py` ("no website provided" / "too many arguments provided", `starting crawl of: <URL>`) |
| Get HTML | sync `get_html()` with `requests`, `BootCrawler/1.0` user-agent, error/non-HTML guards (superseded in Ch. 3) |
| Adding Recursion *(quiz)* | `crawl_page()` recurses over same-host links, storing `PageData` keyed by normalized URL (superseded in Ch. 3) |

### Ch. 3 — Concurrency: asyncio

| Lesson | What it adds |
|---|---|
| Coroutines and Context Managers *(quiz)* | Concepts: `async with` context managers for setup/cleanup of resources (files, sessions, locks) |
| Concurrency *(quiz)* | `AsyncCrawler` class: `asyncio.Lock` guards shared state, `asyncio.Semaphore` bounds in-flight requests, an `aiohttp.ClientSession` is opened/closed via `__aenter__`/`__aexit__`, child pages run as `asyncio.create_task` + `gather`. `crawl_site_async()` is the entry point |
| Max Pages | `max_pages` / `should_stop` / `all_tasks` fields; `add_page_visit` flips `should_stop` at the cap; concurrency and page cap become CLI arguments (`uv run main.py <URL> <maxConcurrency> <maxPages>`) |

### Ch. 4 — Reporting: real page data out

| Lesson | What it adds |
|---|---|
| JSON Report | `write_json_report()` sorts pages by URL and writes `report.json` with 2-space indent (`json_report.py`) |
| Submit the Link to Your Repository! | This public repo, submitted on the lesson page |

### How the final code is organized

- `main.py` — CLI entry point: parses
  `uv run main.py <URL> [maxConcurrency] [maxPages]`, runs
  `asyncio.run(crawl_site_async(...))`, and writes `report.json`.
- `crawl.py` — the pure helpers (`normalize_url`, the Beautiful Soup
  extractors, `extract_page_data`) plus `AsyncCrawler` /
  `crawl_site_async`. `AsyncCrawler` owns the shared state:
  `base_url`, `base_domain`, `page_data`, `visited`, `lock`,
  `max_concurrency`, `semaphore`, `session`, and (from Max Pages)
  `max_pages`, `should_stop`, `all_tasks`.
- `json_report.py` — deterministic (sorted) JSON report writing.
- `test_crawl.py`, `test_json_report.py` — `unittest` tests (≥3 cases
  per function, per the course assignments); 29 tests total.

Data flow: `main` → `crawl_site_async()` → `AsyncCrawler.crawl_page()`
(domain check → `add_page_visit` dedup → semaphore-bounded
`get_html` → `extract_page_data` → store under lock → spawn tasks for
`outgoing_links`, gathered and tracked in `all_tasks`) →
`write_json_report()`.

## Credits

Boot.dev guided project “Build a Web Scraper in Python”.
