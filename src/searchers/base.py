from abc import ABC, abstractmethod
from typing import Any

from ..models import SearchPlan, SearchResult


class BaseSearcher(ABC):
    """搜索器基类"""

    @abstractmethod
    def search(self, plan: SearchPlan, config: dict[str, Any]) -> SearchResult:
        """
        执行搜索，返回同类新闻

        Args:
            plan: 搜索计划
            config: 搜索器配置

        Returns:
            搜索结果
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """搜索器名称"""
        pass
