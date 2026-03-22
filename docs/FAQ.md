# 常见问题解答 (FAQ)

本文档记录项目开发和运行过程中遇到的常见问题及其解决方案。

---

## 目录

- [X.com 相关问题](#xcom-相关问题)
- [小红书相关问题](#小红书相关问题)
- [运行问题](#运行问题)

---

## X.com 相关问题

### 问题 1: X.com Cookies 测试超时

**错误信息**

```
✗ X.com Cookies 测试失败: Page.goto: Timeout 30000ms exceeded.
Call log:
- navigating to "https://x.com/home", waiting until "load"
```

**原因**

X.com 有严格的反爬虫检测机制。在 `headless=True` 模式下，浏览器会被检测为自动化工具并阻止访问，导致页面加载超时。

**解决方案**

1. 修改 `scripts/test_cookies.py`，将 headless 模式改为非 headless 模式：

```python
browser = p.chromium.launch(
    headless=False,  # 改为 False
    args=[
        '--disable-blink-features=AutomationControlled',
        '--disable-dev-shm-usage',
    ]
)
```

2. 同步修改 `src/fetchers/x_com.py` 中的浏览器启动配置

3. 使用 `wait_until="domcontentloaded"` 替代默认的 `load` 事件，加快页面加载

**相关文件**

- `scripts/test_cookies.py`
- `src/fetchers/x_com.py`

---

## 小红书相关问题

### 问题 1: 小红书 Cookies sameSite 错误

**错误信息**

```
BrowserContext.add_cookies: cookies[0].sameSite: expected one of (Strict|Lax|None)
```

**原因**

Cookies 文件中的 `sameSite` 字段包含 Playwright 不支持的值，如 `unspecified`、`no_restriction` 等。

**解决方案**

在加载 cookies 前修复 sameSite 字段：

```python
for cookie in cookies:
    if "sameSite" in cookie:
        same_site = cookie["sameSite"]
        if same_site not in ("Strict", "Lax", "None", None):
            if same_site in ("no_restriction", "No Restriction"):
                cookie["sameSite"] = "None"
            elif same_site == "unspecified":
                cookie["sameSite"] = "Lax"
            else:
                cookie["sameSite"] = "Lax"
```

**相关文件**

- `src/publishers/xiaohongshu.py`
- `src/fetchers/x_com.py`

---

### 问题 2: 小红书页面加载超时

**错误信息**

```
Page.goto: Timeout 30000ms exceeded.
```

**原因**

小红书创作者中心页面加载较慢，默认 30 秒超时不够。

**解决方案**

1. 增加超时时间到 60 秒
2. 使用 `wait_until="domcontentloaded"` 替代 `networkidle`

```python
page.goto("https://creator.xiaohongshu.com/publish/publish",
           wait_until="domcontentloaded", timeout=60000)
```

**相关文件**

- `src/publishers/xiaohongshu.py`

---

### 问题 3: 小红书发布流程选择器问题

**现象**

发布器无法找到标题输入框、写长文按钮等元素。

**解决方案**

1. 标题输入框选择器（2026年3月小红书创作者中心）：

```python
title_input = page.query_selector('textarea.d-text, textarea[placeholder*="标题"]')
```

2. 写长文按钮：

```python
long_post_btn = page.query_selector('text=写长文')
```

3. 新的创作按钮：

```python
new_creation_btn = page.query_selector('text=新的创作')
```

4. 一键排版按钮：

```python
layout_btn = page.query_selector('text=一键排版')
```

5. 下一步按钮：

```python
next_btn = page.query_selector('text=下一步')
```

6. 发布按钮：

```python
publish_btn = page.query_selector('button:has-text("发布")')
```

**相关文件**

- `src/publishers/xiaohongshu.py`

---

### 问题 4: 小红书发布流程等待问题

**现象**

点击"下一步"后出现"笔记图片生成中"弹框，需要等待更长时间才能出现发布按钮。

**解决方案**

使用 `wait_for_selector` 等待发布按钮出现：

```python
# 点击下一步后
next_btn.click()
logger.info("已点击下一步按钮")

# 等待发布按钮出现，最多30秒
try:
    publish_btn = page.wait_for_selector(
        'button:has-text("发布")',
        timeout=30000
    )
    logger.info("发布按钮已出现")
except Exception:
    # 如果等待失败，使用固定等待
    page.wait_for_timeout(30000)
```

**相关文件**

- `src/publishers/xiaohongshu.py`

---

## 运行问题

### 问题 1: Playwright 事件循环关闭错误

**错误信息**

```
Event loop is closed! Is Playwright already stopped?
```

**原因**

在 `_init_browser` 方法中使用 `with sync_playwright() as p:` 上下文管理器，方法返回后 Playwright 事件循环就关闭了，但浏览器和页面还在被使用。

**解决方案**

将 Playwright 的生命周期延长到整个 `fetch` 方法：

```python
def __init__(self):
    self._playwright_cm = None
    self.playwright = None

def _init_browser(self, cookies_path: str):
    self._playwright_cm = sync_playwright()
    self.playwright = self._playwright_cm.__enter__()
    self.browser = self.playwright.chromium.launch(...)

def _close(self):
    if self.browser:
        self.browser.close()
    if self._playwright_cm:
        self._playwright_cm.__exit__(None, None, None)
```

**相关文件**

- `src/fetchers/x_com.py`

---

---

## 如何贡献

如果遇到新的问题并找到解决方案：

1. 请将问题现象、原因和解决方案添加到本文档对应章节
2. 包含相关文件路径和代码片段
3. 说明问题解决后的验证方法

---

*本文档由 AI 助手维护，定期更新。*
