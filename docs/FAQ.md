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

（待补充）

---

## 运行问题

（待补充）

---

## 如何贡献

如果遇到新的问题并找到解决方案：

1. 请将问题现象、原因和解决方案添加到本文档对应章节
2. 包含相关文件路径和代码片段
3. 说明问题解决后的验证方法

---

*本文档由 AI 助手维护，定期更新。*
