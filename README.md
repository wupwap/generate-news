# AI News Publisher

> 从 X 平台获取 AI 新闻，利用大模型生成小红书文案，并自动发布

## 功能特性

- 📰 **新闻获取** - 从 X (Twitter) 平台获取 AI 相关新闻
- 🤖 **AI 写作** - 使用大模型（DeepSeek/OpenAI）生成小红书风格文案
- 📱 **自动发布** - 使用 Playwright 浏览器自动化发布到小红书
- ⏰ **定时任务** - 支持配置定时执行间隔
- 🔌 **插件化设计** - 轻松扩展新的数据源、模型和发布平台

## 系统架构

```
                         ┌─────────────┐
                         │  Scheduler  │  (APScheduler 定时触发)
                         └──────┬──────┘
                                │
                    ┌───────────┴───────────┐
                    │                       │
              ┌─────┴─────┐           ┌─────┴─────┐
              │ 定时触发   │           │ 手动运行   │
              └─────┬─────┘           └─────┬─────┘
                    │                       │
                    ▼                       ▼
              ┌─────────────────────────────────────────┐
              │              Engine (核心编排)            │
              │  - 调度 Fetcher 获取新闻                   │
              │  - 调度 LLM 生成内容                        │
              │  - 调度 Searcher 深度搜索                   │
              │  - 调度 Publisher 发布                      │
              └────────────────────┬────────────────────┘
                                   │
        ┌──────────────┬───────────┼───────────┬──────────────┐
        ▼              ▼           ▼           ▼              ▼
   ┌─────────┐   ┌─────────┐  ┌─────────┐  ┌─────────┐
   │ Fetchers│   │   LLM  │  │ Searchers│  │Publishers│
   │         │   │        │  │          │  │          │
   │-X Fetcher   │-DeepSeek│  │-Browser  │  │-小红书    │
   │  ↓      │   │-OpenAI │  │  ↓      │  │-其他     │
   │Accessor │   └─────────┘  │Accessor │  └─────────┘
   │(底层)   │                │(底层)   │
   └─────────┘                └─────────┘
```

### 模块职责

| 模块 | 职责 | 调用关系 |
|------|------|----------|
| **Scheduler** | 定时触发 | 触发 Engine |
| **Engine** | 流程编排 | 调度所有模块 |
| **Fetchers** | 新闻获取 | 内部调用 Accessor |
| **LLM** | 内容生成 | 被 Engine 直接调用 |
| **Searchers** | 深度搜索 | 内部调用 Accessor |
| **Publishers** | 内容发布 | 被 Engine 直接调用 |
| **Accessors** | 底层访问 | 被 Fetcher/Searcher 内部调用 |

### 核心流程

**普通模式（快速发布）**：
```
Scheduler 触发
       ↓
Engine 调度 Fetcher 获取新闻 → Accessor（底层）
       ↓
Engine 调度 LLM 生成小红书文案
       ↓
Engine 调度 Publisher 发布
       ↓
记录日志
```

**深度文章模式（高质量内容）**：
```
Scheduler 触发
       ↓
Engine 调度 Fetcher 获取新闻 → Accessor（底层）
       ↓
Engine 调度 LLM 生成搜索计划 (search_plan prompt)
       ↓
Engine 调度 Searcher 深度搜索 → Accessor（底层）
       ↓
Engine 调度 LLM 生成深度文章 (deep_article prompt)
       ↓
Engine 调度 Publisher 发布
       ↓
记录日志
```

## 环境要求

- Python 3.10+
- Chrome/Chromium 浏览器（用于 Playwright）

## 快速开始

### 1. 克隆项目

```bash
git clone <repo-url>
cd generate-news
```

### 2. 创建虚拟环境（推荐）

```bash
# 使用 venv
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 安装 Playwright 浏览器

#### Windows

```bash
# 安装 Playwright（如果已安装 requirements.txt，这步可能已跳过）
pip install playwright

# 安装 Chromium 浏览器
playwright install chromium

# 或者安装所有浏览器
playwright install
```

#### Linux/Mac

```bash
# 安装 Playwright
pip install playwright

# 安装 Chromium 依赖（Linux 可能需要系统依赖）
playwright install-deps

