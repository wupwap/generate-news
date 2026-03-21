from abc import ABC, abstractmethod
from typing import Any


class BaseLLM(ABC):
    """大模型基类"""

    @abstractmethod
    def generate(self, prompt: str, config: dict[str, Any]) -> str:
        """
        生成内容

        Args:
            prompt: 提示词
            config: 模型配置

        Returns:
            生成的内容
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """模型名称"""
        pass
