# AI News Publisher Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 实现一个可扩展的自动化系统，从 X 平台获取 AI 新闻，利用大模型生成小红书文案，并自动发布。

**Architecture:** 模块化分层架构 - Scheduler → Engine → (Fetchers / LLM Providers / Publishers)

**Tech Stack:** Python + Playwright + APScheduler + OpenAI/DeepSeek API

---

## 实施顺序

### Phase 1: 基础设施搭建
1. 创建项目目录结构
2. 配置依赖文件
3. 配置管理系统

### Phase 2: 核心模块开发
4. 数据结构定义
5. 配置加载模块
6. 核心 Engine 模块
7. Scheduler 模块

### Phase 3: Fetchers 实现
8. Fetcher 基类和注册表
9. X.com Playwright Fetcher

### Phase 4: LLM Providers 实现
10. LLM 基类和注册表
11. OpenAI Provider
12. DeepSeek Provider

### Phase 5: Publishers 实现
13. Publisher 基类和注册表
14. 小红书 Playwright Publisher

### Phase 6: 入口和集成
15. 主入口文件
16. 完整流程测试

---

## Phase 1: 基础设施搭建

### Task 1: 创建项目目录结构

**Files:**
- Create: `C:\mydir\project-ai\generate-news\requirements.txt`
- Create: `C:\mydir\project-ai\generate-news\config.yaml`
- Create: `C:\mydir\project-ai\generate-news\src\__init__.py`
- Create: `C:\mydir\project-ai\generate-news\src\engine.py`
- Create: `C:\mydir\project-ai\generate-news\src\scheduler.py`
- Create: `C:\mydir\project-ai\generate-news\src\config.py`
- Create: `C:\mydir\project-ai\generate-news\src\models.py`
- Create: `C:\mydir\project-ai\generate-news\src\fetchers\__init__.py`
- Create: `C:\mydir\project-ai\generate-news\src\fetchers\base.py`
- Create: `C:\mydir\project-ai\generate-news\src\fetchers\x_com.py`
- Create: `C:\mydir\project-ai\generate-news\src\fetchers\registry.py`
- Create: `C:\mydir\project-ai\generate-news\src\llm\__init__.py`
- Create: `C:\mydir\project-ai\generate-news\src\llm\base.py`
- Create: `C:\mydir\project-ai\generate-news\src\llm\openai_provider.py`
- Create: `C:\mydir\project-ai\generate-news\src\llm\deepseek_provider.py`
- Create: `C:\mydir\project-ai\generate-news\src\llm\registry.py`
- Create: `C:\mydir\project-ai\generate-news\src\publishers\__init__.py`
- Create: `C:\mydir\project-ai\generate-news\src\publishers\base.py`
- Create: `C:\mydir\project-ai\generate-news\src\publishers\xiaohongshu.py`
- Create: `C:\mydir\project-ai\generate-news\src\publishers\registry.py`
- Create: `C:\mydir\project-ai\generate-news\main.py`
- Create: `C:\mydir\project-ai\generate-news\data\.gitkeep`
- Create: `C:\mydir\project-ai\generate-news\logs\.gitkeep`
- Create: `C:\mydir\project-ai\generate-news\.env.example`

**Step 1: 创建 requirements.txt**

```txt
playwright>=1.40.0
openai>=1.10.0
httpx>=0.26.0
pyyaml>=6.0
apscheduler>=3.10.0
python-dotenv>=1.0.0
loguru>=0.7.0
```

**Step 2: 创建 config.yaml**

```yaml
scheduler:
  enabled: true
  interval_hours: 6
  keywords:
    - AI
    - Artificial Intelligence
    - LLM
    - GPT
    - ChatGPT

fetcher:
  default: x_com
  sources:
    x_com:
      enabled: true
      type: playwright
      keywords_from_config: true
      search_url: https://x.com/search?q={keyword}
      cookies_path: ./data/x_cookies.json

llm:
  default: deepseek
  providers:
    openai:
      enabled: true
      api_key: ${OPENAI_API_KEY}
      model: gpt-4
    deepseek:
      enabled: true
      api_key: ${DEEPSEEK_API_KEY}
      model: deepseek-chat
      api_url: https://api.deepseek.com/v1/chat/completions  # 可选，支持第三方代理

publisher:
  default: xiaohongshu
  xiaohongshu:
    enabled: true
    cookies_path: ./data/xhs_cookies.json
    headless: false

prompts:
  xiaohongshu: |
    请根据以下AI新闻生成一篇小红书文案：
    {news_content}

    要求：
    - 语言生动有趣
    - 使用小红书风格
    - 适当添加emoji
    - 包含话题标签
    - 标题吸引眼球
```

