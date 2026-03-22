"""通用访问器"""

import uuid
from datetime import datetime
from typing import Any

from playwright.sync_api import Page

from .base import BaseAccessor, AccessResult


class GenericAccessor(BaseAccessor):
    """通用访问器

    用于处理未知网站的访问，基于 Playwright 进行通用爬取。
    作为 Registry 的兜底访问器。
    """

    name = "*"

    def search(self, query: str, page: Page) -> list[AccessResult]:
        """搜索内容（通用实现）"""
        from loguru import logger

        results = []

        # 构建搜索 URL（使用 Bing 作为默认）
        search_url = f"https://www.bing.com/search?q={query}"
        logger.info(f"通用搜索: {search_url}")

        try:
            page.goto(search_url, wait_until="domcontentloaded", timeout=30000)

            # 等待加载
            page.wait_for_timeout(3000)

            # 滚动
            for _ in range(3):
                page.evaluate("window.scrollBy(0, 500)")
                page.wait_for_timeout(1000)

            # 提取链接
            links = page.query_selector_all("li.b_algo h2 a")
            logger.info(f"找到 {len(links)} 个搜索结果")

            for link in links[:10]:
                try:
                    href = link.get_attribute("href")
                    if not href or not href.startswith("http"):
                        continue

                    title = link.inner_text().strip()
                    if len(title) < 10:
                        continue

                    result = AccessResult(
                        title=title[:50],
                        content=title,
                        url=href,
                        source="generic",
                        metadata={"keyword": query}
                    )
                    results.append(result)

                except Exception:
                    continue

        except Exception as e:
            logger.warning(f"通用搜索失败: {e}")

        return results

    def fetch(self, keywords: list[str], page: Page) -> list[AccessResult]:
        """获取内容"""
        results = []

        for keyword in keywords:
            keyword_results = self.search(keyword, page)
            results.extend(keyword_results)

        return results
