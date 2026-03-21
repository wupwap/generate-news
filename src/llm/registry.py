from typing import Dict

from .base import BaseLLM


class LLMRegistry:
    """大模型注册表"""

    def __init__(self):
        self._providers: Dict[str, BaseLLM] = {}
        self._register_default()

    def _register_default(self):
        """注册默认模型"""
        from .openai_provider import OpenAIProvider
        from .deepseek_provider import DeepSeekProvider

        self.register("openai", OpenAIProvider())
        self.register("deepseek", DeepSeekProvider())

    def register(self, name: str, provider: BaseLLM):
        """注册模型"""
        self._providers[name] = provider

    def get(self, name: str) -> BaseLLM:
        """获取模型"""
        if name not in self._providers:
            raise ValueError(f"未知的模型: {name}")
        return self._providers[name]

    def list(self) -> list[str]:
        """列出所有模型"""
        return list(self._providers.keys())
