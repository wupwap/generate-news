"""保存 X.com Cookies 的脚本"""
import json
import os
from playwright.sync_api import sync_playwright


def save_x_cookies():
    """保存 X.com 登录状态到 cookies 文件"""
    # 从 scripts 文件夹回退到项目根目录
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cookies_file = os.path.join(base_dir, "data", "x_cookies.json")

    with sync_playwright() as p:
        # 启动浏览器
        browser = p.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 720}
        )
        page = context.new_page()

        print("=" * 50)
        print("请在打开的浏览器中手动登录 X.com")
        print("登录完成后，浏览器会自动关闭并保存 Cookie")
        print("=" * 50)

        # 访问 X.com
        page.goto("https://x.com")

        # 等待用户登录完成
        # 方法：等待 URL 变化（登录后跳转到首页）或者检测登录后的元素
        try:
            page.wait_for_url("https://x.com/home", timeout=120000)
            print("检测到已跳转到首页，登录成功！")
        except Exception:
            # 如果超时，可能需要手动确认
            input("请确认已登录完成后，按回车继续...")

        # 额外等待确保 Cookie 加载完成
        page.wait_for_timeout(2000)

        # 获取 Cookies
        cookies = context.cookies()

        # 修复 sameSite 字段兼容性
        for cookie in cookies:
            if "sameSite" in cookie and cookie["sameSite"]:
                if cookie["sameSite"] == "No Restriction":
                    cookie["sameSite"] = "None"

        # 确保目录存在
        os.makedirs("data", exist_ok=True)

        # 保存到文件
        with open(cookies_file, "w", encoding="utf-8") as f:
            json.dump(cookies, f, indent=2)

        print(f"\n✓ Cookies 已保存到: {cookies_file}")
        print(f"  共 {len(cookies)} 个 Cookie")

        browser.close()


if __name__ == "__main__":
    save_x_cookies()
