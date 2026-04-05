import json
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright, Browser, Page

from .base import BasePublisher
from ..models import GeneratedContent


class XiaoHongShuPublisher(BasePublisher):
    """小红书发布器（Playwright）"""

    def get_name(self) -> str:
        return "xiaohongshu"

    def publish(self, content: GeneratedContent, images: list[str] = None, config: dict[str, Any] = None) -> bool:
        """
        发布到小红书

        Args:
            content: GeneratedContent 对象，包含 title, body, hashtags
            images: 图片路径列表
            config: 配置
                - cookies_path: cookies 文件路径
                - headless: 是否无头模式

        Returns:
            是否发布成功
        """
        # 从 GeneratedContent 中提取标题和正文
        title = content.title
        body = content.body
        hashtags = " ".join(content.hashtags) if content.hashtags else ""
        # 组合完整内容
        full_content = f"{title}\n\n{body}\n\n{hashtags}"
        from loguru import logger

        config = config or {}
        cookies_path = config.get("cookies_path", "./data/xhs_cookies.json")
        headless = config.get("headless", False)

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=headless,
                    args=['--disable-blink-features=AutomationControlled']
                )
                context = browser.new_context(
                    viewport={"width": 1280, "height": 720},
                    # 阻止设备权限弹框
                    permissions=['clipboard-read'],
                    ignore_https_errors=True
                )
                page = context.new_page()

                # 加载 cookies
                cookies_file = Path(cookies_path)
                if cookies_file.exists():
                    with open(cookies_file, "r") as f:
                        cookies = json.load(f)
                        # 修复 sameSite 字段兼容性
                        for cookie in cookies:
                            if "sameSite" in cookie:
                                same_site = cookie["sameSite"]
                                # 转换不兼容的 sameSite 值
                                if same_site not in ("Strict", "Lax", "None", None):
                                    if same_site in ("no_restriction", "No Restriction"):
                                        cookie["sameSite"] = "None"
                                    elif same_site == "unspecified":
                                        cookie["sameSite"] = "Lax"
                                    else:
                                        cookie["sameSite"] = "Lax"
                        context.add_cookies(cookies)
                    logger.info("已加载小红书 cookies")
                else:
                    logger.warning(f"Cookies 文件不存在: {cookies_path}")
                    logger.info("请先手动登录小红书并导出 cookies")

                # 访问小红书发布页面，增加超时时间
                page.goto("https://creator.xiaohongshu.com/publish/publish", wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(10000)

                # 处理权限弹框 - 按 Escape 关闭可能弹出的对话框
                try:
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(500)
                except:
                    pass

                # 检查是否需要登录
                if page.query_selector('.login-btn, [class*="login"]'):
                    logger.error("未登录小红书，请先手动登录")
                    browser.close()
                    return False

                # 等待页面加载完成
                page.wait_for_timeout(10000)

                # 点击"写长文"按钮进入发布页面
                try:
                    # 等待"写长文"按钮出现，最长30秒
                    long_post_btn = page.wait_for_selector('text=写长文', timeout=30000)
                    if long_post_btn:
                        long_post_btn.click()
                        logger.info("已点击写长文按钮")
                        page.wait_for_timeout(5000)
                    else:
                        logger.warning("未找到写长文按钮，可能已在发布页面")
                except Exception as e:
                    logger.warning(f"等待写长文按钮失败: {e}")
                    # 继续尝试执行，可能是已经在这个页面了

                # 点击"新的创作"按钮
                try:
                    # 等待"新的创作"按钮出现，最长30秒
                    new_creation_btn = page.wait_for_selector('text=新的创作', timeout=30000)
                    if new_creation_btn:
                        new_creation_btn.click()
                        logger.info("已点击新的创作按钮")
                        page.wait_for_timeout(5000)
                    else:
                        logger.warning("未找到新的创作按钮，可能已在编辑页面")
                except Exception as e:
                    logger.warning(f"等待新的创作按钮失败: {e}")

                # 尝试多种选择器来填写正文（先填写内容，再生成标题）
                content_filled = False
                try:
                    # 方法1: 查找正文编辑框 (TipTap/ProseMirror)
                    content_editor = page.query_selector('div.tiptap.ProseMirror, div.ProseMirror[contenteditable="true"], div.ql-editor')
                    if content_editor:
                        content_editor.click()
                        page.wait_for_timeout(1000)
                        content_editor.fill(body)
                        content_filled = True
                        logger.info(f"已填写正文，长度: {len(body)} 字符")
                except Exception as e:
                    logger.warning(f"填写正文失败: {e}")

                # 如果正文填写失败，尝试使用其他方法
                if not content_filled:
                    try:
                        # 方法2: 使用 keyboard 输入
                        page.keyboard.type(body, delay=50)
                        content_filled = True
                        logger.info("已通过键盘输入填写正文")
                    except Exception as e:
                        logger.warning(f"键盘输入失败: {e}")

                # 等待内容输入
                page.wait_for_timeout(5000)

                # 使用已生成的标题（来自 engine.py 中的大模型处理）
                # 填写标题
                title_filled = False
                try:
                    # 查找标题输入框
                    title_input = page.query_selector('textarea.d-text, textarea[placeholder*="标题"], input[placeholder*="标题"], input[placeholder*="填写标题"], div.d-input input')
                    if title_input:
                        title_input.click()
                        page.wait_for_timeout(1000)
                        title_input.fill(title)
                        title_filled = True
                        logger.info(f"已填写标题: {title}")
                except Exception as e:
                    logger.warning(f"填写标题失败: {e}")

                # 等待标题输入
                page.wait_for_timeout(3000)

                # 点击"一键排版"按钮
                try:
                    layout_btn = None
                    layout_btn = page.query_selector('text=一键排版')
                    if not layout_btn:
                        layout_btn = page.query_selector('[class*="format"], .auto-format-btn')

                    if layout_btn:
                        layout_btn.click()
                        logger.info("已点击一键排版按钮")
                        page.wait_for_timeout(5000)
                    else:
                        logger.warning("未找到一键排版按钮")
                except Exception as e:
                    logger.warning(f"点击一键排版按钮失败: {e}")

                # 点击下一步按钮
                try:
                    # 等待下一步按钮出现，逐个选择器尝试，最多30秒
                    try:
                        logger.info("等待下一步按钮出现...")
                        page.wait_for_selector('button.custom-button.submit', timeout=30000)
                        next_appeared = True
                        logger.info("下一步按钮已出现")
                    except Exception as e:
                        logger.warning(f"等待下一步按钮异常: {e}")

                    url_before_next = page.url
                    logger.info(f"点击下一步按钮前的URL: {url_before_next}")

                    # 循环点击下一步按钮，每隔1秒一次，直到页面跳转，最多100次
                    next_clicked = False
                    for next_attempt in range(100):
                        page.wait_for_timeout(1000)
                        # 检查发布按钮是否已出现
                        publish_btn_check = page.query_selector(
                            'div.publish-page-publish-btn button.bg-red, '
                            'button:has(span.d-text:has-text("发布")), '
                            'button:has-text("发布")'
                        )
                        if publish_btn_check:
                            logger.info("检测到发布按钮已出现")
                            next_clicked = True
                            break

                        # 逐个选择器查找下一步按钮并点击
                        retry_next_btn = page.query_selector('button.custom-button.submit')
                        if retry_next_btn:
                            try:
                                retry_next_btn.click()
                                logger.info(f"第 {next_attempt + 1} 次点击下一步按钮")
                            except Exception as e:
                                logger.warning(f"点击下一步失败: {e}")

                    if not next_clicked:
                        logger.warning("循环点击下一步100次后仍未跳转")
                except Exception as e:
                    logger.warning(f"点击下一步按钮失败: {e}")

                # 点击发布按钮
                publish_success = False
                try:
                    # 尝试多种选择器来查找发布按钮
                    publish_btn = None
                    # 方法1: 使用精确的发布按钮选择器
                    publish_btn = page.query_selector('div.publish-page-publish-btn button.bg-red')
                    # 方法2: 查找 span.d-text 且文本为"发布" 的父级 button
                    if not publish_btn:
                        publish_btn = page.query_selector('button:has(span.d-text:has-text("发布"))')
                    # 方法3: 查找包含"发布"文本的 button
                    if not publish_btn:
                        publish_btn = page.query_selector('button:has-text("发布")')
                    # 方法4: 查找最后一个包含发布相关类的按钮
                    if not publish_btn:
                        publish_btn = page.query_selector('[class*="publish"]:has-text("发布")')

                    if publish_btn:
                        # 记录点击前的URL
                        url_before = page.url
                        logger.info(f"点击发布按钮前的URL: {url_before}")

                        # 循环点击发布按钮，每隔1秒一次，直到页面跳转，最多100次
                        for click_attempt in range(100):
                            page.wait_for_timeout(1000)

                            # 检查是否已跳转
                            if page.url != url_before:
                                logger.info(f"检测到页面跳转: {page.url}")
                                publish_success = True
                                break

                            # 重新查找并点击发布按钮
                            retry_publish_btn = page.query_selector(
                                'div.publish-page-publish-btn button.bg-red, '
                                'button:has(span.d-text:has-text("发布")), '
                                'button:has-text("发布")'
                            )
                            if retry_publish_btn:
                                try:
                                    retry_publish_btn.click()
                                    logger.info(f"第 {click_attempt + 1} 次点击发布按钮")
                                except Exception as e:
                                    logger.warning(f"点击失败: {e}")

                        if not publish_success:
                            logger.warning("循环点击100次后仍未跳转")
                except Exception as e:
                    logger.warning(f"点击发布按钮失败: {e}")

                if publish_success:
                    logger.info("小红书发布成功！")
                else:
                    logger.warning("发布流程未完成，请手动检查")

                browser.close()
                return publish_success

        except Exception as e:
            logger.exception(f"小红书发布失败: {e}")
            return False
