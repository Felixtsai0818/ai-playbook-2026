# Crawl4AI — patterns beyond the scripts

Read this when the bundled scripts don't cover what you need. All examples use
the async API (`AsyncWebCrawler`), which is the primary interface. Everything
here targets Crawl4AI ~0.5–0.7; attribute names have been stable across these.

## Table of contents

- [Minimal crawl](#minimal-crawl)
- [Result object: what you get back](#result-object-what-you-get-back)
- [Batch crawling many URLs](#batch-crawling-many-urls)
- [Waiting for JS-rendered content](#waiting-for-js-rendered-content)
- [Content filtering / fit_markdown](#content-filtering--fit_markdown)
- [LLM-based extraction](#llm-based-extraction)
- [Deep crawl strategies (BFS / DFS / best-first)](#deep-crawl-strategies)
- [Sessions, cookies, and authenticated pages](#sessions-cookies-and-authenticated-pages)
- [Avoiding blocks (user-agent, magic mode, proxy)](#avoiding-blocks)
- [Screenshots and PDF](#screenshots-and-pdf)
- [Using a pre-installed browser](#using-a-pre-installed-browser)
- [The CLI (`crwl`)](#the-cli-crwl)

## Minimal crawl

```python
import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CacheMode

async def main():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            url="https://example.com",
            config=CrawlerRunConfig(cache_mode=CacheMode.BYPASS),
        )
        print(result.markdown)

asyncio.run(main())
```

`CacheMode.ENABLED` reuses a local cache (fast re-runs); `BYPASS` always fetches
fresh; `DISABLED` turns caching off entirely.

## Result object: what you get back

`result` (a `CrawlResult`) has, among others:

- `result.success` (bool) and `result.error_message`
- `result.markdown` — recent versions return a `MarkdownGenerationResult` with
  `.raw_markdown` and `.fit_markdown`; older versions return a plain string.
  Guard with `getattr` (the scripts do this).
- `result.cleaned_html`, `result.html`
- `result.extracted_content` — JSON string when an extraction strategy is set
- `result.links` — `{"internal": [...], "external": [...]}`
- `result.media` — images / videos / audio found
- `result.metadata` — title, description, etc.
- `result.status_code`

## Batch crawling many URLs

Use `arun_many` for efficient concurrent crawling with built-in rate control:

```python
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, CacheMode

async with AsyncWebCrawler() as crawler:
    results = await crawler.arun_many(
        urls=["https://a.com", "https://b.com", "https://c.com"],
        config=CrawlerRunConfig(cache_mode=CacheMode.BYPASS, stream=False),
    )
    for r in results:
        if r.success:
            print(r.url, len(r.markdown.raw_markdown))
```

With `stream=True` you can iterate results as they arrive:
`async for r in await crawler.arun_many(...):`.

To bound concurrency / rate, pass a dispatcher:

```python
from crawl4ai import MemoryAdaptiveDispatcher
dispatcher = MemoryAdaptiveDispatcher(max_session_permit=5)
results = await crawler.arun_many(urls=urls, config=cfg, dispatcher=dispatcher)
```

## Waiting for JS-rendered content

If Markdown comes back empty or truncated, the page hadn't finished rendering:

```python
CrawlerRunConfig(
    wait_for="css:div.article-body",   # wait until this selector appears
    delay_before_return_html=2.0,      # extra seconds after load
    page_timeout=60000,                # ms
    scan_full_page=True,               # scroll to trigger lazy-loading
)
```

`wait_for` also accepts a JS predicate: `wait_for="js:() => document.querySelectorAll('.item').length > 10"`.

You can run JS before capture with `js_code=["window.scrollTo(0, document.body.scrollHeight);"]`.

## Content filtering / fit_markdown

To strip nav/ads/boilerplate and keep the main content, attach a markdown
generator with a content filter:

```python
from crawl4ai.content_filter_strategy import PruningContentFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

md_gen = DefaultMarkdownGenerator(
    content_filter=PruningContentFilter(threshold=0.48, threshold_type="fixed")
)
cfg = CrawlerRunConfig(markdown_generator=md_gen)
# then use result.markdown.fit_markdown
```

`BM25ContentFilter(user_query="...")` keeps only content relevant to a query —
useful when building a focused RAG dataset.

## LLM-based extraction

Only when the data has no stable HTML structure and needs semantic understanding.
Slower and costs tokens — prefer CSS extraction (see `extract_structured.py`) first.

```python
from pydantic import BaseModel
from crawl4ai import LLMExtractionStrategy, LLMConfig, CrawlerRunConfig, CacheMode

class Article(BaseModel):
    title: str
    author: str
    summary: str

strategy = LLMExtractionStrategy(
    llm_config=LLMConfig(
        provider="anthropic/claude-sonnet-5",   # or openai/..., ollama/..., etc.
        api_token="env:ANTHROPIC_API_KEY",
    ),
    schema=Article.model_json_schema(),
    extraction_type="schema",
    instruction="Extract the article's title, author, and a 2-sentence summary.",
    apply_chunking=True,
    chunk_token_threshold=1200,
)
cfg = CrawlerRunConfig(extraction_strategy=strategy, cache_mode=CacheMode.BYPASS)
# result.extracted_content -> JSON string matching the schema
```

Provider strings follow LiteLLM naming. For a local model use e.g.
`provider="ollama/llama3.3"` with no token.

## Deep crawl strategies

```python
from crawl4ai.deep_crawling import (
    BFSDeepCrawlStrategy, DFSDeepCrawlStrategy, BestFirstCrawlingStrategy,
)
from crawl4ai.deep_crawling.filters import (
    FilterChain, URLPatternFilter, DomainFilter,
)

filter_chain = FilterChain([
    DomainFilter(allowed_domains=["docs.example.com"]),
    URLPatternFilter(patterns=["*/guide/*"]),   # only crawl URLs matching this
])

strategy = BFSDeepCrawlStrategy(
    max_depth=2,
    max_pages=25,
    include_external=False,
    filter_chain=filter_chain,
)
cfg = CrawlerRunConfig(deep_crawl_strategy=strategy, stream=False)
results = await crawler.arun(url="https://docs.example.com", config=cfg)  # -> list
```

- **BFS**: level by level — good for "everything within N clicks".
- **DFS**: follow one branch deep first.
- **BestFirst**: score URLs (e.g. with a `KeywordRelevanceScorer`) and crawl the
  most relevant first — best when you only want the top-K relevant pages.

Always set `max_pages`. Use `URLPatternFilter` / `DomainFilter` to keep the crawl
inside the section you care about.

## Sessions, cookies, and authenticated pages

Reuse one browser session across calls (keeps login/cookies):

```python
cfg = CrawlerRunConfig(session_id="my-session")
await crawler.arun(url=login_url, config=cfg.clone(js_code=[LOGIN_JS]))
await crawler.arun(url=protected_url, config=cfg)   # same session -> still logged in
```

Or pass cookies / storage state via `BrowserConfig`:

```python
BrowserConfig(headers={"Cookie": "session=..."}, storage_state="state.json")
```

Only do this for accounts and content the user is authorized to access.

## Avoiding blocks

```python
BrowserConfig(
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 ...",
    headers={"Accept-Language": "en-US,en;q=0.9"},
)
CrawlerRunConfig(magic=True, simulate_user=True)   # heuristics to look human
```

`BrowserConfig(proxy="http://user:pass@host:port")` routes through a proxy. Use
these only for legitimate, authorized crawling — not to defeat protections on
sites you have no right to scrape.

## Screenshots and PDF

```python
cfg = CrawlerRunConfig(screenshot=True, pdf=True)
result = await crawler.arun(url=url, config=cfg)
# result.screenshot -> base64 PNG ; result.pdf -> bytes
import base64, pathlib
pathlib.Path("shot.png").write_bytes(base64.b64decode(result.screenshot))
pathlib.Path("page.pdf").write_bytes(result.pdf)
```

## Using a pre-installed browser

When browser download is blocked but Chromium already exists (e.g. this
environment's `/opt/pw-browsers`):

```python
BrowserConfig(headless=True, browser_type="chromium",
              # if a specific binary is needed:
              # extra_args=["--no-sandbox"],
              )
```

If Crawl4AI still tries to download, ensure `PLAYWRIGHT_BROWSERS_PATH` is set in
the environment before launching Python, and run `crawl4ai-doctor` to diagnose.

## The CLI (`crwl`)

For quick one-offs without writing Python:

```bash
crwl https://example.com -o markdown            # print markdown
crwl https://example.com -o markdown-fit        # filtered markdown
crwl https://example.com -j                      # JSON result
crwl https://example.com -c "css_selector=article,cache_mode=bypass"
```

Run `crwl --help` for the full flag list, and `crawl4ai-doctor` to verify the
install / browser setup.
