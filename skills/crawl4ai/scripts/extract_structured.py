#!/usr/bin/env python3
"""Extract structured JSON from a page using Crawl4AI's CSS extraction strategy.

This is fast, free, and deterministic — no LLM call. Supply a schema that names
the repeating element (`baseSelector`) and the fields to pull from each one.

Example:
    python extract_structured.py https://shop.example.com --schema schema.json

schema.json:
    {
      "name": "Products",
      "baseSelector": "div.product-card",
      "fields": [
        {"name": "title", "selector": "h2.name", "type": "text"},
        {"name": "price", "selector": "span.price", "type": "text"},
        {"name": "link",  "selector": "a", "type": "attribute", "attribute": "href"}
      ]
    }

Field `type` may be: "text", "html", or "attribute" (with an "attribute" key).
Output: prints a JSON array of extracted records (also written with --out).
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
from crawl4ai.extraction_strategy import JsonCssExtractionStrategy


async def extract(url: str, schema: dict):
    strategy = JsonCssExtractionStrategy(schema)
    run_cfg = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        extraction_strategy=strategy,
    )
    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
        result = await crawler.arun(url=url, config=run_cfg)
        if not getattr(result, "success", False):
            raise SystemExit(
                f"Crawl failed: {getattr(result, 'error_message', 'unknown error')}")
        raw = result.extracted_content
        return json.loads(raw) if raw else []


def main():
    p = argparse.ArgumentParser(description="CSS-based structured extraction with Crawl4AI.")
    p.add_argument("url", help="URL to extract from.")
    p.add_argument("--schema", type=Path, required=True,
                   help="Path to the JSON schema file (baseSelector + fields).")
    p.add_argument("--out", type=Path, default=None,
                   help="Optional path to write the JSON result.")
    args = p.parse_args()

    schema = json.loads(args.schema.read_text(encoding="utf-8"))
    records = asyncio.run(extract(args.url, schema))

    text = json.dumps(records, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"[saved] {len(records)} records -> {args.out}", file=sys.stderr)
    print(text)


if __name__ == "__main__":
    main()
