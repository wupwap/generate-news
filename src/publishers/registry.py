from typing import Dict

from .base import BasePublisher


class PublisherRegistry:
    """发布器注册表"""

    def __init__(self):
        self._publishers: Dict[str, BasePublisher] = {}
        self._register_default()

    def _register_default(self):
        """注册默认发布器"""
        from .xiaohongshu import XiaoHongShuPublisher
        from .mock import MockPublisher

        self.register("xiaohongshu", XiaoHongShuPublisher())
        self.register("mock", MockPublisher())

    def register(self, name: str, publisher: BasePublisher):
        """注册发布器"""
        self._publishers[name] = publisher

    def get(self, name: str) -> BasePublisher:
        """获取发布器"""
        if name not in self._publishers:
            raise ValueError(f"未知的发布器: {name}")
        return self._publishers[name]

    def list(self) -> list[str]:
        """列出所有发布器"""
        return list(self._publishers.keys())
