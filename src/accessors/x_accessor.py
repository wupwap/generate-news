"""X.com 访问器"""

import uuid
from datetime import datetime
from typing import Any

from playwright.sync_api import Page

from .base import BaseAccessor, AccessResult


class XAccessor(BaseAccessor):
    """X.com (Twitter) 访问器

    支持多种驱动：
    - playwright: 使用 Playwright 浏览器
    - x_api: 使用 X API (未来)
    """

    name = "X"

    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.search_url_template = config.get("search_url", "https://x.com/search?q={keyword}")

    def search(self, query: str, page: Page = None) -> list[AccessResult]:
        """搜索内容"""
        from loguru import logger

        results = []
        should_close = False

        # 如果没有传入 page，自己初始化
        if page is None:
            self.init_browser()
            page = self._page
            should_close = True

        try:
            if self.driver_type == "playwright":
                results = self._search_playwright(query, page)
            elif self.driver_type == "x_api":
                logger.warning("X API 驱动尚未实现")
                results = []
            else:
                logger.warning(f"未知的驱动类型: {self.driver_type}，使用 Playwright")
                results = self._search_playwright(query, page)
        finally:
            # 如果是自己初始化的浏览器，搜索完成后关闭
            if should_close:
                self.close()

        logger.info(f"X.com 搜索 '{query}' 获取到 {len(results)} 条结果")
        return results

    def _search_playwright(self, query: str, page: Page) -> list[AccessResult]:
        """使用 Playwright 搜索"""
        from loguru import logger

        results = []

        search_url = self.search_url_template.format(keyword=query)
        logger.info(f"访问 X.com: {search_url}")

        # 访问搜索页面
        page.goto(search_url, wait_until="domcontentloaded", timeout=60000)

        # 等待加载
        wait_time = self.config.get("wait_after_load", 8000)
        page.wait_for_timeout(wait_time)

        # 滚动加载更多
        scroll_times = self.config.get("scroll_times", 20)
        for i in range(scroll_times):
            page.evaluate("window.scrollBy(0, 1000)")
            page.wait_for_timeout(3000)
            logger.debug(f"滚动第 {i+1}/{scroll_times} 次")

        # 提取推文
        tweets = page.query_selector_all('article[data-testid="tweet"]')
        logger.info(f"找到 {len(tweets)} 条推文元素")

        for tweet in tweets[:10]:
            try:
                # 获取文本内容
                text_elem = tweet.query_selector('div[data-testid="tweetText"]')
                content = text_elem.inner_text() if text_elem else ""

                if not content:
                    continue

                # 获取时间
                time_elem = tweet.query_selector("time")
                time_str = time_elem.get_attribute("datetime") if time_elem else ""

                # 获取链接
                link_elem = tweet.query_selector("a[href*='/status/']")
                url_path = link_elem.get_attribute("href") if link_elem else ""
                url = f"https://x.com{url_path}" if url_path else ""

                # 标题取前50字符
                title = content[:50] + "..." if len(content) > 50 else content

                result = AccessResult(
                    title=title,
                    content=content,
                    url=url,
                    source="X",
                    metadata={
                        "keyword": query,
                        "published_at": time_str
                    }
                )
                results.append(result)

            except Exception as e:
                logger.warning(f"解析推文失败: {e}")
                continue

        return results

    def fetch(self, keywords: list[str], page: Page) -> list[AccessResult]:
        """获取内容（多个关键词）"""
        results = []

        for keyword in keywords:
            keyword_results = self.search(keyword, page)
            results.extend(keyword_results)

        return results
