# AI 新闻采集与内容发布系统设计

**日期**: 2026-03-19

---

## 1. 项目概述

**目标**: 实现一个可扩展的自动化系统，从 X 平台获取 AI 新闻，利用大模型生成小红书文案，并自动发布。

**核心原则**: 插件化架构，支持多平台、多模型扩展

---

## 2. 架构设计

```
                    ┌─────────────┐
                    │  Scheduler  │  (APScheduler)
                    └──────┬──────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
  ┌──────────┐      ┌──────────┐       ┌──────────┐
  │ Fetchers │      │  LLM     │       │ Publishers│
  │  - x.com │      │ Provider │       │ - xhs    │
  │  - other │      │  - openai│       │ - other  │
  └──────────┘      │  - deepseek    └──────────┘
                   └─────────────┘
                          │
                   ┌──────┴──────┐
                   │   Engine    │  (核心编排层)
                   └─────────────┘
```

---

## 3. 模块设计

### 3.1 核心模块

| 模块 | 职责 | 文件 |
|------|------|------|
| `Engine` | 任务编排、流程控制 | `engine.py` |
| `Scheduler` | 定时任务调度 | `scheduler.py` |
| `Config` | 配置管理 | `config.py` |

### 3.2 Fetchers（新闻获取）

```
fetchers/
├── __init__.py
├── base.py          # BaseFetcher 抽象类
├── x_com.py         # X 平台获取器
└── registry.py      # 获取器注册表
```

**BaseFetcher 接口**:
```python
class BaseFetcher(ABC):
    @abstractmethod
    def fetch(self, keywords: list[str]) -> list[NewsItem]:
        """获取新闻列表"""

    @abstractmethod
    def get_name(self) -> str:
        """获取器名称"""
```

### 3.3 LLM Providers（大模型）

```
llm/
├── __init__.py
├── base.py          # BaseLLM 抽象类
├── openai.py        # OpenAI 实现
├── deepseek.py      # DeepSeek 实现
└── registry.py      # 模型注册表
```

**BaseLLM 接口**:
```python
class BaseLLM(ABC):
    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """生成内容"""

    @abstractmethod
    def get_name(self) -> str:
        """模型名称"""
```

### 3.4 Publishers（内容发布）

```
publishers/
├── __init__.py
├── base.py          # BasePublisher 抽象类
├── xiaohongshu.py   # 小红书发布器（Playwright）
└── registry.py      # 发布器注册表
```

**BasePublisher 接口**:
```python
class BasePublisher(ABC):
    @abstractmethod
    def publish(self, content: str, images: list[str] = None) -> bool:
        """发布内容"""

    @abstractmethod
    def get_name(self) -> str:
        """发布器名称"""
```

---

## 4. 数据结构

### 4.1 NewsItem（新闻条目）
```python
@dataclass
class NewsItem:
    id: str
    title: str
    content: str
    url: str
    source: str
    published_at: datetime
```

### 4.2 GeneratedContent（生成内容）
```python
@dataclass
class GeneratedContent:
    original_news: NewsItem
    title: str          # 小红书标题
    body: str           # 小红书正文
    hashtags: list[str] # 话题标签
    images: list[str]   # 配图路径
```

---

## 5. 配置设计

```yaml
# config.yaml
scheduler:
  enabled: true
  interval_hours: 6    # 可配置
  keywords:
    - AI
    - Artificial Intelligence
    - LLM

fetcher:
  default: x_com
  sources:
    x_com:
      enabled: true
      type: playwright    # 使用 Playwright 网页爬取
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
    cookies_path: ./data/cookies.json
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
```

---

## 6. 核心流程

```
1. Scheduler 触发任务
       ↓
2. Engine 获取新闻列表 (Fetchers)
       ↓
3. Engine 调用 LLM 生成文案 (LLM Providers)
       ↓
4. Engine 发布内容 (Publishers)
       ↓
5. 记录日志和状态
```

---

## 7. 扩展性设计

### 7.1 新增新闻源
1. 在 `fetchers/` 下创建新的获取器类，继承 `BaseFetcher`
2. 在 `config.yaml` 的 `fetcher.sources` 中添加配置

### 7.2 新增大模型
1. 在 `llm/` 下创建新的模型类，继承 `BaseLLM`
2. 在 `config.yaml` 的 `llm.providers` 中添加配置

### 7.3 新增发布平台
1. 在 `publishers/` 下创建新的发布器类，继承 `BasePublisher`
2. 在 `config.yaml` 的 `publisher` 中添加配置

---

## 8. 错误处理

- **单点失败隔离**: 各模块独立try-catch，不影响整体流程
- **重试机制**: 发布失败时最多重试3次
- **日志记录**: 所有操作记录到日志文件
- **告警通知**: 失败时发送通知（可选）

---

## 9. 依赖

```txt
# requirements.txt
playwright>=1.40.0
openai>=1.10.0
httpx>=0.26.0
pyyaml>=6.0
apscheduler>=3.10.0
python-dotenv>=1.0.0
loguru>=0.7.0
```

---

## 10. 目录结构

```
generate-news/
├── config.yaml
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── engine.py          # 核心编排
│   ├── scheduler.py      # 定时调度
│   ├── config.py         # 配置加载
│   ├── fetchers/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── x_com.py
│   │   └── registry.py
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── openai.py
│   │   ├── deepseek.py
│   │   └── registry.py
│   └── publishers/
│       ├── __init__.py
│       ├── base.py
│       ├── xiaohongshu.py
│       └── registry.py
├── data/
│   └── cookies.json      # 浏览器cookies
├── logs/                 # 日志目录
└── main.py              # 入口文件
```

---

## 11. 验证方案

1. **单元测试**: 各模块独立测试
2. **集成测试**: 完整流程测试（可使用mock）
3. **手动验证**: 首次运行在 headless: false 模式下确认流程正确