**Step 3: 创建 .env.example**

```bash
# OpenAI
OPENAI_API_KEY=your_openai_api_key_here

# DeepSeek
DEEPSEEK_API_KEY=your_deepseek_api_key_here
```

**Step 4: 创建目录占位文件**

```bash
# 创建 data 和 logs 目录的 .gitkeep
touch data/.gitkeep
touch logs/.gitkeep
```

---

## Phase 2: 核心模块开发

### Task 2: 数据结构定义

**Files:**
- Create: `src/models.py`

**Step 1: 创建 models.py**

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class NewsItem:
    """新闻条目"""
    id: str
    title: str
    content: str
    url: str
    source: str
    published_at: datetime
    metadata: dict = field(default_factory=dict)


@dataclass
class GeneratedContent:
    """生成的内容"""
    original_news: NewsItem
    title: str
    body: str
    hashtags: list[str] = field(default_factory=list)
    images: list[str] = field(default_factory=list)


@dataclass
class TaskResult:
    """任务执行结果"""
    success: bool
    news_count: int = 0
    published_count: int = 0
    errors: list[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)
```

---

### Task 3: 配置加载模块

**Files:**
- Create: `src/config.py`

**Step 1: 创建 config.py**

```python
import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


class Config:
    """配置管理"""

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
```

---

### Task 4: Engine 核心模块

**Files:**
- Modify: `src/engine.py`

**Step 1: 创建 engine.py**

```python
from loguru import logger

from .config import Config
from .models import NewsItem, GeneratedContent, TaskResult
from .fetchers.registry import FetcherRegistry
from .llm.registry import LLMRegistry
from .publishers.registry import PublisherRegistry


class Engine:
    """核心编排引擎"""

    def __init__(self, config: Config):
        self.config = config
        self.fetcher_registry = FetcherRegistry()
        self.llm_registry = LLMRegistry()
        self.publisher_registry = PublisherRegistry()

    def run_task(self) -> TaskResult:
        """执行一个完整的任务"""
        logger.info("开始执行任务")

        result = TaskResult(success=True)

        try:
            # 1. 获取新闻
            news_list = self._fetch_news()
            result.news_count = len(news_list)
            logger.info(f"获取到 {len(news_list)} 条新闻")

            if not news_list:
                logger.warning("没有获取到新闻，任务结束")
                return result

            # 2. 对每条新闻生成文案并发布
            for news in news_list:
                try:
                    content = self._generate_content(news)
                    published = self._publish(content)
                    if published:
                        result.published_count += 1
                    logger.info(f"新闻处理完成: {news.title}")
                except Exception as e:
                    error_msg = f"处理新闻失败: {news.title}, 错误: {str(e)}"
                    logger.error(error_msg)
                    result.errors.append(error_msg)

        except Exception as e:
            result.success = False
            result.errors.append(f"任务执行失败: {str(e)}")
            logger.exception("任务执行失败")

        logger.info(f"任务完成: 成功={result.success}, 新闻数={result.news_count}, 发布数={result.published_count}")
        return result

    def _fetch_news(self) -> list[NewsItem]:
        """获取新闻"""
        fetcher_config = self.config.fetcher
        default_fetcher = fetcher_config.get("default", "x_com")
        sources = fetcher_config.get("sources", {})

        fetcher_cfg = sources.get(default_fetcher, {})
        if not fetcher_cfg.get("enabled", False):
            logger.warning(f"Fetcher {default_fetcher} 未启用")
            return []

        fetcher = self.fetcher_registry.get(default_fetcher)
        keywords = self.config.scheduler.get("keywords", [])

        return fetcher.fetch(keywords, fetcher_cfg)

    def _generate_content(self, news: NewsItem) -> GeneratedContent:
        """生成内容"""
        llm_config = self.config.llm
        default_llm = llm_config.get("default", "deepseek")
        providers = llm_config.get("providers", {})

        llm_cfg = providers.get(default_llm, {})
        if not llm_cfg.get("enabled", False):
            raise ValueError(f"LLM {default_llm} 未启用")

        llm = self.llm_registry.get(default_llm)

        # 构建 prompt
        prompt_template = self.config.prompts.get("xiaohongshu", "")
        prompt = prompt_template.format(news_content=f"标题: {news.title}\n内容: {news.content}")

        # 生成内容
        generated = llm.generate(prompt, llm_cfg)

        # 简单解析生成结果（实际应该更智能地解析）
        lines = generated.strip().split("\n")
        title = lines[0] if lines else news.title[:50]
        body = "\n".join(lines[1:]) if len(lines) > 1 else generated

        # 提取话题标签
        hashtags = []
        for line in lines:
            if line.startswith("#"):
                hashtags.append(line.strip())

        return GeneratedContent(
            original_news=news,
            title=title,
            body=body,
            hashtags=hashtags
        )

    def _publish(self, content: GeneratedContent) -> bool:
        """发布内容"""
        publisher_config = self.config.publisher
        default_publisher = publisher_config.get("default", "xiaohongshu")

        publisher_cfg = publisher_config.get(default_publisher, {})
        if not publisher_cfg.get("enabled", False):
            logger.warning(f"Publisher {default_publisher} 未启用")
            return False

        publisher = self.publisher_registry.get(default_publisher)

        full_content = f"{content.title}\n\n{content.body}\n\n" + " ".join(content.hashtags)

        return publisher.publish(full_content, content.images)
