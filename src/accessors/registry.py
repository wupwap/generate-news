"""访问器注册表"""

from typing import Any, Type

from loguru import logger

from .base import BaseAccessor


class AccessorRegistry:
    """网站访问器注册表

    负责管理所有网站的访问器，支持：
    - 动态注册访问器
    - 根据网站名称获取访问器（大小写无关）
    - 兜底机制处理未知网站
    """

    def __init__(self):
        self._accessors: dict[str, Type[BaseAccessor]] = {}
        self._configs: dict[str, dict[str, Any]] = {}
        self._instances: dict[str, BaseAccessor] = {}

    def register(self, name: str, accessor_class: Type[BaseAccessor], config: dict[str, Any] = None):
        """注册访问器

        Args:
            name: 网站名称（如 "X", "Reddit", "HackerNews"）
            accessor_class: 访问器类
            config: 配置信息
        """
        key = name.lower()
        self._accessors[key] = accessor_class
        self._configs[key] = config or {}
        logger.debug(f"注册访问器: {name} -> {accessor_class.__name__}")

    def get(self, name: str) -> BaseAccessor:
        """获取访问器实例

        Args:
            name: 网站名称

        Returns:
            访问器实例

        Raises:
            ValueError: 没有找到对应的访问器且没有兜底
        """
        key = name.lower()

        # 如果已经创建过实例，直接返回
        if key in self._instances:
            return self._instances[key]

        # 查找访问器类
        if key in self._accessors:
            accessor_class = self._accessors[key]
            config = self._configs.get(key, {})
            instance = accessor_class(config)
            self._instances[key] = instance
            return instance

        # 兜底：用 GenericAccessor
        if "*" in self._accessors:
            logger.warning(f"未找到 {name} 的访问器，使用兜底访问器")
            fallback_class = self._accessors["*"]
            config = self._configs.get("*", {})
            instance = fallback_class(config)
            self._instances[key] = instance
            return instance

        raise ValueError(f"未找到网站 '{name}' 的访问器，且没有注册兜底访问器")

    def has(self, name: str) -> bool:
        """检查是否支持该网站

        Args:
            name: 网站名称

        Returns:
            是否支持
        """
        key = name.lower()
        return key in self._accessors or "*" in self._accessors

    def list_names(self) -> list[str]:
        """列出所有已注册的网站名称"""
        return list(self._accessors.keys())

    def clear(self):
        """清空注册表"""
        self._accessors.clear()
        self._configs.clear()
        self._instances.clear()
