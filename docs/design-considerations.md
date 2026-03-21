# AI News Publisher 设计思路详解

> 本文档详细解释项目的架构设计和每个设计决策的考量

---

## 1. 整体架构：为什么选择模块化分层架构？

```
┌─────────────┐
│  Scheduler  │  ← 定时触发
└──────┬──────┘
       │
┌──────┴──────┐
│   Engine    │  ← 核心编排层
└──────┬──────┘
       │
  ┌────┼────┐
  ▼    ▼    ▼
Fetch  LLM  Pub
```

| 方案 | 优点 | 缺点 | 结论 |
|------|------|------|------|
| 单体脚本 | 简单直接 | 扩展性差，改一处动全身 | ❌ |
| 分层架构 | 职责清晰，易扩展 | 初期代码稍多 | ✅ |

### 为什么这样分层：

- **Scheduler** - 定时任务与业务逻辑解耦，换成 cron、Docker cron 都可以
- **Engine** - 业务流程编排中心，协调各模块
- **Fetchers/LLM/Publishers** - 插件化设计，新增平台只需添加文件

---

## 2. 配置管理：为什么要用 registry（注册表）模式？

```python
class FetcherRegistry:
    def __init__(self):
        self._fetchers: Dict[str, BaseFetcher] = {}
        self._register_default()

    def register(self, name: str, fetcher: BaseFetcher):
        self._fetchers[name] = fetcher

    def get(self, name: str) -> BaseFetcher:
        return self._fetchers[name]
```

| 设计 | 说明 |
|------|------|
| 基类 + 注册表 | 新增获取器只需写一个类，然后在注册表注册 |
| 配置文件驱动 | 不改代码，通过 yaml 配置切换实现 |

### 为什么不用简单 if/else：

```python
# ❌ 不好：每加一个源就要改代码
if source == "x_com":
    return XComFetcher()
elif source == "twitter":
    return TwitterFetcher()

# ✅ 好：插件化，新增一个类即可
registry.get(source)
```

---

## 3. 数据模型：为什么定义这些 dataclass？

```python
@dataclass
class NewsItem:
    id: str
    title: str
    content: str
    url: str
    source: str
    published_at: datetime
    metadata: dict
```

| 考量点 | 说明 |
|--------|------|
| **类型安全** | dataclass 提供类型提示，IDE 支持好 |
| **可比较** | 自动生成 `__eq__`，便于测试 |
| **不可变？** | 初始设计可改，后续可加 `frozen=True` |
| **metadata** | 预留扩展字段，不影响主结构 |

---

## 4. 为什么配置用 YAML + 环境变量？

```yaml
# config.yaml
llm:
  providers:
    deepseek:
      api_key: ${DEEPSEEK_API_KEY}  # 环境变量
```

| 方式 | 优点 | 缺点 |
|------|------|------|
| 纯 YAML | 配置集中 | 密钥明文不安全 |
| 纯环境变量 | 安全 | 多环境切换麻烦 |
| **YAML + ${VAR}** | 集中 + 安全 + 灵活 | 需要解析逻辑 |

### 实现逻辑：

```python
def _process_env_vars(self, obj):
    if isinstance(obj, str) and obj.startswith("${") and obj.endswith("}"):
        return os.getenv(obj[2:-1], "")  # 替换 ${VAR}
    return obj
```

---

## 5. Scheduler 为什么用 BlockingScheduler？

```python
scheduler = BlockingScheduler()
scheduler.add_job(task, trigger=IntervalTrigger(hours=6))
scheduler.start()
```

| Scheduler | 特点 | 适用场景 |
|-----------|------|----------|
| BlockingScheduler | 阻塞主线程 | 简单脚本/服务 |
| AsyncScheduler | 异步 | FastAPI/异步框架 |
| BackgroundScheduler | 后台线程 | 已有的 Flask/Django |

### 选择理由：

- 这是一个独立运行的脚本，不需要集成到 Web 框架
- BlockingScheduler 最简单，代码量最少

