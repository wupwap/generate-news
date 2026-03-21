from loguru import logger

from .config import Config
from .models import NewsItem, GeneratedContent, TaskResult
from .fetchers.registry import FetcherRegistry
from .llm.registry import LLMRegistry
from .publishers.registry import PublisherRegistry


class Engine:
    """核心编排引擎"""

    def __init__(self, config: Config):
        self.config = config
        self.fetcher_registry = FetcherRegistry()
        self.llm_registry = LLMRegistry()
        self.publisher_registry = PublisherRegistry()

    def run_task(self) -> TaskResult:
        """执行一个完整的任务"""
        logger.info("开始执行任务")

        result = TaskResult(success=True)

        try:
            # 1. 获取新闻
            news_list = self._fetch_news()
            result.news_count = len(news_list)
            logger.info(f"获取到 {len(news_list)} 条新闻")

            if not news_list:
                logger.warning("没有获取到新闻，任务结束")
                return result

            # 2. 获取发布配置并应用限制
            publisher_config = self.config.publisher
            default_publisher = publisher_config.get("default", "xiaohongshu")
            publisher_cfg = publisher_config.get(default_publisher, {})

            max_per_run = publisher_cfg.get("max_per_run", 3)
            deduplicate = publisher_cfg.get("deduplicate", True)

            # 去重（可选）
            if deduplicate:
                seen = set()
                unique_news = []
                for news in news_list:
                    key = news.url or news.title
                    if key not in seen:
                        seen.add(key)
                        unique_news.append(news)
                news_list = unique_news
                logger.info(f"去重后剩余 {len(news_list)} 条新闻")

            # 限制数量
            if len(news_list) > max_per_run:
                news_list = news_list[:max_per_run]
                logger.info(f"限制发布数量: {max_per_run} 条")

            # 3. 对每条新闻生成文案并发布
            for news in news_list:
                try:
                    content = self._generate_content(news)
                    published = self._publish(content)
                    if published:
                        result.published_count += 1
                    logger.info(f"新闻处理完成: {news.title}")
                except Exception as e:
                    error_msg = f"处理新闻失败: {news.title}, 错误: {str(e)}"
                    logger.error(error_msg)
                    result.errors.append(error_msg)

        except Exception as e:
            result.success = False
            result.errors.append(f"任务执行失败: {str(e)}")
            logger.exception("任务执行失败")

        logger.info(f"任务完成: 成功={result.success}, 新闻数={result.news_count}, 发布数={result.published_count}")
        return result

    def _fetch_news(self) -> list[NewsItem]:
        """获取新闻"""
        fetcher_config = self.config.fetcher
        default_fetcher = fetcher_config.get("default", "x_com")
        sources = fetcher_config.get("sources", {})

        fetcher_cfg = sources.get(default_fetcher, {})
        if not fetcher_cfg.get("enabled", False):
            logger.warning(f"Fetcher {default_fetcher} 未启用")
            return []

        fetcher = self.fetcher_registry.get(default_fetcher)
        keywords = self.config.scheduler.get("keywords", [])

        return fetcher.fetch(keywords, fetcher_cfg)

    def _generate_content(self, news: NewsItem) -> GeneratedContent:
        """生成内容"""
        llm_config = self.config.llm
        default_llm = llm_config.get("default", "deepseek")
        providers = llm_config.get("providers", {})

        llm_cfg = providers.get(default_llm, {})
        if not llm_cfg.get("enabled", False):
            raise ValueError(f"LLM {default_llm} 未启用")

        llm = self.llm_registry.get(default_llm)

        # 构建 prompt
        prompt_template = self.config.prompts.get("xiaohongshu", "")
        prompt = prompt_template.format(news_content=f"标题: {news.title}\n内容: {news.content}")

        # 生成内容
        generated = llm.generate(prompt, llm_cfg)

        # 简单解析生成结果（实际应该更智能地解析）
        lines = generated.strip().split("\n")
        title = lines[0] if lines else news.title[:50]
        body = "\n".join(lines[1:]) if len(lines) > 1 else generated

        # 提取话题标签
        hashtags = []
        for line in lines:
            if line.startswith("#"):
                hashtags.append(line.strip())

        return GeneratedContent(
            original_news=news,
            title=title,
            body=body,
            hashtags=hashtags
        )

    def _publish(self, content: GeneratedContent) -> bool:
        """发布内容"""
        publisher_config = self.config.publisher
        default_publisher = publisher_config.get("default", "xiaohongshu")

        publisher_cfg = publisher_config.get(default_publisher, {})
        if not publisher_cfg.get("enabled", False):
            logger.warning(f"Publisher {default_publisher} 未启用")
            return False

        publisher = self.publisher_registry.get(default_publisher)

        full_content = f"{content.title}\n\n{content.body}\n\n" + " ".join(content.hashtags)

        return publisher.publish(full_content, content.images, publisher_cfg)