```

---

### Task 5: Scheduler 模块

**Files:**
- Modify: `src/scheduler.py`

**Step 1: 创建 scheduler.py**

```python
import signal
import sys
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from .config import Config
from .engine import Engine


class NewsScheduler:
    """新闻调度器"""

    def __init__(self, config: Config):
        self.config = config
        self.scheduler = BlockingScheduler()
        self.engine = Engine(config)
        self._setup_logging()

    def _setup_logging(self):
        """配置日志"""
        logger.add(
            "logs/scheduler_{time}.log",
            rotation="1 day",
            retention="7 days",
            level="INFO"
        )

    def start(self):
        """启动调度器"""
        scheduler_config = self.config.scheduler

        if not scheduler_config.get("enabled", False):
            logger.info("调度器未启用，直接运行一次任务")
            self.run_once()
            return

        interval_hours = scheduler_config.get("interval_hours", 6)

        self.scheduler.add_job(
            self.run_once,
            trigger=IntervalTrigger(hours=interval_hours),
            id="news_task",
            name="AI News Publisher",
            replace_existing=True
        )

        logger.info(f"调度器已启动，每 {interval_hours} 小时执行一次")

        # 设置优雅退出
        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            self._shutdown()

    def run_once(self):
        """执行一次任务"""
        logger.info("=" * 50)
        logger.info("开始执行任务")
        try:
            result = self.engine.run_task()
            if result.success:
                logger.info(f"任务成功完成: 获取{result.news_count}条，发布{result.published_count}条")
            else:
                logger.error(f"任务执行失败: {result.errors}")
        except Exception as e:
            logger.exception(f"任务执行异常: {e}")
        logger.info("=" * 50)

    def _shutdown(self, signum=None, frame=None):
        """优雅关闭"""
        logger.info("正在关闭调度器...")
        self.scheduler.shutdown(wait=True)
        logger.info("调度器已关闭")
        sys.exit(0)
```

---

## Phase 3: Fetchers 实现

### Task 6: Fetcher 基类和注册表

**Files:**
- Modify: `src/fetchers/base.py`
- Modify: `src/fetchers/registry.py`

**Step 1: 创建 fetchers/base.py**

```python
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
```

**Step 2: 创建 fetchers/registry.py**

```python
from typing import Dict, Type

from .base import BaseFetcher


class FetcherRegistry:
    """获取器注册表"""

    def __init__(self):
        self._fetchers: Dict[str, BaseFetcher] = {}
        self._register_default()

    def _register_default(self):
        """注册默认获取器"""
        from .x_com import XComFetcher

        self.register("x_com", XComFetcher())

    def register(self, name: str, fetcher: BaseFetcher):
        """注册获取器"""
        self._fetchers[name] = fetcher

    def get(self, name: str) -> BaseFetcher:
        """获取获取器"""
        if name not in self._fetchers:
            raise ValueError(f"未知的获取器: {name}")
        return self._fetchers[name]

    def list(self) -> list[str]:
        """列出所有获取器"""
        return list(self._fetchers.keys())
