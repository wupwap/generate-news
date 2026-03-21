from typing import Any

import httpx

from .base import BaseLLM


class DeepSeekProvider(BaseLLM):
    """DeepSeek 大模型"""

    DEFAULT_API_URL = "https://api.deepseek.com/v1/chat/completions"

    def get_name(self) -> str:
        return "deepseek"

    def generate(self, prompt: str, config: dict[str, Any]) -> str:
        """
        使用 DeepSeek 生成内容

        Args:
            prompt: 提示词
            config: 配置
                - api_key: API 密钥
                - model: 模型名称
                - api_url: API 地址（可选，默认使用官方）

        Returns:
            生成的内容
        """
        api_key = config.get("api_key", "")
        model = config.get("model", "deepseek-chat")
        api_url = config.get("api_url", self.DEFAULT_API_URL)

        if not api_key:
            raise ValueError("DeepSeek API key 未配置")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.8,
            "max_tokens": 2000
        }

        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                api_url,
                json=payload,
                headers=headers
            )
            response.raise_for_status()

            result = response.json()
            return result["choices"][0]["message"]["content"]
