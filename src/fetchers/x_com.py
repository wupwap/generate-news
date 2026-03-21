import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright, Browser, Page

from .base import BaseFetcher
from ..models import NewsItem


class XComFetcher(BaseFetcher):
    """X.com 新闻获取器（Playwright）"""

    def __init__(self):
        self.browser: Browser | None = None
        self.page: Page | None = None

    def get_name(self) -> str:
        return "x_com"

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

        cookies_path = config.get("cookies_path", "./data/x_cookies.json")
        search_url_template = config.get("search_url", "https://x.com/search?q={keyword}")

        news_items = []

        try:
            self._init_browser(cookies_path)

            for keyword in keywords:
                logger.info(f"搜索关键词: {keyword}")
                search_url = search_url_template.format(keyword=keyword)
                items = self._search_keyword(search_url, keyword)
                news_items.extend(items)

        except Exception as e:
            logger.exception(f"获取新闻失败: {e}")
        finally:
            self._close()

        return news_items

    def _init_browser(self, cookies_path: str):
        """初始化浏览器"""
        from loguru import logger

        with sync_playwright() as p:
            self.browser = p.chromium.launch(headless=True)
            self.context = self.browser.new_context()

            # 加载 cookies
            cookies_file = Path(cookies_path)
            if cookies_file.exists():
                with open(cookies_file, "r") as f:
                    cookies = json.load(f)
                    self.context.add_cookies(cookies)
                logger.info("已加载 cookies")

            self.page = self.context.new_page()

    def _search_keyword(self, url: str, keyword: str) -> list[NewsItem]:
        """搜索关键词"""
        from loguru import logger

        self.page.goto(url)
        self.page.wait_for_load_state("networkidle")

        # 滚动加载更多内容
        for _ in range(3):
            self.page.evaluate("window.scrollBy(0, 1000)")
            self.page.wait_for_timeout(1000)

        # 提取推文
        tweets = self.page.query_selector_all('article[data-testid="tweet"]')

        news_items = []
        for tweet in tweets:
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
                tweet_url = f"https://x.com{url_path}" if url_path else ""

                # 提取标题（取前50字符）
                title = content[:50] + "..." if len(content) > 50 else content

                news_item = NewsItem(
                    id=str(uuid.uuid4()),
                    title=title,
                    content=content,
                    url=tweet_url,
                    source="x_com",
                    published_at=datetime.fromisoformat(time_str.replace("Z", "+00:00")) if time_str else datetime.now(),
                    metadata={"keyword": keyword}
                )
                news_items.append(news_item)

            except Exception as e:
                logger.warning(f"解析推文失败: {e}")
                continue

        logger.info(f"从关键词 '{keyword}' 获取到 {len(news_items)} 条推文")
        return news_items

    def _close(self):
        """关闭浏览器"""
        if self.browser:
            self.browser.close()