```

---

### Task 7: X.com Playwright Fetcher

**Files:**
- Modify: `src/fetchers/x_com.py`

**Step 1: 创建 x_com.py**

```python
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright, Browser, Page

from .base import BaseFetcher
from ..models import NewsItem


class XComFetcher(BaseFetcher):
    """X.com 新闻获取器（Playwright）"""

    def __init__(self):
        self.browser: Browser | None = None
        self.page: Page | None = None

    def get_name(self) -> str:
        return "x_com"

    def fetch(self, keywords: list[str], config: dict[str, Any]) -> list[NewsItem]:
        """
        从 X.com 获取新闻

        Args:
            keywords: 搜索关键词
            config: 配置信息
                - search_url: 搜索 URL 模板
                - cookies_path: cookies 文件路径

        Returns:
            新闻列表
        """
        cookies_path = config.get("cookies_path", "./data/x_cookies.json")
        search_url_template = config.get("search_url", "https://x.com/search?q={keyword}")

        news_items = []

        try:
            self._init_browser(cookies_path)

            for keyword in keywords:
                logger.info(f"搜索关键词: {keyword}")
                search_url = search_url_template.format(keyword=keyword)
                items = self._search_keyword(search_url, keyword)
                news_items.extend(items)

        except Exception as e:
            logger.exception(f"获取新闻失败: {e}")
        finally:
            self._close()

        return news_items

    def _init_browser(self, cookies_path: str):
        """初始化浏览器"""
        from loguru import logger

        with sync_playwright() as p:
            self.browser = p.chromium.launch(headless=True)
            self.context = self.browser.new_context()

            # 加载 cookies
            cookies_file = Path(cookies_path)
            if cookies_file.exists():
                with open(cookies_file, "r") as f:
                    cookies = json.load(f)
                    self.context.add_cookies(cookies)
                logger.info("已加载 cookies")

            self.page = self.context.new_page()

    def _search_keyword(self, url: str, keyword: str) -> list[NewsItem]:
        """搜索关键词"""
        from loguru import logger

        self.page.goto(url)
        self.page.wait_for_load_state("networkidle")

        # 滚动加载更多内容
        for _ in range(3):
            self.page.evaluate("window.scrollBy(0, 1000)")
            self.page.wait_for_timeout(1000)

        # 提取推文
        tweets = self.page.query_selector_all('article[data-testid="tweet"]')

        news_items = []
        for tweet in tweets:
            try:
                # 获取文本内容
                text_elem = tweet.query_selector('div[data-testid="tweetText"]')
                content = text_elem.inner_text() if text_elem else ""

                if not content:
                    continue

                # 获取时间
                time_elem = tweet.query_selector("time")
                time_str = time_elem.get_attribute("datetime") if time_elem else ""

                # 获取链接
                link_elem = tweet.query_selector("a[href*='/status/']")
                url_path = link_elem.get_attribute("href") if link_elem else ""
                tweet_url = f"https://x.com{url_path}" if url_path else ""

                # 提取标题（取前50字符）
                title = content[:50] + "..." if len(content) > 50 else content

                news_item = NewsItem(
                    id=str(uuid.uuid4()),
                    title=title,
                    content=content,
                    url=tweet_url,
                    source="x_com",
                    published_at=datetime.fromisoformat(time_str.replace("Z", "+00:00")) if time_str else datetime.now(),
                    metadata={"keyword": keyword}
                )
                news_items.append(news_item)

            except Exception as e:
                logger.warning(f"解析推文失败: {e}")
                continue

        logger.info(f"从关键词 '{keyword}' 获取到 {len(news_items)} 条推文")
        return news_items

    def _close(self):
        """关闭浏览器"""
        if self.browser:
            self.browser.close()
```

---

## Phase 4: LLM Providers 实现

### Task 8: LLM 基类和注册表

**Files:**
- Modify: `src/llm/base.py`
- Modify: `src/llm/registry.py`

**Step 1: 创建 llm/base.py**

```python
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
```

**Step 2: 创建 llm/registry.py**

```python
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
```

---

### Task 9: OpenAI Provider

**Files:**
- Modify: `src/llm/openai_provider.py`

**Step 1: 创建 openai_provider.py**

```python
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
```

---

### Task 10: DeepSeek Provider

**Files:**
- Modify: `src/llm/deepseek_provider.py`

**Step 1: 创建 deepseek_provider.py**

```python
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
```

---

## Phase 5: Publishers 实现

### Task 11: Publisher 基类和注册表

**Files:**
- Modify: `src/publishers/base.py`
- Modify: `src/publishers/registry.py`

**Step 1: 创建 publishers/base.py**

```python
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
```

**Step 2: 创建 publishers/registry.py**

```python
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

        self.register("xiaohongshu", XiaoHongShuPublisher())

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
```

---

### Task 12: 小红书 Playwright Publisher

**Files:**
- Modify: `src/publishers/xiaohongshu.py`

**Step 1: 创建 xiaohongshu.py**

```python
import json
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright, Browser, Page

