import uuid
from datetime import datetime
from typing import Any
from loguru import logger

from .base import BaseFetcher
from ..models import NewsItem


class UserShellInputFetcher(BaseFetcher):
    """Shell 交互式输入获取器：在命令行提示用户输入内容"""

    def get_name(self) -> str:
        return "user_shell_input"

    def fetch(self, keywords: list[str], config: dict[str, Any]) -> list[NewsItem]:
        """提示用户选择输入类型并输入内容

        注意：keywords 参数在此 Fetcher 中不使用，由用户交互式输入替代。
        """
        try:
            print("\n=== 手动输入模式 ===")
            print("请选择输入类型：")
            print("  1. 话题（系统自动搜索相关内容）")
            print("  2. URL 链接")
            print("  3. 文章内容")

            choice = input("\n请输入选项 (1/2/3): ").strip()

            if choice == "1":
                return self._input_topic()
            elif choice == "2":
                return self._input_url()
            elif choice == "3":
                return self._input_article()
            else:
                logger.warning(f"无效选项: {choice}，退出")
                return []
        except KeyboardInterrupt:
            logger.info("\n用户取消输入")
            return []
        except EOFError:
            logger.warning("\n输入流结束")
            return []

    def _input_topic(self) -> list[NewsItem]:
        """输入话题，构建一个待搜索的 NewsItem"""
        topic = input("请输入话题: ").strip()
        if not topic:
            logger.warning("话题为空，退出")
            return []

        news = NewsItem(
            id=str(uuid.uuid4()),
            title=topic,
            content=topic,
            url="",
            source="user_shell_input",
            published_at=datetime.now(),
            metadata={"input_type": "topic"}
        )
        logger.info(f"用户输入话题: {topic}")
        return [news]

    def _input_url(self) -> list[NewsItem]:
        """输入 URL 链接"""
        url = input("请输入 URL: ").strip()
        if not url:
            logger.warning("URL 为空，退出")
            return []

        if not url.startswith(("http://", "https://")):
            logger.warning(f"URL 格式无效: {url}")
            return []

        news = NewsItem(
            id=str(uuid.uuid4()),
            title=url,
            content="",
            url=url,
            source="user_shell_input",
            published_at=datetime.now(),
            metadata={"input_type": "url"}
        )
        logger.info(f"用户输入 URL: {url}")
        return [news]

    def _input_article(self) -> list[NewsItem]:
        """输入文章内容（多行，空行结束）"""
        title = input("请输入标题: ").strip()

        print("请输入文章内容（空行结束）:")
        lines = []
        while True:
            try:
                line = input()
            except EOFError:
                break
            if line == "":
                break
            lines.append(line)

        content = "\n".join(lines)
        source = input("请输入来源（可留空）: ").strip() or "user_shell_input"

        if not title and not content:
            logger.warning("标题和内容均为空，退出")
            return []

        # 标题为空时用 content 前 30 个字符作为 fallback
        if not title:
            title = content[:30]

        news = NewsItem(
            id=str(uuid.uuid4()),
            title=title,
            content=content,
            url="",
            source=source,
            published_at=datetime.now(),
            metadata={"input_type": "article"}
        )
        logger.info(f"用户输入文章: {title}")
        return [news]