# 安装浏览器
playwright install chromium
```

> **注意**：如果安装失败，Windows 上可能需要先安装 Visual C++ Redistributable。

#### 验证安装

```bash
# 测试 Playwright 是否正常工作
python -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start(); b = p.chromium.launch(); b.close(); print('Playwright OK')"
```

---

### 5. 配置环境变量

```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

编辑 `.env` 文件，填入你的 API Keys：

```bash
# .env 文件内容
OPENAI_API_KEY=your_openai_api_key_here
DEEPSEEK_API_KEY=your_deepseek_api_key_here
```

#### 获取 API Keys

| 服务 | 获取地址 | 说明 |
|------|----------|------|
| OpenAI | https://platform.openai.com/api-keys | 需要付费使用 |
| DeepSeek | https://platform.deepseek.com/ | 注册送额度 |

---

### 6. 导出浏览器 Cookies

由于 X (Twitter) 和小红书都需要登录才能访问内容，你需要导出浏览器 Cookies。

#### 准备工作

1. 建议使用 **Chrome** 浏览器（Playwright 对 Chrome 支持最好）
2. 如果有多因素认证，建议先关闭，否则 Cookie 可能会很快失效
3. 建议使用 **无痕模式** 浏览器进行登录，避免 Cookie 包含过多会话信息

#### 方法一：使用浏览器扩展（推荐）

**步骤：**