from .base import BasePublisher


class XiaoHongShuPublisher(BasePublisher):
    """小红书发布器（Playwright）"""

    def get_name(self) -> str:
        return "xiaohongshu"

    def publish(self, content: str, images: list[str] = None, config: dict[str, Any] = None) -> bool:
        """
        发布到小红书

        Args:
            content: 发布内容
            images: 图片路径列表
            config: 配置
                - cookies_path: cookies 文件路径
                - headless: 是否无头模式

        Returns:
            是否发布成功
        """
        from loguru import logger

        config = config or {}
        cookies_path = config.get("cookies_path", "./data/xhs_cookies.json")
        headless = config.get("headless", False)

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=headless)
                context = browser.new_context(viewport={"width": 1280, "height": 720})
                page = context.new_page()

                # 加载 cookies
                cookies_file = Path(cookies_path)
                if cookies_file.exists():
                    with open(cookies_file, "r") as f:
                        cookies = json.load(f)
                        context.add_cookies(cookies)
                    logger.info("已加载小红书 cookies")
                else:
                    logger.warning(f"Cookies 文件不存在: {cookies_path}")
                    logger.info("请先手动登录小红书并导出 cookies")

                # 访问小红书发布页面
                page.goto("https://creator.xiaohongshu.com/publish/publish")
                page.wait_for_load_state("networkidle")

                # 检查是否需要登录
                if page.query_selector('.login-btn, [class*="login"]'):
                    logger.error("未登录小红书，请先手动登录")
                    browser.close()
                    return False

                # 点击发布按钮（需要根据实际页面调整）
                # 这里需要根据实际的页面结构来编写

                logger.info("发布流程需要根据实际页面结构调整")
                browser.close()
                return True

        except Exception as e:
            logger.exception(f"小红书发布失败: {e}")
            return False
```

---

## Phase 6: 入口和集成

### Task 13: 主入口文件

**Files:**
- Modify: `main.py`

**Step 1: 创建 main.py**

```python
import sys
from pathlib import Path

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config
from src.scheduler import NewsScheduler
from loguru import logger


def main():
    """主入口"""
    # 配置日志
    logger.add(
        "logs/app_{time}.log",
        rotation="1 day",
        retention="7 days",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
    )

    logger.info("启动 AI News Publisher")

    try:
        # 加载配置
        config = Config("config.yaml")
        logger.info("配置加载成功")

        # 启动调度器
        scheduler = NewsScheduler(config)
        scheduler.start()

    except FileNotFoundError as e:
        logger.error(f"配置文件错误: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
```

---

### Task 14: 完善各模块 __init__.py

**Files:**
- Modify: `src/__init__.py`
- Modify: `src/fetchers/__init__.py`
- Modify: `src/llm/__init__.py`
- Modify: `src/publishers/__init__.py`

**Step 1: 创建各模块的 __init__.py**

```python
# src/__init__.py
"""AI News Publisher - 从 X 平台获取 AI 新闻并发布到小红书"""

__version__ = "0.1.0"
```

```python
# src/fetchers/__init__.py
"""新闻获取模块"""
```

```python
# src/llm/__init__.py
"""大模型模块"""
```

```python
# src/publishers/__init__.py
"""内容发布模块"""
```

---

## 验证方案

1. **安装依赖**: `pip install -r requirements.txt`
2. **安装 Playwright 浏览器**: `playwright install chromium`
3. **配置环境变量**: 复制 `.env.example` 为 `.env` 并填入 API Key
4. **导出 Cookies**:
   - 使用浏览器扩展（如 EditThisCookie）导出 X.com 和小红书的 cookies 到 `data/` 目录
5. **测试运行**:
   - 首次运行先设置 `headless: false` 观察流程
   - 运行 `python main.py`

---

## Plan Complete

**Two execution options:**

**1. Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** - Open new session with executing_plans, batch execution with checkpoints

Which approach?
