"""配置文件管理模块"""
import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


class Config:
    """配置管理类，加载并处理 YAML 配置文件"""

    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self._config: dict = {}
        self._load()

    def _load(self):
        """加载配置文件"""
        load_dotenv()

        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as f:
            raw_config = yaml.safe_load(f)

        self._config = self._process_env_vars(raw_config)

    def _process_env_vars(self, obj: Any) -> Any:
        """处理环境变量引用 ${VAR_NAME}"""
        if isinstance(obj, dict):
            return {k: self._process_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._process_env_vars(item) for item in obj]
        elif isinstance(obj, str) and obj.startswith("${") and obj.endswith("}"):
            env_var = obj[2:-1]
            return os.getenv(env_var, "")
        return obj

    def get(self, key: str, default=None):
        """获取配置值，支持点号访问"""
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
            if value is None:
                return default
        return value

    @property
    def scheduler(self) -> dict:
        return self._config.get("scheduler", {})

    @property
    def fetcher(self) -> dict:
        return self._config.get("fetcher", {})

    @property
    def llm(self) -> dict:
        return self._config.get("llm", {})

    @property
    def publisher(self) -> dict:
        return self._config.get("publisher", {})

    @property
    def prompts(self) -> dict:
        return self._config.get("prompts", {})

    @property
    def search(self) -> dict:
        return self._config.get("search", {})
