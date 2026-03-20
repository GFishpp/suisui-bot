"""
SuiSui Fetcher Module - 抓取 X (Twitter) 热门帖子
"""

import requests
import time
import json
from typing import List, Dict, Optional, Union
from dataclasses import dataclass
from datetime import datetime
import logging

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class Tweet:
    """推文数据类"""
    id: str
    text: str
    author: str
    author_id: str
    created_at: datetime
    retweet_count: int
    like_count: int
    reply_count: int
    quote_count: int
    url: str
    
    @property
    def engagement_score(self) -> int:
        """计算互动分数"""
        return self.retweet_count + self.like_count + self.reply_count + self.quote_count
    
    def __repr__(self):
        return f"Tweet(id={self.id[:10]}..., author=@{self.author}, engagement={self.engagement_score})"


class TwitterFetcher:
    """
    X (Twitter) 数据抓取器
    使用 RapidAPI 作为数据源
    """
    
    def __init__(self, rapidapi_key: str, rapidapi_host: str):
        self.api_key = rapidapi_key
        self.api_host = rapidapi_host
        self.base_url = f"https://{rapidapi_host}"
        self.headers = {
            "X-RapidAPI-Key": rapidapi_key,
            "X-RapidAPI-Host": rapidapi_host
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        发送 API 请求，带错误处理和重试
        """
        url = f"{self.base_url}/{endpoint}"
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                logger.info(f"请求 API: {endpoint}, 参数: {params}")
                response = self.session.get(url, params=params, timeout=30)
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 429:
                    # 限流，等待后重试
                    wait_time = 60 * (attempt + 1)
                    logger.warning(f"API 限流，等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"API 错误: {response.status_code} - {response.text}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)  # 指数退避
                        
            except requests.exceptions.RequestException as e:
                logger.error(f"请求异常: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    
        logger.error(f"请求失败，已重试 {max_retries} 次")
        return None
    
    def get_trending_tweets(
        self, 
        query: Optional[str] = None,
        count: int = 20,
        min_engagement: int = 100
    ) -> List[Tweet]:
        """
        获取热门推文
        
        Args:
            query: 搜索关键词（可选）
            count: 获取数量
            min_engagement: 最小互动数过滤
            
        Returns:
            Tweet 对象列表
        """
        tweets = []
        
        # 根据是否有 query 选择不同的 API 端点
        if query:
            # 搜索特定话题
            endpoint = "search.php"
            params = {
                "query": query,
                "count": min(count * 2, 100)  # 多抓一点用于过滤
            }
        else:
            # 获取趋势/时间线
            endpoint = "timeline.php"
            params = {"count": min(count * 2, 100)}
        
        data = self._make_request(endpoint, params)
        
        if not data or "timeline" not in data:
            logger.error("API 返回数据格式异常")
            return tweets
        
        # 解析推文数据
        for item in data.get("timeline", []):
            try:
                tweet = self._parse_tweet(item)
                if tweet and tweet.engagement_score >= min_engagement:
                    tweets.append(tweet)
            except Exception as e:
                logger.warning(f"解析推文失败: {e}")
                continue
        
        # 按互动分数排序，取前 count 个
        tweets.sort(key=lambda x: x.engagement_score, reverse=True)
        return tweets[:count]
    
    def get_user_tweets(
        self, 
        username: str, 
        count: int = 20
    ) -> List[Tweet]:
        """
        获取特定用户的推文
        
        Args:
            username: 用户名（不带 @）
            count: 获取数量
            
        Returns:
            Tweet 对象列表
        """
        endpoint = "screenname.php"
        params = {
            "screenname": username,
            "count": count
        }
        
        data = self._make_request(endpoint, params)
        tweets = []
        
        if data and "timeline" in data:
            for item in data["timeline"]:
                try:
                    tweet = self._parse_tweet(item)
                    if tweet:
                        tweets.append(tweet)
                except Exception as e:
                    logger.warning(f"解析推文失败: {e}")
                    continue
        
        return tweets
    
    def _parse_tweet(self, data: Dict) -> Optional[Tweet]:
        """
        解析 API 返回的原始数据为 Tweet 对象
        
        RapidAPI 返回格式示例:
        {
            "tweet_id": "1234567890",
            "text": "推文内容",
            "author": {
                "screen_name": "username",
                "id": "12345"
            },
            "created_at": "Mon Oct 10 10:10:10 +0000 2023",
            "retweets": 100,
            "likes": 500,
            "replies": 50,
            "quotes": 10
        }
        """
        try:
            # 处理不同的 API 返回格式
            tweet_id = data.get("tweet_id") or data.get("id")
            text = data.get("text") or data.get("content", "")
            
            # 作者信息
            author_data = data.get("author", {})
            if isinstance(author_data, str):
                author = author_data
                author_id = ""
            else:
                author = author_data.get("screen_name", "")
                author_id = author_data.get("id", "")
            
            # 时间解析
            created_at_str = data.get("created_at", "")
            try:
                created_at = datetime.strptime(
                    created_at_str, 
                    "%a %b %d %H:%M:%S +0000 %Y"
                )
            except:
                created_at = datetime.now()
            
            # 互动数
            retweets = int(data.get("retweets", 0) or data.get("retweet_count", 0))
            likes = int(data.get("likes", 0) or data.get("favorite_count", 0))
            replies = int(data.get("replies", 0) or data.get("reply_count", 0))
            quotes = int(data.get("quotes", 0) or data.get("quote_count", 0))
            
            # 构建 URL
            url = f"https://twitter.com/{author}/status/{tweet_id}" if author and tweet_id else ""
            
            return Tweet(
                id=str(tweet_id),
                text=text,
                author=author,
                author_id=str(author_id),
                created_at=created_at,
                retweet_count=retweets,
                like_count=likes,
                reply_count=replies,
                quote_count=quotes,
                url=url
            )
            
        except Exception as e:
            logger.error(f"解析推文数据失败: {e}, 数据: {data}")
            return None
    
    def test_connection(self) -> bool:
        """
        测试 API 连接是否正常
        """
        try:
            # 尝试获取一条推文测试
            data = self._make_request("timeline.php", {"count": 1})
            if data:
                logger.info("✅ API 连接测试通过！")
                return True
        except Exception as e:
            logger.error(f"❌ API 连接测试失败: {e}")
        return False


class TwitterAPIFetcher:
    """
    使用 Twitter API v2 直接读取推文
    支持 Bearer Token 认证（Free API 适用）
    """
    
    def __init__(
        self,
        bearer_token: str = None,
        api_key: str = None,
        api_secret: str = None,
        access_token: str = None,
        access_token_secret: str = None
    ):
        """
        初始化 Twitter API Fetcher
        
        支持两种方式:
        1. Bearer Token (推荐 for Free API)
        2. OAuth 1.0a (Consumer Key + Access Token)
        """
        self.base_url = "https://api.twitter.com/2"
        self.session = requests.Session()
        
        # 优先使用 Bearer Token
        if bearer_token:
            self.session.headers.update({
                "Authorization": f"Bearer {bearer_token}"
            })
            self.has_auth = True
            logger.info("使用 Bearer Token 认证")
        # 其次使用 OAuth 1.0a
        elif all([api_key, api_secret, access_token, access_token_secret]):
            try:
                from requests_oauthlib import OAuth1
                self.session.auth = OAuth1(
                    api_key, api_secret, access_token, access_token_secret
                )
                self.has_auth = True
                logger.info("使用 OAuth 1.0a 认证")
            except ImportError:
                logger.warning("requests_oauthlib 未安装")
                self.has_auth = False
        else:
            logger.error("未提供认证信息")
            self.has_auth = False
    
    def get_tweet_by_id(self, tweet_id: str) -> Optional[Tweet]:
        """
        通过推文 ID 获取推文内容
        
        Args:
            tweet_id: 推文 ID
            
        Returns:
            Tweet 对象，如果失败返回 None
        """
        if not self.has_auth:
            logger.error("未配置认证，无法调用 Twitter API")
            return None
        
        endpoint = f"{self.base_url}/tweets/{tweet_id}"
        params = {
            "tweet.fields": "created_at,public_metrics,author_id",
            "expansions": "author_id",
            "user.fields": "username"
        }
        
        try:
            logger.info(f"获取推文: {tweet_id}")
            response = self.session.get(endpoint, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                return self._parse_api_v2_tweet(data)
            elif response.status_code == 403:
                logger.error("API 权限不足，可能需要升级订阅")
                return None
            elif response.status_code == 404:
                logger.error(f"推文不存在: {tweet_id}")
                return None
            else:
                logger.error(f"API 错误: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"获取推文失败: {e}")
            return None
    
    def _parse_api_v2_tweet(self, data: Dict) -> Optional[Tweet]:
        """
        解析 Twitter API v2 返回的数据
        """
        try:
            tweet_data = data.get("data", {})
            includes = data.get("includes", {})
            users = includes.get("users", [])
            
            tweet_id = tweet_data.get("id")
            text = tweet_data.get("text", "")
            author_id = tweet_data.get("author_id", "")
            created_at_str = tweet_data.get("created_at", "")
            
            # 获取作者用户名
            author_name = "unknown"
            for user in users:
                if user.get("id") == author_id:
                    author_name = user.get("username", "unknown")
                    break
            
            # 解析时间
            try:
                created_at = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
            except:
                created_at = datetime.now()
            
            # 获取互动数据
            metrics = tweet_data.get("public_metrics", {})
            retweets = metrics.get("retweet_count", 0)
            likes = metrics.get("like_count", 0)
            replies = metrics.get("reply_count", 0)
            quotes = metrics.get("quote_count", 0)
            
            # 构建 URL
            url = f"https://twitter.com/{author_name}/status/{tweet_id}"
            
            return Tweet(
                id=str(tweet_id),
                text=text,
                author=author_name,
                author_id=str(author_id),
                created_at=created_at,
                retweet_count=retweets,
                like_count=likes,
                reply_count=replies,
                quote_count=quotes,
                url=url
            )
            
        except Exception as e:
            logger.error(f"解析推文数据失败: {e}")
            return None
    
    def get_user_tweets(
        self,
        username: str,
        count: int = 10
    ) -> List[Tweet]:
        """
        获取指定用户的最近推文
        （Free API 只能获取自己的）
        """
        if not self.has_auth:
            logger.error("未配置认证")
            return []
        
        # 先获取用户 ID
        user_endpoint = f"{self.base_url}/users/by/username/{username}"
        
        try:
            user_response = self.session.get(user_endpoint, timeout=30)
            if user_response.status_code != 200:
                logger.error(f"获取用户信息失败: {user_response.status_code}")
                return []
            
            user_data = user_response.json()
            user_id = user_data.get("data", {}).get("id")
            
            if not user_id:
                return []
            
            # 获取用户的推文
            tweets_endpoint = f"{self.base_url}/users/{user_id}/tweets"
            params = {
                "max_results": min(count, 100),
                "tweet.fields": "created_at,public_metrics"
            }
            
            tweets_response = self.session.get(tweets_endpoint, params=params, timeout=30)
            
            if tweets_response.status_code != 200:
                logger.error(f"获取推文失败: {tweets_response.status_code}")
                return []
            
            tweets_data = tweets_response.json()
            tweets = []
            
            for tweet_data in tweets_data.get("data", []):
                try:
                    tweet = Tweet(
                        id=tweet_data.get("id"),
                        text=tweet_data.get("text", ""),
                        author=username,
                        author_id=user_id,
                        created_at=datetime.fromisoformat(
                            tweet_data.get("created_at", "").replace('Z', '+00:00')
                        ),
                        retweet_count=tweet_data.get("public_metrics", {}).get("retweet_count", 0),
                        like_count=tweet_data.get("public_metrics", {}).get("like_count", 0),
                        reply_count=tweet_data.get("public_metrics", {}).get("reply_count", 0),
                        quote_count=tweet_data.get("public_metrics", {}).get("quote_count", 0),
                        url=f"https://twitter.com/{username}/status/{tweet_data.get('id')}"
                    )
                    tweets.append(tweet)
                except Exception as e:
                    logger.warning(f"解析单条推文失败: {e}")
                    continue
            
            return tweets
            
        except Exception as e:
            logger.error(f"获取用户推文失败: {e}")
            return []


# 便捷函数
def create_fetcher_from_config(config_path: str = "config/settings.yaml") -> TwitterFetcher:
    """
    从配置文件创建 Fetcher 实例（RapidAPI 版本）
    """
    import yaml
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    rapidapi_config = config.get('rapidapi', {})
    return TwitterFetcher(
        rapidapi_key=rapidapi_config['key'],
        rapidapi_host=rapidapi_config['host']
    )


def create_api_fetcher_from_config(config_path: str = "config/settings.yaml") -> TwitterAPIFetcher:
    """
    从配置文件创建 TwitterAPIFetcher 实例（使用 Twitter API v2）
    """
    import yaml
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    twitter_config = config.get('twitter', {})
    
    # 优先使用 Bearer Token
    bearer_token = twitter_config.get('bearer_token')
    if bearer_token:
        return TwitterAPIFetcher(bearer_token=bearer_token)
    
    # 其次使用 OAuth 1.0a
    return TwitterAPIFetcher(
        api_key=twitter_config.get('api_key', ''),
        api_secret=twitter_config.get('api_secret', ''),
        access_token=twitter_config.get('access_token', ''),
        access_token_secret=twitter_config.get('access_token_secret', '')
    )


if __name__ == "__main__":
    # 测试代码
    print("🪙 碎碎 Fetcher 测试模式")
    print("请先在 config/settings.yaml 中配置 RapidAPI Key\n")
    
    try:
        fetcher = create_fetcher_from_config()
        
        # 测试连接
        if fetcher.test_connection():
            print("\n📊 抓取热门推文测试中...")
            tweets = fetcher.get_trending_tweets(count=5, min_engagement=50)
            
            print(f"\n✅ 成功抓取 {len(tweets)} 条推文：\n")
            for i, tweet in enumerate(tweets, 1):
                print(f"{i}. @{tweet.author}")
                print(f"   内容: {tweet.text[:80]}...")
                print(f"   互动: 👍{tweet.like_count} 🔁{tweet.retweet_count} 💬{tweet.reply_count}")
                print()
        else:
            print("❌ API 连接失败，请检查配置")
            
    except FileNotFoundError:
        print("❌ 找不到配置文件，请复制 config/settings.example.yaml 为 config/settings.yaml")
    except Exception as e:
        print(f"❌ 错误: {e}")
