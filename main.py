"""AI News Publisher - 定时从 X 平台获取 AI 新闻并发布到小红书"""
import sys
from pathlib import Path

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config
from src.scheduler import NewsScheduler
from loguru import logger


def main():
    """主入口"""
    # 配置日志
    logger.add(
        "logs/app_{time}.log",
        rotation="1 day",
        retention="7 days",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
    )

    logger.info("启动 AI News Publisher")

    try:
        # 加载配置
        config = Config("config.yaml")
        logger.info("配置加载成功")

        # 启动调度器
        scheduler = NewsScheduler(config)
        scheduler.start()

    except FileNotFoundError as e:
        logger.error(f"配置文件错误: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
