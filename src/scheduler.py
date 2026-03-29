"""任务调度模块"""
import signal
import sys
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from .config import Config
from .engine import Engine
from .models import TaskInput


class NewsScheduler:
    """新闻调度器，控制任务的定时执行"""

    def __init__(self, config: Config):
        self.config = config
        self.scheduler = BlockingScheduler()
        self.engine = Engine(config)
        self._setup_logging()

    def _setup_logging(self):
        """配置日志"""
        logger.add(
            "logs/scheduler_{time}.log",
            rotation="1 day",
            retention="7 days",
            level="INFO"
        )

    def start(self):
        """启动调度器"""
        scheduler_config = self.config.scheduler

        if not scheduler_config.get("enabled", False):
            logger.info("调度器未启用，直接运行一次任务")
            self.run_once()
            return

        interval_hours = scheduler_config.get("interval_hours", 6)

        self.scheduler.add_job(
            self.run_once,
            trigger=IntervalTrigger(hours=interval_hours),
            id="news_task",
            name="AI News Publisher",
            replace_existing=True
            # 注意：定时调度模式下 task_input=None，使用 config.yaml 中的默认 fetcher
        )

        logger.info(f"调度器已启动，每 {interval_hours} 小时执行一次")

        # 设置优雅退出
        signal.signal(signal.SIGINT, self._shutdown)
        signal.signal(signal.SIGTERM, self._shutdown)

        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            self._shutdown()

    def run_once(self, task_input: TaskInput = None):
        """执行一次任务"""
        logger.info("=" * 50)
        logger.info("开始执行任务")
        try:
            result = self.engine.run_task(task_input)
            if result.success:
                logger.info(f"任务成功完成: 获取{result.news_count}条，发布{result.published_count}条")
            else:
                logger.error(f"任务执行失败: {result.errors}")
        except Exception as e:
            logger.exception(f"任务执行异常: {e}")
        logger.info("=" * 50)

    def _shutdown(self, signum=None, frame=None):
        """优雅关闭"""
        logger.info("正在关闭调度器...")
        self.scheduler.shutdown(wait=True)
        logger.info("调度器已关闭")
        sys.exit(0)
