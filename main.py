import asyncio
import sys

from crawl import crawl_site_async
from json_report import write_json_report


def main() -> None:
    args = sys.argv[1:]
    if len(args) < 1:
        print("no website provided")
        sys.exit(1)
    if len(args) > 3:
        print("too many arguments provided")
        sys.exit(1)

    base_url = args[0]
    max_concurrency = 5
    max_pages = 100
    try:
        if len(args) >= 2:
            max_concurrency = int(args[1])
        if len(args) >= 3:
            max_pages = int(args[2])
    except ValueError:
        print("max_concurrency and max_pages must be integers")
        sys.exit(1)

    print(f"starting crawl of: {base_url}")

    page_data = asyncio.run(
        crawl_site_async(base_url, max_concurrency=max_concurrency, max_pages=max_pages)
    )
    print(f"crawled {len(page_data)} pages")
    write_json_report(page_data)


if __name__ == "__main__":
    main()
