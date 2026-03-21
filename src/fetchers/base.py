from abc import ABC, abstractmethod
from typing import Any

from ..models import NewsItem


class BaseFetcher(ABC):
    """新闻获取器基类"""

    @abstractmethod
    def fetch(self, keywords: list[str], config: dict[str, Any]) -> list[NewsItem]:
        """
        获取新闻列表

        Args:
            keywords: 关键词列表
            config: 获取器配置

        Returns:
            新闻列表
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """获取器名称"""
        pass
