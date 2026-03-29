"""AI News Publisher - 定时从 X 平台获取 AI 新闻并发布到小红书"""
import sys
import argparse
from pathlib import Path

# 添加 src 目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from src.config import Config
from src.scheduler import NewsScheduler
from src.models import TaskInput
from loguru import logger


def parse_args():
    parser = argparse.ArgumentParser(description="AI News Publisher")
    parser.add_argument(
        "--fetcher",
        type=str,
        choices=["x_com", "user_shell_input"],
        help="指定 Fetcher 类型"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="配置文件路径"
    )
    return parser.parse_args()


def main():
    """主入口"""
    args = parse_args()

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
        config = Config(args.config)
        logger.info("配置加载成功")

        # 启动调度器
        scheduler = NewsScheduler(config)

        if args.fetcher:
            task_input = TaskInput(fetcher_name=args.fetcher)
            scheduler.run_once(task_input=task_input)
        else:
            scheduler.start()

    except FileNotFoundError as e:
        logger.error(f"配置文件错误: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"启动失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
