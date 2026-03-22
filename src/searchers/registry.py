from typing import Dict

from .base import BaseSearcher


class SearcherRegistry:
    """搜索器注册表"""

    def __init__(self):
        self._searchers: Dict[str, BaseSearcher] = {}
        self._register_default()

    def _register_default(self):
        """注册默认搜索器"""
        from .browser_searcher import BrowserSearcher

        self.register("browser", BrowserSearcher())

    def register(self, name: str, searcher: BaseSearcher):
        """注册搜索器"""
        self._searchers[name] = searcher

    def get(self, name: str) -> BaseSearcher:
        """获取搜索器"""
        if name not in self._searchers:
            raise ValueError(f"未知的搜索器: {name}")
        return self._searchers[name]

    def list(self) -> list[str]:
        """列出所有搜索器"""
        return list(self._searchers.keys())
