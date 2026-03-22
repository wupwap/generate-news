"""X.com Fetcher - 基于 Accessor 的实现"""

import uuid
from datetime import datetime
from typing import Any, Optional

from playwright.sync_api import Browser

from .base import BaseFetcher
from ..models import NewsItem


class XComFetcher(BaseFetcher):
    """X.com 新闻获取器（使用 Accessor）"""

    def __init__(self, accessor_registry=None):
        self._browser = None
        self.accessor_registry = accessor_registry

    def get_name(self) -> str:
        return "x_com"

    def set_accessor_registry(self, registry):
        """设置访问器注册表"""
        self.accessor_registry = registry

    def fetch(self, keywords: list[str], config: dict[str, Any]) -> list[NewsItem]:
        """
        从 X.com 获取新闻

        Args:
            keywords: 搜索关键词
            config: 配置信息
                - search_url: 搜索 URL 模板
                - cookies_path: cookies 文件路径

        Returns:
            新闻列表
        """
        from loguru import logger
        from playwright.sync_api import sync_playwright

        cookies_path = config.get("cookies_path", "./data/x_cookies.json")
        search_url_template = config.get("search_url", "https://x.com/search?q={keyword}")

        news_items = []

        try:
            # 初始化浏览器
            playwright = sync_playwright().start()
            browser = playwright.chromium.launch(
                headless=False,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                ]
            )

            # 加载 cookies
            import json
            from pathlib import Path
            context = browser.new_context()
            cookies_file = Path(cookies_path)
            if cookies_file.exists():
                with open(cookies_file, "r") as f:
                    cookies = json.load(f)
                    for cookie in cookies:
                        if "sameSite" in cookie:
                            same_site = cookie["sameSite"]
                            if same_site not in ("Strict", "Lax", "None", None):
                                cookie["sameSite"] = "Lax"
                    context.add_cookies(cookies)
                logger.info("已加载 cookies")

            page = context.new_page()

            # 如果有 AccessorRegistry，优先使用
            if self.accessor_registry and self.accessor_registry.has("X"):
                accessor = self.accessor_registry.get("X")
                # 使用 Accessor 获取数据
                for keyword in keywords:
                    logger.info(f"使用 Accessor 搜索关键词: {keyword}")
                    results = accessor.search(keyword, page)

                    # 转换 AccessResult 到 NewsItem
                    for result in results:
                        news_item = NewsItem(
                            id=str(uuid.uuid4()),
                            title=result.title,
                            content=result.content,
                            url=result.url,
                            source="x_com",
                            published_at=datetime.now(),
                            metadata=result.metadata or {}
                        )
                        news_items.append(news_item)
            else:
                # 降级：使用原有逻辑（简化版）
                logger.warning("未找到 Accessor，使用降级逻辑")
                for keyword in keywords:
                    search_url = search_url_template.format(keyword=keyword)
                    logger.info(f"搜索: {search_url}")
                    page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_timeout(5000)

                    tweets = page.query_selector_all('article[data-testid="tweet"]')
                    logger.info(f"找到 {len(tweets)} 条推文")

                    for tweet in tweets[:10]:
                        try:
                            text_elem = tweet.query_selector('div[data-testid="tweetText"]')
                            content = text_elem.inner_text() if text_elem else ""
                            if not content:
                                continue

                            title = content[:50] + "..." if len(content) > 50 else content

                            news_item = NewsItem(
                                id=str(uuid.uuid4()),
                                title=title,
                                content=content,
                                url="",
                                source="x_com",
                                published_at=datetime.now(),
                                metadata={"keyword": keyword}
                            )
                            news_items.append(news_item)
                        except Exception:
                            continue

        except Exception as e:
            logger.exception(f"获取新闻失败: {e}")
        finally:
            if self._browser:
                self._browser.close()
            if 'playwright' in locals():
                playwright.stop()

        return news_items
