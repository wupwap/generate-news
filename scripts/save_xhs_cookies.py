"""保存小红书 Cookies 的脚本"""
import json
import os
from playwright.sync_api import sync_playwright


def save_xhs_cookies():
    """保存小红书登录状态到 cookies 文件"""
    # 从 scripts 文件夹回退到项目根目录
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cookies_file = os.path.join(base_dir, "data", "xhs_cookies.json")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=['--disable-blink-features=AutomationControlled']
        )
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

        try:
            # 等待页面加载
            page.wait_for_load_state("networkidle", timeout=30000)
        except Exception:
            pass

        # 等待用户确认登录
        input("请确认已登录完成后，按回车继续...")

        page.wait_for_timeout(2000)

        cookies = context.cookies()

        # 修复 sameSite 字段兼容性
        for cookie in cookies:
            if "sameSite" in cookie and cookie["sameSite"]:
                if cookie["sameSite"] == "No Restriction":
                    cookie["sameSite"] = "None"

        os.makedirs("data", exist_ok=True)

        with open(cookies_file, "w", encoding="utf-8") as f:
            json.dump(cookies, f, indent=2)

        print(f"\n✓ Cookies 已保存到: {cookies_file}")
        print(f"  共 {len(cookies)} 个 Cookie")

        browser.close()


if __name__ == "__main__":
    save_xhs_cookies()
