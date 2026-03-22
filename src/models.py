from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class NewsItem:
    """新闻条目"""
    id: str
    title: str
    content: str
    url: str
    source: str
    published_at: datetime
    metadata: dict = field(default_factory=dict)


@dataclass
class GeneratedContent:
    """生成的内容"""
    original_news: NewsItem
    title: str
    body: str
    hashtags: list[str] = field(default_factory=list)
    images: list[str] = field(default_factory=list)


@dataclass
class TaskResult:
    """任务执行结果"""
    success: bool
    news_count: int = 0
    published_count: int = 0
    errors: list[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)


@dataclass
class SearchPlan:
    """搜索计划"""
    websites: list[str] = field(default_factory=list)  # ["HackerNews", "Reddit", ...]
    search_queries: list[str] = field(default_factory=list)  # ["AI news today", ...]
    summary: str = ""  # 新闻摘要


@dataclass
class SearchResult:
    """搜索结果"""
    source: str  # 来源网站
    items: list["NewsItem"] = field(default_factory=list)  # 获取到的新闻列表


@dataclass
class DeepContent:
    """深度内容"""
    original_news: "NewsItem"
    search_results: list[SearchResult] = field(default_factory=list)
    title: str = ""
    body: str = ""  # 深度文章正文
    key_points: list[str] = field(default_factory=list)  # 要点列表
    hashtags: list[str] = field(default_factory=list)
