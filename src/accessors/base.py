"""网站访问器基类"""

from abc import ABC, abstractmethod
from typing import Any
from dataclasses import dataclass

from playwright.sync_api import Browser, Page


@dataclass
class AccessResult:
    """访问结果"""
    title: str
    content: str
    url: str
    source: str
    metadata: dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseAccessor(ABC):
    """网站访问器基类

    每个网站实现一个 Accessor，负责：
    - 初始化浏览器/驱动
    - 执行搜索/获取操作
    - 提取内容
    """

    # 网站名称，用于 Registry 匹配
    name: str = ""

    def __init__(self, config: dict[str, Any]):
        """初始化访问器

        Args:
            config: 配置信息
                - driver: 驱动类型 (playwright, x_api, etc.)
                - headless: 是否无头模式
                - cookies_path: cookies 文件路径
                - scroll_times: 滚动次数
                - wait_after_load: 加载后等待时间(ms)
        """
        self.config = config
        self.driver_type = config.get("driver", "playwright")
        self._browser = None
        self._page = None

    @abstractmethod
    def search(self, query: str, page: Page) -> list[AccessResult]:
        """搜索内容

        Args:
            query: 搜索关键词
            page: Playwright Page 对象

        Returns:
            访问结果列表
        """
        pass

    @abstractmethod
    def fetch(self, keywords: list[str], page: Page) -> list[AccessResult]:
        """获取内容

        Args:
            keywords: 关键词列表
            page: Playwright Page 对象

        Returns:
            访问结果列表
        """
        pass

    def get_name(self) -> str:
        """获取网站名称"""
        return self.name

    def init_browser(self):
        """初始化浏览器（子类可重写）

        Returns:
            (browser, page): 浏览器和页面对象
        """
        from loguru import logger

        if self._browser and self._page:
            return self._browser, self._page

        from playwright.sync_api import sync_playwright

        playwright = sync_playwright().start()
        headless = self.config.get("headless", False)

        self._browser = playwright.chromium.launch(
            headless=headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
            ]
        )

        # 加载 cookies
        cookies_path = self.config.get("cookies_path")
        if cookies_path:
            import json
            from pathlib import Path
            cookies_file = Path(cookies_path)
            if cookies_file.exists():
                with open(cookies_file, "r") as f:
                    cookies = json.load(f)
                    # 修复 sameSite 兼容性
                    for cookie in cookies:
                        if "sameSite" in cookie:
                            same_site = cookie["sameSite"]
                            if same_site not in ("Strict", "Lax", "None", None):
                                cookie["sameSite"] = "Lax"
                    context = self._browser.new_context()
                    context.add_cookies(cookies)
                    self._page = context.new_page()
                    logger.info(f"已加载 cookies: {cookies_path}")

        if not self._page:
            self._page = self._browser.new_page()

        return self._browser, self._page

        return self._browser, self._page

    def close(self):
        """关闭浏览器"""
        if self._browser:
            self._browser.close()
            self._browser = None
            self._page = None
