from typing import Any

from openai import OpenAI

from .base import BaseLLM


class OpenAIProvider(BaseLLM):
    """OpenAI 大模型"""

    def get_name(self) -> str:
        return "openai"

    def generate(self, prompt: str, config: dict[str, Any]) -> str:
        """
        使用 OpenAI 生成内容

        Args:
            prompt: 提示词
            config: 配置
                - api_key: API 密钥
                - model: 模型名称

        Returns:
            生成的内容
        """
        api_key = config.get("api_key", "")
        model = config.get("model", "gpt-4")

        if not api_key:
            raise ValueError("OpenAI API key 未配置")

        client = OpenAI(api_key=api_key)

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=2000
        )

        return response.choices[0].message.content
