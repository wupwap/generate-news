import uuid
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote, urljoin

from playwright.sync_api import sync_playwright, Browser, Page

from .base import BaseSearcher
from ..models import SearchPlan, SearchResult, NewsItem


class BrowserSearcher(BaseSearcher):
    """基于 Playwright 的浏览器搜索器"""

    def __init__(self):
        self._playwright_cm = None
        self.playwright = None
        self.browser: Browser | None = None
        self._accessor_registry = None

    def get_name(self) -> str:
        return "browser"

    def set_accessor_registry(self, registry):
        """设置访问器注册表"""
        self._accessor_registry = registry

    def search(self, plan: SearchPlan, config: dict[str, Any]) -> SearchResult:
        """
        执行搜索

        Args:
            plan: 搜索计划
            config: 搜索配置
                - sources: list of source configs with name, url, search_path
                - max_results_per_source: int
                - timeout_per_source: int
                - concurrency: int
                - accessor_registry: 访问器注册表

        Returns:
            搜索结果
        """
        from loguru import logger

        sources_config = config.get("sources", [])
        max_results = config.get("max_results_per_source", 5)
        timeout = config.get("timeout_per_source", 30)
        accessor_registry = config.get("accessor_registry")

        if not sources_config:
            logger.warning("没有配置搜索来源")
            return SearchResult(source="", items=[])

        all_items = []

        try:
            self._init_browser()

            for source_cfg in sources_config:
                source_name = source_cfg.get("name", "unknown")
                source_url = source_cfg.get("url", "")
                search_path = source_cfg.get("search_path", "/search?q=")

                if not source_url:
                    continue

                try:
                    # 优先使用 AccessorRegistry
                    if accessor_registry and accessor_registry.has(source_name):
                        items = self._search_with_accessor(
                            source_name=source_name,
                            accessor_registry=accessor_registry,
                            queries=plan.search_queries,
                            max_results=max_results
                        )
                    else:
                        # 降级使用原有逻辑
                        items = self._search_source(
                            source_name=source_name,
                            base_url=source_url,
                            search_path=search_path,
                            queries=plan.search_queries,
                            max_results=max_results,
                            timeout=timeout
                        )
                    all_items.extend(items)
                    logger.info(f"从 {source_name} 获取到 {len(items)} 条结果")
                except Exception as e:
                    logger.warning(f"搜索 {source_name} 失败: {e}")
                    continue

        except Exception as e:
            logger.exception(f"搜索失败: {e}")
        finally:
            self._close()

        # 返回第一个来源的结果（简化实现）
        if sources_config:
            return SearchResult(
                source=sources_config[0].get("name", "browser"),
                items=all_items[:max_results]
            )
        return SearchResult(source="browser", items=all_items[:max_results])

    def _init_browser(self):
        """初始化浏览器"""
        self._playwright_cm = sync_playwright()
        self.playwright = self._playwright_cm.__enter__()

        self.browser = self.playwright.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
            ]
        )

    def _search_with_accessor(
        self,
        source_name: str,
        accessor_registry,
        queries: list[str],
        max_results: int
    ) -> list[NewsItem]:
        """使用 Accessor 搜索"""
        from loguru import logger

        items = []

        try:
            accessor = accessor_registry.get(source_name)

            # 让 Accessor 自己初始化浏览器（使用其配置的 headless 等参数）
            browser, page = accessor.init_browser()

            for query in queries[:2]:
                try:
                    results = accessor.search(query, page)

                    # 转换 AccessResult 到 NewsItem
                    for result in results:
                        item = NewsItem(
                            id=str(uuid.uuid4()),
                            title=result.title,
                            content=result.content,
                            url=result.url,
                            source=result.source,
                            published_at=datetime.now(),
                            metadata=result.metadata or {}
                        )
                        items.append(item)

                    if len(items) >= max_results:
                        break

                except Exception as e:
                    logger.warning(f"Accessor 搜索 '{query}' 失败: {e}")
                    continue

        finally:
            # 关闭 Accessor 的浏览器
            if accessor:
                accessor.close()

        return items[:max_results]

    def _search_source(
        self,
        source_name: str,
        base_url: str,
        search_path: str,
        queries: list[str],
        max_results: int,
        timeout: int
    ) -> list[NewsItem]:
        """在单个来源网站搜索"""
        from loguru import logger

        context = self.browser.new_context()
        page = context.new_page()

        items = []

        try:
            for query in queries[:2]:  # 限制每个来源的查询数
                try:
                    # 构建搜索 URL
                    search_url = self._build_search_url(base_url, search_path, query)
                    logger.info(f"搜索 {source_name}: {search_url}")

                    page.goto(search_url, wait_until="domcontentloaded", timeout=timeout * 1000)
                    page.wait_for_timeout(3000)

                    # 滚动加载更多
                    for _ in range(3):
                        page.evaluate("window.scrollBy(0, 500)")
                        page.wait_for_timeout(1000)

                    # 根据不同网站提取内容
                    extracted = self._extract_results(page, source_name, query)
                    items.extend(extracted)

                    if len(items) >= max_results:
                        break

                except Exception as e:
                    logger.warning(f"搜索查询 '{query}' 失败: {e}")
                    continue

        finally:
            context.close()

        return items[:max_results]

    def _build_search_url(self, base_url: str, search_path: str, query: str) -> str:
        """构建搜索 URL"""
        encoded_query = quote(query)
        # 如果 search_path 已经包含占位符
        if "{" in search_path:
            return base_url + search_path.format(query=encoded_query)
        return base_url + search_path + encoded_query

    def _extract_results(self, page: Page, source_name: str, keyword: str) -> list[NewsItem]:
        """从页面提取搜索结果"""
        from loguru import logger

        items = []

        # 针对不同网站的提取逻辑
        if "news.ycombinator.com" in source_name.lower() or source_name == "HackerNews":
            items = self._extract_hackernews(page, keyword)
        elif "reddit.com" in source_name.lower() or source_name == "Reddit":
            items = self._extract_reddit(page, keyword)
        elif "twitter.com" in source_name.lower() or "x.com" in source_name.lower():
            items = self._extract_twitter(page, keyword)
        else:
            # 通用提取
            items = self._extract_generic(page, source_name, keyword)

        return items

    def _extract_hackernews(self, page: Page, keyword: str) -> list[NewsItem]:
        """提取 HackerNews 结果"""
        from loguru import logger

        items = []
        try:
            # 查找搜索结果条目
            rows = page.query_selector_all("tr.athing")
            for row in rows[:5]:
                try:
                    title_elem = row.query_selector("span.titleline > a")
                    if not title_elem:
                        continue

                    title = title_elem.inner_text()
                    url = title_elem.get_attribute("href") or ""

                    # 跳过外部链接（ HN 只保留纯 HN 链接）
                    if url.startswith("http"):
                        continue

                    item = NewsItem(
                        id=str(uuid.uuid4()),
                        title=title,
                        content=title,
                        url=f"https://news.ycombinator.com/{url}",
                        source="HackerNews",
                        published_at=datetime.now(),
                        metadata={"keyword": keyword}
                    )
                    items.append(item)
                except Exception as e:
                    continue
        except Exception as e:
            logger.warning(f"提取 HackerNews 失败: {e}")

        return items

    def _extract_reddit(self, page: Page, keyword: str) -> list[NewsItem]:
        """提取 Reddit 结果"""
        from loguru import logger

        items = []
        try:
            posts = page.query_selector_all("shreddit-post")
            for post in posts[:5]:
                try:
                    title = post.get_attribute("post-title") or ""
                    if not title:
                        continue

                    permalink = post.get_attribute("permalink") or ""
                    url = f"https://www.reddit.com{permalink}" if permalink else ""

                    item = NewsItem(
                        id=str(uuid.uuid4()),
                        title=title,
                        content=title,
                        url=url,
                        source="Reddit",
                        published_at=datetime.now(),
                        metadata={"keyword": keyword}
                    )
                    items.append(item)
                except Exception:
                    continue
        except Exception as e:
            logger.warning(f"提取 Reddit 失败: {e}")

        return items

    def _extract_twitter(self, page: Page, keyword: str) -> list[NewsItem]:
        """提取 Twitter/X 结果"""
        from loguru import logger

        items = []
        try:
            tweets = page.query_selector_all('article[data-testid="tweet"]')
            for tweet in tweets[:5]:
                try:
                    text_elem = tweet.query_selector('div[data-testid="tweetText"]')
                    content = text_elem.inner_text() if text_elem else ""

                    if not content:
                        continue

                    link_elem = tweet.query_selector("a[href*='/status/']")
                    url_path = link_elem.get_attribute("href") if link_elem else ""
                    url = f"https://x.com{url_path}" if url_path else ""

                    title = content[:50] + "..." if len(content) > 50 else content

                    item = NewsItem(
                        id=str(uuid.uuid4()),
                        title=title,
                        content=content,
                        url=url,
                        source="X",
                        published_at=datetime.now(),
                        metadata={"keyword": keyword}
                    )
                    items.append(item)
                except Exception:
                    continue
        except Exception as e:
            logger.warning(f"提取 Twitter 失败: {e}")

        return items

    def _extract_generic(self, page: Page, source_name: str, keyword: str) -> list[NewsItem]:
        """通用提取"""
        from loguru import logger

        items = []
        try:
            # 尝试查找常见的链接元素
            links = page.query_selector_all("a")
            for link in links[:10]:
                try:
                    href = link.get_attribute("href")
                    if not href or not href.startswith("http"):
                        continue

                    text = link.inner_text().strip()
                    if len(text) < 10:  # 跳过短文本
                        continue

                    item = NewsItem(
                        id=str(uuid.uuid4()),
                        title=text[:50],
                        content=text,
                        url=href,
                        source=source_name,
                        published_at=datetime.now(),
                        metadata={"keyword": keyword}
                    )
                    items.append(item)
                except Exception:
                    continue
        except Exception as e:
            logger.warning(f"通用提取失败: {e}")

        return items

    def _close(self):
        """关闭浏览器"""
        if self.browser:
            self.browser.close()
        if self._playwright_cm:
            self._playwright_cm.__exit__(None, None, None)
