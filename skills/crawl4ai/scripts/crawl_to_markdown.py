#!/usr/bin/env python3
"""Crawl one or more URLs into clean Markdown using Crawl4AI.

Examples:
    python crawl_to_markdown.py https://example.com
    python crawl_to_markdown.py https://a.com https://b.com --out ./out
    python crawl_to_markdown.py https://news.site --fit
    python crawl_to_markdown.py https://docs.site --deep --max-pages 20 --out ./docs

Notes:
- `--fit` writes the content-filtered Markdown (nav/ads/boilerplate removed),
  which is what you usually want to feed an LLM. Without it you get raw Markdown.
- `--deep` breadth-first crawls the site starting at the URL (stays on-domain),
  bounded by --max-pages / --max-depth. Always keep --max-pages modest.
"""
import argparse
import asyncio
import re
import sys
from pathlib import Path

from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig


def slugify(url: str) -> str:
    slug = re.sub(r"^https?://", "", url)
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", slug).strip("-")
    return (slug or "page")[:120]


def pick_markdown(result, fit: bool) -> str:
    """Return fit_markdown when requested and available, else raw markdown.

    The `.markdown` attribute is a MarkdownGenerationResult in recent versions
    but was a plain string in older ones — handle both.
    """
    md = getattr(result, "markdown", "") or ""
    if fit:
        fitted = getattr(md, "fit_markdown", None)
        if fitted:
            return fitted
    raw = getattr(md, "raw_markdown", None)
    return raw if raw is not None else str(md)


def write_or_print(url: str, text: str, out: Path | None) -> None:
    if out is None:
        print(text)
        return
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{slugify(url)}.md"
    path.write_text(text, encoding="utf-8")
    print(f"[saved] {url} -> {path}  ({len(text)} chars)")


async def crawl_simple(urls, out, fit):
    browser_cfg = BrowserConfig(headless=True)
    run_cfg = CrawlerRunConfig(cache_mode=CacheMode.BYPASS)
    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        for url in urls:
            result = await crawler.arun(url=url, config=run_cfg)
            if not getattr(result, "success", False):
                print(f"[FAILED] {url}: {getattr(result, 'error_message', 'unknown error')}",
                      file=sys.stderr)
                continue
            write_or_print(url, pick_markdown(result, fit), out)


async def crawl_deep(start_url, out, fit, max_pages, max_depth):
    from crawl4ai.deep_crawling import BFSDeepCrawlStrategy

    browser_cfg = BrowserConfig(headless=True)
    run_cfg = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        deep_crawl_strategy=BFSDeepCrawlStrategy(
            max_depth=max_depth,
            max_pages=max_pages,
            include_external=False,
        ),
        stream=False,
    )
    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        results = await crawler.arun(url=start_url, config=run_cfg)
        # In deep-crawl mode arun returns a list of results.
        for result in results if isinstance(results, list) else [results]:
            if not getattr(result, "success", False):
                print(f"[FAILED] {getattr(result, 'url', '?')}", file=sys.stderr)
                continue
            write_or_print(result.url, pick_markdown(result, fit), out)


def main():
    p = argparse.ArgumentParser(description="Crawl URLs into Markdown with Crawl4AI.")
    p.add_argument("urls", nargs="+", help="One or more URLs to crawl.")
    p.add_argument("--out", type=Path, default=None,
                   help="Directory to write .md files. Omit to print (single URL).")
    p.add_argument("--fit", action="store_true",
                   help="Use content-filtered markdown (strips nav/boilerplate).")
    p.add_argument("--deep", action="store_true",
                   help="Deep-crawl the site starting at the first URL.")
    p.add_argument("--max-pages", type=int, default=10,
                   help="Deep crawl: max pages to fetch (default 10).")
    p.add_argument("--max-depth", type=int, default=1,
                   help="Deep crawl: max link depth from the start URL (default 1).")
    args = p.parse_args()

    if args.deep:
        if len(args.urls) > 1:
            print("[note] --deep uses only the first URL as the start point.",
                  file=sys.stderr)
        asyncio.run(crawl_deep(args.urls[0], args.out, args.fit,
                               args.max_pages, args.max_depth))
    else:
        asyncio.run(crawl_simple(args.urls, args.out, args.fit))


if __name__ == "__main__":
    main()