1. **安装 Chrome 扩展**
   - [Cookie-Editor](https://chrome.google.com/webstore/detail/cookie-editor/nclkfbaleoeckknbkkkoeiinojnhepha)（推荐）
   - 或 [EditThisCookie](https://chrome.google.com/webstore/detail/editthiscookie/fngmhnnpilhplaeedifhccceomclgfbg)

2. **导出 X.com Cookies**

   a. 打开浏览器，登录 **X.com** (https://x.com)

   b. 确保已完全加载并可以看到时间线

   c. 点击浏览器工具栏的 **Cookie-Editor** 扩展图标

   d. 点击 **"Export"** 按钮（导出为 JSON）

   e. 将导出的 JSON 内容复制到剪贴板

   f. 在项目目录创建 `data/x_cookies.json`，粘贴内容并保存

3. **导出小红书 Cookies**

   a. 打开浏览器，登录 **小红书创作者中心** (https://creator.xiaohongshu.com)

   b. 确保已登录并能看到发布页面

   c. 同样点击 **Cookie-Editor** 扩展，点击 **"Export"**

   d. 创建 `data/xhs_cookies.json`，粘贴内容并保存

4. **验证 Cookies 文件**

   ```bash
   # 检查文件是否存在且有内容
   # Windows
   dir data\

   # Linux/Mac
   ls -la data/
   ```

   文件内容应该类似：
   ```json
   [
     {
       "domain": ".x.com",
       "name": "auth_token",
       "value": "xxx...",
       ...
     }
   ]
   ```

#### 方法二：使用 Playwright 脚本（更可靠）

如果方法一不生效，可以使用 Playwright 脚本手动保存：

1. **创建保存脚本**

   ```bash
   # 在项目根目录创建脚本
   ```

   创建 `scripts/save_x_cookies.py`：

   ```python
   """保存 X.com Cookies 的脚本"""
   import json
   import os
   from playwright.sync_api import sync_playwright

   def save_x_cookies():
       cookies_file = "data/x_cookies.json"

       with sync_playwright() as p:
           # 启动浏览器（设置更大窗口）
           browser = p.chromium.launch(headless=False)
           context = browser.new_context(
               viewport={"width": 1280, "height": 720},
               user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
           )
           page = context.new_page()

           print("=" * 50)
           print("请在打开的浏览器中手动登录 X.com")
           print("登录完成后，浏览器会自动关闭并保存 Cookie")
           print("=" * 50)

           # 访问 X.com
           page.goto("https://x.com")

           # 等待用户登录完成
           # 方法1：等待 URL 变化（登录后跳转到首页）
           page.wait_for_url("https://x.com/home", timeout=120000)

           # 额外等待确保 Cookie 加载完成
           page.wait_for_timeout(2000)

           # 获取 Cookies
           cookies = context.cookies()

           # 确保目录存在
           os.makedirs("data", exist_ok=True)

           # 保存到文件
           with open(cookies_file, "w", encoding="utf-8") as f:
               json.dump(cookies, f, indent=2)

           print(f"Cookies 已保存到: {cookies_file}")
           print(f"共 {len(cookies)} 个 Cookie")

           browser.close()

   if __name__ == "__main__":
       save_x_cookies()
   ```

   创建 `scripts/save_xhs_cookies.py`：

   ```python
   """保存小红书 Cookies 的脚本"""
   import json
   import os
   from playwright.sync_api import sync_playwright

   def save_xhs_cookies():
       cookies_file = "data/xhs_cookies.json"

       with sync_playwright() as p:
           browser = p.chromium.launch(headless=False)
           context = browser.new_context(
               viewport={"width": 1280, "height": 720}
           )
           page = context.new_page()

           print("=" * 50)
           print("请在打开的浏览器中手动登录小红书创作者中心")
           print("登录完成后，浏览器会自动关闭并保存 Cookie")
           print("=" * 50)

           # 访问小红书创作者中心
           page.goto("https://creator.xiaohongshu.com")

           # 等待用户登录（页面顶部出现用户名或跳转到发布页）
           # 小红书登录后可能会跳转
           try:
               page.wait_for_url("**/creator.xiaohongshu.com/**", timeout=120000)
           except:
               pass

           page.wait_for_timeout(2000)

           cookies = context.cookies()

           os.makedirs("data", exist_ok=True)

           with open(cookies_file, "w", encoding="utf-8") as f:
               json.dump(cookies, f, indent=2)

           print(f"Cookies 已保存到: {cookies_file}")
           print(f"共 {len(cookies)} 个 Cookie")

           browser.close()

   if __name__ == "__main__":
       save_xhs_cookies()
   ```

2. **运行脚本**

   ```bash
   # 保存 X.com Cookies
   python scripts/save_x_cookies.py

   # 浏览器会自动打开，等待你手动登录
   # 登录完成后会自动保存
   ```

   ```bash
   # 保存小红书 Cookies
   python scripts/save_xhs_cookies.py
   ```

3. **登录时注意事项**

   - **X.com 登录**：
     - 输入用户名和密码
     - 如果需要验证码，看验证码完成
     - 如果有多因素认证，输入验证码
     - 登录成功后等待自动关闭

   - **小红书登录**：
     - 使用手机扫码登录更稳定
     - 扫码后确认登录

#### 方法三：使用开发者工具

1. 登录 X.com
2. 按 `F12` 打开开发者工具
3. 切换到 **Application**（应用）标签
4. 左侧展开 **Cookies** → **https://x.com**
5. 右键点击域名，选择 **Export**
6. 保存为 `data/x_cookies.json`

同样方法导出小红书 Cookie。

---

### 7. 验证 Cookies 有效性

创建测试脚本 `scripts/test_cookies.py`：

```python
"""测试 Cookies 是否有效的脚本"""
import json
from playwright.sync_api import sync_playwright

def test_cookies():
    # 测试 X.com
    print("测试 X.com Cookies...")
    try:
        with open("data/x_cookies.json", "r") as f:
            cookies = json.load(f)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            context.add_cookies(cookies)

            page = context.new_page()
            page.goto("https://x.com/home")
            page.wait_for_timeout(2000)

            # 检查是否需要登录（页面元素）
            if page.query_selector('[data-testid="primaryColumn"]'):
                print("  ✓ X.com Cookies 有效")
            else:
                print("  ✗ X.com Cookies 可能已失效")

            browser.close()
    except Exception as e:
        print(f"  ✗ X.com Cookies 测试失败: {e}")

    # 测试小红书
    print("测试小红书 Cookies...")
    try:
        with open("data/xhs_cookies.json", "r") as f:
            cookies = json.load(f)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            context.add_cookies(cookies)

            page = context.new_page()
            page.goto("https://creator.xiaohongshu.com")
            page.wait_for_timeout(2000)

            # 检查是否需要登录
            if "creator" in page.url:
                print("  ✓ 小红书 Cookies 有效")
            else:
                print("  ✗ 小红书 Cookies 可能已失效")

            browser.close()
    except Exception as e:
        print(f"  ✗ 小红书 Cookies 测试失败: {e}")

if __name__ == "__main__":
    test_cookies()
```

运行测试：

```bash
python scripts/test_cookies.py
```

预期输出：
```
测试 X.com Cookies...
  ✓ X.com Cookies 有效
测试小红书 Cookies...
  ✓ 小红书 Cookies 有效
```

---

### 9. 修改配置文件

编辑 `config.yaml`：

```yaml
scheduler:
  enabled: true          # 是否启用定时任务
  interval_hours: 6      # 执行间隔（小时）
  keywords:              # 搜索关键词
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
      cookies_path: ./data/x_cookies.json  # 你的 cookies 路径

llm:
  default: deepseek      # 使用哪个模型
  providers:
    openai:
      enabled: true
      api_key: ${OPENAI_API_KEY}
      model: gpt-4
    deepseek:
      enabled: true
      api_key: ${DEEPSEEK_API_KEY}
      model: deepseek-chat

publisher:
  default: xiaohongshu
  xiaohongshu:
    enabled: true
    cookies_path: ./data/xhs_cookies.json
    headless: false      # 调试时设为 false
```

### 10. 运行测试

```bash
# 先测试配置是否正确
python -c "from src.config import Config; c = Config(); print('配置加载成功')"

# 禁用定时任务，运行一次（使用默认 fetcher）
# 修改 config.yaml 中 scheduler.enabled: false
python main.py

# 手动输入模式（交互式输入话题/URL/文章内容）
python main.py --fetcher user_shell_input

# 指定配置文件
python main.py --config custom_config.yaml
```

## 配置说明

### 调度器配置 (scheduler)

| 配置项 | 类型 | 说明 |
|--------|------|------|
| enabled | bool | 是否启用定时任务 |
| interval_hours | int | 执行间隔（小时） |
| keywords | list | 搜索关键词列表 |

### 新闻获取配置 (fetcher)

| 配置项 | 类型 | 说明 |
|--------|------|------|
| default | string | 使用的获取器名称 |
| sources.\*.enabled | bool | 是否启用该数据源 |
| sources.\*.cookies_path | string | Cookies 文件路径 |
| sources.\*.search_url | string | 搜索 URL 模板 |

### LLM 配置 (llm)

| 配置项 | 类型 | 说明 |
|--------|------|------|
| default | string | 使用的大模型 |
| providers.\*.enabled | bool | 是否启用该模型 |
| providers.\*.api_key | string | API 密钥（支持 ${ENV_VAR}） |
| providers.\*.model | string | 模型名称 |
| providers.\*.api_url | string | API 地址（可选，支持第三方代理） |

### 发布器配置 (publisher)

| 配置项 | 类型 | 说明 |
|--------|------|------|
| default | string | 使用的发布器 |
| xiaohongshu.enabled | bool | 是否启用小红书发布 |
| xiaohongshu.cookies_path | string | Cookies 文件路径 |
| xiaohongshu.headless | bool | 是否使用无头模式 |
| xiaohongshu.max_per_run | int | 每次最多发布数量 |
| xiaohongshu.deduplicate | bool | 是否去重 |

### 浏览器配置 (browser)

| 配置项 | 类型 | 说明 |
|--------|------|------|
| x_com.enabled | bool | 是否启用 X 浏览器访问 |
| x_com.driver | string | 驱动类型（playwright） |
| x_com.cookies_path | string | X Cookies 文件路径 |
| x_com.headless | bool | 是否使用无头模式 |
| x_com.scroll_times | int | 滚动加载次数 |
| x_com.wait_after_load | int | 加载后等待时间(毫秒) |

### 搜索配置 (search)

| 配置项 | 类型 | 说明 |
|--------|------|------|
| enabled | bool | 是否启用深度搜索功能 |
| default_sources | list | 默认搜索来源列表 |
| max_results_per_source | int | 每个来源最大结果数 |
| timeout_per_source | int | 每个来源超时时间(秒) |
| concurrency | int | 并发搜索数 |

### Prompt 配置 (prompts)

可自定义生成内容的 prompt：

| 配置项 | 说明 |
|--------|------|
| xiaohongshu | 生成小红书文案的 prompt，{news_content} 会被替换为新闻内容 |
| search_plan | 生成搜索计划的 prompt，{news_content} 会被替换为新闻内容 |
| deep_article | 生成深度文章的 prompt，{original_news} 和 {search_results} 会被替换 |

```yaml
prompts:
  xiaohongshu: |
    请根据以下AI新闻生成一篇小红书文案：
    {news_content}

    要求：
    - 语言生动有趣
    - 使用小红书风格
    - 适当添加emoji
    - 包含话题标签

  search_plan: |
    你是一个新闻研究助手。请分析以下新闻，生成一个搜索计划。
    {news_content}

    请按以下JSON格式输出搜索计划：
    {{
      "summary": "一句话总结这条新闻",
      "websites": ["网站1", "网站2"],
      "search_queries": ["搜索词1", "搜索词2"]
    }}

  deep_article: |
    你是一个专业的科技记者。请根据以下素材，写一篇有深度的分析文章。
    原始新闻：{original_news}
    搜索到的同类新闻：{search_results}
```

## 扩展开发

### 新增新闻源

1. 创建 `src/fetchers/my_source.py`：

```python
from .base import BaseFetcher
from ..models import NewsItem

class MySourceFetcher(BaseFetcher):
    def get_name(self) -> str:
        return "my_source"

    def fetch(self, keywords, config) -> list[NewsItem]:
        # 实现获取逻辑
        pass
```

2. 在 `src/fetchers/registry.py` 注册：

```python
from .my_source import MySourceFetcher
self.register("my_source", MySourceFetcher())
```

3. 在 `config.yaml` 配置即可使用。

### 新增大模型

同上，在 `src/llm/` 目录下创建并注册。

### 新增发布平台

同上，在 `src/publishers/` 目录下创建并注册。

## 目录结构

```
generate-news/
├── config.yaml          # 配置文件
├── requirements.txt    # Python 依赖
├── main.py             # 入口文件
├── README.md           # 本文档
├── .env.example        # 环境变量模板
├── src/
│   ├── __init__.py
│   ├── config.py       # 配置加载
│   ├── engine.py       # 核心编排
│   ├── scheduler.py    # 定时调度
│   ├── models.py      # 数据模型
│   ├── fetchers/      # 新闻获取
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── registry.py
│   │   └── x_com.py
│   ├── llm/           # 大模型
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── registry.py
│   │   ├── openai_provider.py
│   │   └── deepseek_provider.py
│   ├── publishers/    # 内容发布
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── registry.py
│   │   └── xiaohongshu.py
│   ├── searchers/     # 深度搜索
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── registry.py
│   │   └── browser_searcher.py
│   └── accessors/     # 底层访问（内部使用）
│       ├── __init__.py
│       ├── base.py
│       ├── registry.py
│       ├── x_accessor.py
│       └── generic_accessor.py
├── data/               # 数据目录（cookies）
└── logs/               # 日志目录
```

## 常见问题

### Q: 运行报错 "No module named 'src'"

A: 确保在项目根目录运行，且 Python 能找到 src 模块。尝试：
```bash
python -c "import src; print(src.__file__)"
```

### Q: Playwright 浏览器无法启动

A: 确保已安装浏览器：
```bash
playwright install chromium
```

### Q: X.com 登录失效

A: Cookies 可能有有效期限制，需要定期重新导出。

### Q: 如何只运行一次（不用定时）

A: 修改 `config.yaml`：
```yaml
scheduler:
  enabled: false
```
然后运行 `python main.py`

### Q: 使用代理/镜像 API

A: 在配置中修改 api_url：
```yaml
llm:
  providers:
    deepseek:
      api_url: https://your-mirror.com/v1/chat/completions
```

## 日志说明

运行后会生成日志文件：

- `logs/app_YYYY-MM-DD.log` - 应用主日志
- `logs/scheduler_YYYY-MM-DD.log` - 调度器日志

## 注意事项

1. **API 费用** - 使用 OpenAI/DeepSeek API 会产生费用，注意监控使用量
2. **账号安全** - Cookies 包含登录信息，请妥善保管，不要提交到代码仓库
3. **反爬风险** - 频繁访问可能被封 IP，建议使用代理
4. **内容合规** - 发布的文案需符合平台规则

## 联系作者

扫码添加微信：

![微信二维码](docs/images/wechat-qr.jpg)

## License

MIT License
