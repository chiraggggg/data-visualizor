"""
Web Research Agent
- Searches the web using DuckDuckGo (ddgs v8+)
- Crawls top URLs using crawl4ai
- Extracts clean text using trafilatura as fallback
"""

from __future__ import annotations

import asyncio
import hashlib
from typing import Any

import structlog
import trafilatura
from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
from duckduckgo_search import DDGS

from backend.agents.base_agent import AgentState, BaseAgent
from backend.config import get_settings

logger = structlog.get_logger(__name__)
cfg = get_settings()


class WebResearchAgent(BaseAgent):
    name = "web_research_agent"

    def __init__(self) -> None:
        super().__init__()
        self._browser_cfg = BrowserConfig(headless=True, verbose=False)

    # ── Search ────────────────────────────────────────────────────────────────

    def _ddg_search(self, query: str) -> list[dict[str, str]]:
        """Synchronous DuckDuckGo text search."""
        try:
            results = DDGS().text(
                query,
                region="us-en",
                safesearch="moderate",
                max_results=cfg.max_search_results,
            )
            return results or []
        except Exception as exc:
            logger.warning("ddg_search_failed", error=str(exc))
            return []

    # ── Crawl ─────────────────────────────────────────────────────────────────

    async def _crawl_url(self, url: str) -> str:
        """Crawl a single URL with crawl4ai; fallback to trafilatura."""
        try:
            run_cfg = CrawlerRunConfig(
                cache_mode=CacheMode.BYPASS,
                word_count_threshold=50,
                page_timeout=cfg.crawl_timeout * 1000,
            )
            async with AsyncWebCrawler(config=self._browser_cfg) as crawler:
                result = await crawler.arun(url=url, config=run_cfg)
                if result.success and result.markdown:
                    return result.markdown[:4000]
        except Exception as exc:
            logger.debug("crawl4ai_failed", url=url, error=str(exc))

        # Fallback: trafilatura (lightweight HTTP fetch)
        try:
            downloaded = trafilatura.fetch_url(url)
            if downloaded:
                text = trafilatura.extract(downloaded, include_comments=False)
                return (text or "")[:4000]
        except Exception as exc:
            logger.debug("trafilatura_failed", url=url, error=str(exc))

        return ""

    async def _crawl_urls(self, urls: list[str]) -> list[dict[str, str]]:
        """Crawl multiple URLs concurrently (up to max_crawl_pages)."""
        tasks = [self._crawl_url(url) for url in urls[: cfg.max_crawl_pages]]
        contents = await asyncio.gather(*tasks, return_exceptions=True)
        results = []
        for url, content in zip(urls, contents):
            if isinstance(content, str) and content.strip():
                results.append(
                    {
                        "url": url,
                        "content": content,
                        "content_hash": hashlib.md5(content.encode()).hexdigest(),
                    }
                )
        return results

    # ── Main ──────────────────────────────────────────────────────────────────

    async def run(self, state: AgentState) -> dict[str, Any]:
        query = state["user_query"]
        self.logger.info("web_research_start", query=query[:80])

        # 1. Search
        loop = asyncio.get_event_loop()
        raw_results = await loop.run_in_executor(None, self._ddg_search, query)

        if not raw_results:
            return {
                "search_results": [],
                "reasoning_steps": self._append_reasoning(
                    state, "No search results found."
                ),
            }

        # 2. Crawl top URLs
        urls = [r["href"] for r in raw_results if r.get("href")]
        crawled = await self._crawl_urls(urls)

        # 3. Merge search metadata + crawled content
        search_results = []
        crawled_map = {c["url"]: c["content"] for c in crawled}
        for r in raw_results:
            search_results.append(
                {
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                    "full_content": crawled_map.get(r.get("href", ""), ""),
                }
            )

        self.logger.info(
            "web_research_done",
            total_results=len(search_results),
            crawled=len(crawled),
        )

        return {
            "search_results": search_results,
            "reasoning_steps": self._append_reasoning(
                state,
                f"Found {len(search_results)} results, crawled {len(crawled)} pages.",
            ),
        }