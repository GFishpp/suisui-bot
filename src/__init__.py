"""
SuiSui - X 自动热评机器人

模块说明:
- fetcher: 抓取热门帖子
- analyzer: 热度分析筛选
- generator: AI 生成回复
- poster: 自动发布
"""

__version__ = "0.1.0"
__author__ = "索尔 + 金币诈骗犯"

from .fetcher import TwitterFetcher, Tweet, create_fetcher_from_config
from .generator import ReplyGenerator, GeneratedReply, ReplyStyle, create_generator_from_config

__all__ = [
    'TwitterFetcher', 'Tweet', 'create_fetcher_from_config',
    'ReplyGenerator', 'GeneratedReply', 'ReplyStyle', 'create_generator_from_config'
]