---

## 6. Playwright 为什么这样封装？

```python
class XComFetcher(BaseFetcher):
    def fetch(self, keywords, config):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            # ... 爬取逻辑
```

| 问题 | 解决方案 |
|------|----------|
| 浏览器资源释放 | 使用 `with` 上下文管理器，自动 close |
| Cookies 持久化 | 加载/保存 JSON 文件 |
| 反爬应对 | headless=True（可配置） |

---

## 7. LLM Provider 为什么区分 OpenAI 和 DeepSeek？

```python
# OpenAI - 用官方 SDK
from openai import OpenAI
client = OpenAI(api_key=api_key)
response = client.chat.completions.create(...)

# DeepSeek - 用 httpx 自己发请求
import httpx
response = httpx.post(url, json=payload, headers=headers)
```

| Provider | 原因 |
|----------|------|
| OpenAI | 有官方 SDK，功能完善，直接用 |
| DeepSeek | API 兼容 OpenAI 格式，但无官方 SDK，用 httpx 更轻量 |

### 为什么不统一封装：

- OpenAI SDK 封装了很多功能（重试、错误处理）
- DeepSeek 兼容 OpenAI 格式但不完全相同
- 保持简单，各自实现，后续可以抽象共性

---

## 8. 错误处理策略

```python
def run_task(self) -> TaskResult:
    try:
        news_list = self._fetch_news()
        for news in news_list:
            try:
                content = self._generate_content(news)
                self._publish(content)
            except Exception as e:  # 单条失败不影响其他
                logger.error(f"处理失败: {e}")
    except Exception as e:  # 整体失败
        result.success = False
```

| 层级 | 策略 |
|------|------|
| 单条新闻 | try-catch 隔离，失败记录日志继续处理 |
| 整体流程 | 记录 TaskResult.success 和 errors |
| 日志 | 用 loguru 分级记录，便于排查 |

---

## 9. 扩展性设计：如何新增一个新闻源？

### 只需 3 步：

1. 创建文件 `src/fetchers/reddit.py`

```python
class RedditFetcher(BaseFetcher):
    def fetch(self, keywords, config): ...
    def get_name(self): return "reddit"
```

2. 在 `registry.py` 注册

```python
from .reddit import RedditFetcher
self.register("reddit", RedditFetcher())
```

3. 在 `config.yaml` 配置

```yaml
fetcher:
  sources:
    reddit:
      enabled: true
```

**不需要改 Engine 代码** - 这就是插件化的好处。

---

## 10. Prompt 为什么要外置到配置文件？

```yaml
prompts:
  xiaohongshu: |
    请根据以下AI新闻生成...
```

| 方式 | 优点 | 缺点 |
|------|------|------|
| 代码内硬编码 | 无需配置 | 改 prompt 要改代码 |
| **配置文件** | 运营可调，无需发版 | 需要解析逻辑 |

### 实际场景：

- 小红书文案风格可能需要调整
- prompt 参数可能需要优化
- 外置后可以在不重发代码的情况下测试不同 prompt

---

## 11. API URL 为什么可配置？

### 原因：

- DeepSeek 官方 API 可能被墙
- 用户可能使用第三方代理/镜像站点
- 不同环境可能使用不同端点

### 配置示例：

```yaml
llm:
  providers:
    deepseek:
      enabled: true
      api_key: ${DEEPSEEK_API_KEY}
      model: deepseek-chat
      api_url: https://api.deepseek.com/v1/chat/completions  # 可选，支持第三方代理
```

---

## 设计原则总结

| 设计原则 | 体现 |
|----------|------|
| **开闭原则** | 新增功能只需添加文件，不改已有代码 |
| **单一职责** | 每个类/模块只做一件事 |
| **依赖注入** | Engine 接收 config，各模块可替换 |
| **配置驱动** | 行为由 yaml 控制，减少硬编码 |
| **日志先行** | 每个关键步骤都有日志 |
| **错误隔离** | 单点故障不影响整体流程 |
