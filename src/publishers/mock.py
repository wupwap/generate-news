import logging
from typing import Any

from .base import BasePublisher

logger = logging.getLogger(__name__)


class MockPublisher(BasePublisher):
    """Mock 发布器：将内容输出到日志，用于测试/调试"""

    def get_name(self) -> str:
        return "mock"

    def publish(self, content, images: list[str] = None, config: dict[str, Any] = None) -> bool:
        logger.info("=== MockPublisher: 开始发布 ===")
        logger.info(f"标题: {getattr(content, 'title', '(无)')}")
        logger.info(f"正文:\n{getattr(content, 'body', content)}")
        if images:
            logger.info(f"图片: {images}")
        logger.info("=== MockPublisher: 发布完成（模拟成功）===")
        return True
