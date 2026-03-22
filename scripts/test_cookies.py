"""测试 Cookies 是否有效的脚本"""
import json
import os
from playwright.sync_api import sync_playwright


def get_data_path(filename):
    """获取 data 目录下文件的绝对路径"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, "data", filename)


def test_x_cookies():
    """测试 X.com Cookies"""
    print("测试 X.com Cookies...")

    try:
        with open(get_data_path("x_cookies.json"), "r") as f:
            cookies = json.load(f)

        # 修复 sameSite 字段兼容性
        for cookie in cookies:
            if "sameSite" in cookie:
                same_site = cookie["sameSite"]
                # 转换不兼容的 sameSite 值
                if same_site not in ("Strict", "Lax", "None", None):
                    if same_site == "No Restriction":
                        cookie["sameSite"] = "None"
                    else:
                        cookie["sameSite"] = "Lax"

        with sync_playwright() as p:
            # 使用 headless=False 以避免 X.com 的反爬虫检测
            # 并添加反检测参数
            browser = p.chromium.launch(
                headless=False,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                ]
            )
            context = browser.new_context()
            context.add_cookies(cookies)

            page = context.new_page()
            # 使用 wait_until="domcontentloaded" 加快加载
            page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(3000)

            # 检查是否需要登录（通过检测页面元素）
            # 如果能加载出内容，说明 Cookie 有效
            try:
                # 等待主要元素加载
                page.wait_for_selector('[data-testid="primaryColumn"]', timeout=5000)
                print("  ✓ X.com Cookies 有效")
                valid = True
            except Exception:
                # 检查是否有登录按钮
                login_btn = page.query_selector('a[href="/login"]')
                if login_btn:
                    print("  ✗ X.com Cookies 已失效，需要重新导出")
                    valid = False
                else:
                    print("  ? X.com Cookies 状态未知")
                    valid = False

            browser.close()
            return valid

    except FileNotFoundError:
        print("  ✗ X.com Cookies 文件不存在")
        return False
    except Exception as e:
        print(f"  ✗ X.com Cookies 测试失败: {e}")
        return False


def test_xhs_cookies():
    """测试小红书 Cookies"""
    print("测试小红书 Cookies...")

    try:
        with open(get_data_path("xhs_cookies.json"), "r") as f:
            cookies = json.load(f)

        # 修复 sameSite 字段兼容性
        for cookie in cookies:
            if "sameSite" in cookie:
                same_site = cookie["sameSite"]
                # 转换不兼容的 sameSite 值
                if same_site not in ("Strict", "Lax", "None", None):
                    if same_site == "No Restriction":
                        cookie["sameSite"] = "None"
                    else:
                        cookie["sameSite"] = "Lax"

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            context.add_cookies(cookies)

            page = context.new_page()
            page.goto("https://creator.xiaohongshu.com")
            page.wait_for_timeout(3000)

            # 检查 URL 是否包含 creator
            if "creator" in page.url:
                print("  ✓ 小红书 Cookies 有效")
                valid = True
            else:
                print("  ✗ 小红书 Cookies 可能已失效")
                valid = False

            browser.close()
            return valid

    except FileNotFoundError:
        print("  ✗ 小红书 Cookies 文件不存在")
        return False
    except Exception as e:
        print(f"  ✗ 小红书 Cookies 测试失败: {e}")
        return False


def main():
    print("=" * 50)
    print("Cookies 有效性测试")
    print("=" * 50)
    print()

    x_valid = test_x_cookies()
    print()
    xhs_valid = test_xhs_cookies()

    print()
    print("=" * 50)
    if x_valid and xhs_valid:
        print("✓ 所有 Cookies 均有效，可以开始运行程序！")
    else:
        print("✗ 部分 Cookies 无效，请重新导出")
        print()
        print("导出步骤：")
        print("  1. python scripts/save_x_cookies.py    # 导出 X.com")
        print("  2. python scripts/save_xhs_cookies.py  # 导出小红书")
    print("=" * 50)


if __name__ == "__main__":
    main()
