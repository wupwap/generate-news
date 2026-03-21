from abc import ABC, abstractmethod
from typing import Any


class BasePublisher(ABC):
    """发布器基类"""

    @abstractmethod
    def publish(self, content: str, images: list[str] = None, config: dict[str, Any] = None) -> bool:
        """
        发布内容

        Args:
            content: 发布内容
            images: 图片路径列表
            config: 发布器配置

        Returns:
            是否发布成功
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """发布器名称"""
        pass
