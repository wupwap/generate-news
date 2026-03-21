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
