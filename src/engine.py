from loguru import logger

from .config import Config
from .models import NewsItem, GeneratedContent, TaskResult, SearchPlan, DeepContent, TaskInput
from .fetchers.registry import FetcherRegistry
from .llm.registry import LLMRegistry
from .publishers.registry import PublisherRegistry
from .searchers.registry import SearcherRegistry
from .accessors import AccessorRegistry, XAccessor, GenericAccessor


class Engine:
    """核心编排引擎"""

    def __init__(self, config: Config):
        self.config = config
        self.fetcher_registry = FetcherRegistry()
        self.llm_registry = LLMRegistry()
        self.publisher_registry = PublisherRegistry()
        self.searcher_registry = SearcherRegistry()

        # 初始化访问器注册表
        self.accessor_registry = AccessorRegistry()
        self._init_accessors()

    def _init_accessors(self):
        """初始化访问器注册表"""
        browser_config = self.config.get("browser", {})

        # 注册 X 访问器
        x_config = browser_config.get("x_com", {})
        if x_config.get("enabled", True):
            self.accessor_registry.register("X", XAccessor, {
                "driver": x_config.get("driver", "playwright"),
                "cookies_path": x_config.get("cookies_path", "./data/x_cookies.json"),
                "headless": x_config.get("headless", False),
                "scroll_times": x_config.get("scroll_times", 20),
                "wait_after_load": x_config.get("wait_after_load", 8000),
            })

        # 注册兜底访问器
        self.accessor_registry.register("*", GenericAccessor, {})

    def run_task(self, task_input: TaskInput = None) -> TaskResult:
        """执行一个完整的任务"""
        logger.info("开始执行任务")

        result = TaskResult(success=True)

        try:
            # 1. 获取新闻（直接传入 NewsItem 时跳过 Fetcher）
            if task_input and task_input.news_item:
                news_list = [task_input.news_item]
            else:
                news_list = self._fetch_news(task_input)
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

            # 3. 检查是否启用深度文章功能
            search_enabled = self.config.search.get("enabled", False)

            # 4. 对每条新闻生成文案并发布
            for news in news_list:
                try:
                    if search_enabled:
                        # 深度文章流程
                        deep_content = self.run_deep_task(news)
                        if deep_content:
                            # 将深度文章内容转换为 GeneratedContent 发布
                            content = GeneratedContent(
                                original_news=deep_content.original_news,
                                title=deep_content.title,
                                body=deep_content.body,
                                hashtags=deep_content.hashtags
                            )
                            logger.info(f"生成深度文章: {deep_content.title}")
                        else:
                            # 深度文章生成失败，回退到普通流程
                            logger.warning("深度文章生成失败，使用普通流程")
                            content = self._generate_content(news)
                    else:
                        # 普通流程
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

    def _fetch_news(self, task_input: TaskInput = None) -> list[NewsItem]:
        """获取新闻"""
        fetcher_config = self.config.fetcher

        # TaskInput 中的 fetcher_name 优先于 config.yaml
        default_fetcher = (
            task_input.fetcher_name
            if task_input and task_input.fetcher_name
            else fetcher_config.get("default", "x_com")
        )
        sources = fetcher_config.get("sources", {})

        # TaskInput 中的 fetcher_config 优先于 config.yaml
        # 注意：自定义 fetcher_config 必须包含 enabled: true，否则会静默返回空列表
        fetcher_cfg = (
            task_input.fetcher_config
            if task_input and task_input.fetcher_config
            else sources.get(default_fetcher, {})
        )

        if not fetcher_cfg.get("enabled", False):
            logger.warning(f"Fetcher {default_fetcher} 未启用")
            return []

        fetcher = self.fetcher_registry.get(default_fetcher)

        # 如果 fetcher 支持 accessor_registry，传入
        if hasattr(fetcher, 'set_accessor_registry'):
            fetcher.set_accessor_registry(self.accessor_registry)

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

        logger.info(f"========== LLM 请求 (小红书文案) ==========")
        logger.info(f"Prompt:\n{prompt}")
        logger.info("=" * 45)

        # 生成内容
        generated = llm.generate(prompt, llm_cfg)

        logger.info(f"========== LLM 响应 (小红书文案) ==========")
        logger.info(f"Response:\n{generated}")
        logger.info("=" * 45)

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

        # 发布前输出日志
        logger.info("========== 发布内容 ==========")
        logger.info(f"平台: {default_publisher}")
        logger.info(f"标题: {content.title}")
        logger.info(f"正文: {content.body}")
        logger.info(f"标签: {content.hashtags}")
        logger.info("=" * 35)

        publisher_cfg = publisher_config.get(default_publisher, {})
        if not publisher_cfg.get("enabled", False):
            logger.warning(f"Publisher {default_publisher} 未启用")
            return False

        publisher = self.publisher_registry.get(default_publisher)

        # 传递 GeneratedContent 对象而不是字符串
        return publisher.publish(content, content.images, publisher_cfg)

    # ============ 深度文章生成相关方法 ============

    def run_deep_task(self, news: NewsItem) -> DeepContent | None:
        """执行深度文章生成流程

        Args:
            news: 原始新闻

        Returns:
            DeepContent 对象，包含深度文章内容
        """
        logger.info(f"开始生成深度文章: {news.title}")

        try:
            # 1. 调用 LLM 生成搜索计划
            search_plan = self._generate_search_plan(news)
            logger.info(f"生成了搜索计划: {search_plan.websites}, {search_plan.search_queries}")

            # 2. 执行搜索
            search_results = self._execute_search(search_plan)
            logger.info(f"搜索完成，获取到 {sum(len(r.items) for r in search_results)} 条结果")

            # 3. 生成深度文章
            deep_content = self._generate_deep_article(news, search_results)
            logger.info(f"深度文章生成完成: {deep_content.title}")

            return deep_content

        except Exception as e:
            logger.exception(f"生成深度文章失败: {e}")
            return None

    def _generate_search_plan(self, news: NewsItem) -> SearchPlan:
        """调用 LLM 生成搜索计划"""
        llm_config = self.config.llm
        default_llm = llm_config.get("default", "deepseek")
        providers = llm_config.get("providers", {})

        llm_cfg = providers.get(default_llm, {})
        if not llm_cfg.get("enabled", False):
            raise ValueError(f"LLM {default_llm} 未启用")

        llm = self.llm_registry.get(default_llm)

        # 构建 prompt
        prompt_template = self.config.prompts.get("search_plan", "")
        news_content = f"标题: {news.title}\n内容: {news.content}\n来源: {news.source}"
        prompt = prompt_template.format(news_content=news_content)

        logger.info(f"========== LLM 请求 (搜索计划) ==========")
        logger.info(f"Prompt:\n{prompt}")
        logger.info("=" * 45)

        # 生成搜索计划
        generated = llm.generate(prompt, llm_cfg)

        logger.info(f"========== LLM 响应 (搜索计划) ==========")
        logger.info(f"Response:\n{generated}")
        logger.info("=" * 45)

        # 解析 JSON
        import json
        import re

        # 尝试提取 JSON
        json_match = re.search(r'\{[^{}]*\}', generated, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return SearchPlan(
                    websites=data.get("websites", []),
                    search_queries=data.get("search_queries", []),
                    summary=data.get("summary", "")
                )
            except json.JSONDecodeError:
                pass

        # 降级：使用默认搜索
        return SearchPlan(
            websites=["HackerNews", "Reddit"],
            search_queries=[news.title[:30]],
            summary=news.title[:50]
        )

    def _execute_search(self, plan: SearchPlan) -> list:
        """执行搜索"""
        search_config = self.config.search

        if not search_config.get("enabled", False):
            logger.warning("搜索功能未启用")
            return []

        # 获取配置的搜索来源
        configured_sources = search_config.get("default_sources", [])

        # 根据计划中的网站过滤/调整来源
        source_names = [w.lower() for w in plan.websites]
        sources = []
        for src in configured_sources:
            src_name = src.get("name", "").lower()
            if any(name in src_name or src_name in name for name in source_names):
                sources.append(src)

        # 如果没有匹配的，使用全部配置
        if not sources:
            sources = configured_sources[:3]

        searcher = self.searcher_registry.get("browser")

        # 传递 accessor_registry 给 searcher
        searcher.set_accessor_registry(self.accessor_registry)

        # 执行搜索
        config = {
            "sources": sources,
            "max_results_per_source": search_config.get("max_results_per_source", 5),
            "timeout_per_source": search_config.get("timeout_per_source", 30),
            "accessor_registry": self.accessor_registry,
        }

        result = searcher.search(plan, config)

        return [result]

    def _generate_deep_article(self, news: NewsItem, search_results: list) -> DeepContent:
        """生成深度文章"""
        llm_config = self.config.llm
        default_llm = llm_config.get("default", "deepseek")
        providers = llm_config.get("providers", {})

        llm_cfg = providers.get(default_llm, {})
        if not llm_cfg.get("enabled", False):
            raise ValueError(f"LLM {default_llm} 未启用")

        llm = self.llm_registry.get(default_llm)

        # 构建搜索结果摘要
        results_text = ""
        for result in search_results:
            for item in result.items:
                results_text += f"- [{item.source}] {item.title}: {item.content[:100]}...\n"

        # 构建 prompt
        prompt_template = self.config.prompts.get("deep_article", "")
        prompt = prompt_template.format(
            original_news=f"标题: {news.title}\n内容: {news.content}\n来源: {news.source}",
            search_results=results_text or "无相关搜索结果"
        )

        logger.info(f"========== LLM 请求 (深度文章) ==========")
        logger.info(f"Prompt:\n{prompt}")
        logger.info("=" * 45)

        # 生成深度文章
        generated = llm.generate(prompt, llm_cfg)

        logger.info(f"========== LLM 响应 (深度文章) ==========")
        logger.info(f"Response:\n{generated}")
        logger.info("=" * 45)

        # 简单解析
        lines = generated.strip().split("\n")
        title = lines[0] if lines else news.title[:50]
        body = "\n".join(lines[1:]) if len(lines) > 1 else generated

        # 提取话题标签和要点
        hashtags = []
        key_points = []
        current_section = None

        for line in lines:
            if line.startswith("#"):
                hashtags.append(line.strip())
            elif line.startswith("•") or line.startswith("- "):
                point = line.lstrip("•- ").strip()
                if point:
                    key_points.append(point)

        return DeepContent(
            original_news=news,
            search_results=search_results,
            title=title,
            body=body,
            key_points=key_points[:5],
            hashtags=hashtags
        )
