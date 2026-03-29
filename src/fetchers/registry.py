from typing import Dict

from .base import BaseFetcher


class FetcherRegistry:
    """获取器注册表"""

    def __init__(self):
        self._fetchers: Dict[str, BaseFetcher] = {}
        self._register_default()

    def _register_default(self):
        """注册默认获取器"""
        from .x_com import XComFetcher
        from .user_shell_input_fetcher import UserShellInputFetcher

        self.register("x_com", XComFetcher())
        self.register("user_shell_input", UserShellInputFetcher())

    def register(self, name: str, fetcher: BaseFetcher):
        """注册获取器"""
        self._fetchers[name] = fetcher

    def get(self, name: str) -> BaseFetcher:
        """获取获取器"""
        if name not in self._fetchers:
            raise ValueError(f"未知的获取器: {name}")
        return self._fetchers[name]

    def list(self) -> list[str]:
        """列出所有获取器"""
        return list(self._fetchers.keys())
