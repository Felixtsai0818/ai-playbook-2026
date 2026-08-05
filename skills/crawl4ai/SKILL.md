---
name: crawl4ai
description: >-
  Crawl and scrape websites into clean, LLM-ready Markdown or structured JSON
  using the open-source Crawl4AI library. Use this skill whenever the user wants
  to scrape, crawl, or extract content from a web page or website — including
  turning pages into Markdown for RAG / knowledge bases, pulling structured data
  (tables, listings, articles, prices) from HTML, batch-crawling many URLs, or
  deep-crawling a site by following links. Trigger this on requests like "爬這個網站",
  "把這頁轉成 markdown", "抓取網頁內容", "scrape this site", "extract data from this page",
  "crawl these URLs into a dataset", or "build a knowledge base from this website",
  even when Crawl4AI is not named explicitly.
---

# Crawl4AI

Crawl4AI turns web pages into clean, LLM-ready Markdown and structured data. It
runs a real (headless) browser under the hood, so it handles JavaScript-rendered
pages, dynamic content, and messy HTML that simple `requests`-based scrapers miss.

This skill covers the four things people actually need it for:

1. **Page → Markdown** — one or many URLs into clean Markdown (great for RAG).
2. **Structured extraction** — pull specific fields (title, price, links…) as JSON.
3. **Deep crawl** — follow links across a site up to N pages / depth.
4. **Content filtering** — keep the meaningful body, drop nav/ads/boilerplate.

Prefer the bundled scripts in `scripts/` for the common cases — they encode the
correct async patterns and save you from re-deriving the API each time. Reach for
`references/patterns.md` when you need a variant the scripts don't cover.

## Setup (do this first, once)

Crawl4AI needs Playwright browsers installed. Run:

```bash
pip install -U crawl4ai
crawl4ai-setup          # installs the headless browser; run once per environment
```

If `crawl4ai-setup` is unavailable or fails, fall back to:

```bash
python -m playwright install chromium
```

Note on this environment: Chromium is often pre-installed at
`/opt/pw-browsers` (env `PLAYWRIGHT_BROWSERS_PATH`). If browser download is
blocked, point Crawl4AI at the existing binary instead of re-downloading — see
`references/patterns.md` ("Using a pre-installed browser").

Verify with the CLI:

```bash
crwl https://example.com -o markdown
```

## 1. Page → Markdown

Use `scripts/crawl_to_markdown.py`. It accepts one or many URLs and writes each
page to a `.md` file (and prints the Markdown for a single URL).

```bash
python scripts/crawl_to_markdown.py https://example.com
python scripts/crawl_to_markdown.py https://a.com https://b.com --out ./out
python scripts/crawl_to_markdown.py https://news.site --fit   # filtered body only
```

- `--fit` returns the content-filtered Markdown (`fit_markdown`) — strips nav,
  footers, and boilerplate. Use it when feeding an LLM; use raw Markdown when you
  need the full page verbatim.
- `--out DIR` writes files named after each URL's slug; without it, a single URL
  prints to stdout.

## 2. Structured extraction (JSON)

When the user wants *fields*, not prose (e.g. "get every product name + price",
"extract all article titles and links"), use CSS-based extraction — it's fast,
free, and deterministic (no LLM call needed).

Use `scripts/extract_structured.py`. You supply a small JSON schema describing
the repeating element and its fields:

```bash
python scripts/extract_structured.py https://shop.example.com --schema schema.json
```

Where `schema.json` looks like:

```json
{
  "name": "Products",
  "baseSelector": "div.product-card",
  "fields": [
    {"name": "title", "selector": "h2.name", "type": "text"},
    {"name": "price", "selector": "span.price", "type": "text"},
    {"name": "link",  "selector": "a", "type": "attribute", "attribute": "href"}
  ]
}
```

To build the schema, first fetch the page's Markdown/HTML (step 1) or view it in
the browser to identify the CSS selectors, then write the schema. CSS extraction
is the right default. Only reach for **LLM-based extraction** (see
`references/patterns.md`) when the data has no stable HTML structure and genuinely
needs semantic understanding — it's slower and costs tokens.

## 3. Deep crawl (follow links)

To crawl a whole section of a site, use the deep-crawl mode of
`scripts/crawl_to_markdown.py`:

```bash
python scripts/crawl_to_markdown.py https://docs.example.com --deep --max-pages 20 --max-depth 2 --out ./docs
```

This does a breadth-first crawl starting at the URL, staying on-site, up to the
given page and depth limits. Always set `--max-pages` — an unbounded crawl can
hit thousands of pages. See `references/patterns.md` for DFS / best-first
strategies and for keeping the crawl within a URL prefix.

## Being a good web citizen

- Respect the site: keep `--max-pages` modest, and don't hammer a domain. The
  scripts crawl sequentially by default; only raise concurrency for sites you own
  or are authorized to crawl heavily.
- Check the site's terms and `robots.txt` before large crawls, and tell the user
  if a target looks like it disallows crawling.
- Don't use this skill to bypass authentication, paywalls, or bot protection on
  sites the user has no right to scrape. Public-content crawling is the intent.

## Troubleshooting

- **Empty / tiny Markdown**: the page is JS-heavy and hadn't finished rendering.
  Add a wait — see `wait_for` and `delay_before_return_html` in
  `references/patterns.md`.
- **Timeouts / browser won't launch**: re-run `crawl4ai-setup`, or use the
  pre-installed browser path (see Setup note above).
- **Blocked / 403**: some sites block headless browsers. `references/patterns.md`
  covers setting a real user-agent and using `magic=True`.

`references/patterns.md` is the reference for anything beyond the scripts —
read it when you need LLM extraction, custom browser config, sessions/cookies,
screenshots/PDF, or crawl-strategy tuning.
