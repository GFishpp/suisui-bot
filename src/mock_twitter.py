"""
Mock Twitter API - 本地模拟 Twitter API 行为
用于开发和测试，无需真实 API 凭证
"""

import json
import time
import random
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, List
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)


class MockRateLimit(Exception):
    """模拟限流异常"""
    def __init__(self, reset_time: int, message: str = "Rate limit exceeded"):
        self.reset_time = reset_time
        self.message = message
        super().__init__(self.message)


@dataclass
class MockTweet:
    """模拟推文数据类"""
    id: str
    text: str
    author_id: str
    author_name: str
    created_at: str
    reply_to_tweet_id: Optional[str] = None
    reply_to_username: Optional[str] = None
    
    # 互动数据（模拟）
    like_count: int = 0
    retweet_count: int = 0
    reply_count: int = 0
    
    @property
    def url(self) -> str:
        return f"https://twitter.com/{self.author_name}/status/{self.id}"
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> "MockTweet":
        return cls(**data)


class MockTwitterAPI:
    """
    模拟 Twitter API v2 行为
    
    特性：
    - 模拟限流（每月限额、每分钟限额）
    - 模拟网络延迟
    - 持久化推文到本地 JSON
    - 生成模拟互动数据
    """
    
    def __init__(
        self,
        storage_path: str = "data/mock_tweets.json",
        monthly_limit: int = 100,  # 免费版限额
        per_minute_limit: int = 5,  # 每分钟限额
        simulate_delay: bool = True,
        delay_range: tuple = (0.5, 2.0)  # 延迟范围（秒）
    ):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.monthly_limit = monthly_limit
        self.per_minute_limit = per_minute_limit
        self.simulate_delay = simulate_delay
        self.delay_range = delay_range
        
        # 加载已存储的推文
        self.tweets: Dict[str, MockTweet] = {}
        self._load_storage()
        
        # 限流追踪
        self.minute_window: List[float] = []  # 最近一分钟的请求时间戳
        self.month_count: int = self._count_current_month()
        
        logger.info(f"🎭 Mock Twitter API 初始化")
        logger.info(f"   存储: {self.storage_path}")
        logger.info(f"   月限额: {monthly_limit}, 分钟限额: {per_minute_limit}")
    
    def _load_storage(self):
        """从文件加载已存储的推文"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for tweet_data in data.get('tweets', []):
                        tweet = MockTweet.from_dict(tweet_data)
                        self.tweets[tweet.id] = tweet
                logger.info(f"📂 已加载 {len(self.tweets)} 条模拟推文")
            except Exception as e:
                logger.warning(f"加载存储失败: {e}")
    
    def _save_storage(self):
        """保存推文到文件"""
        try:
            data = {
                'tweets': [t.to_dict() for t in self.tweets.values()],
                'last_updated': datetime.now().isoformat()
            }
            with open(self.storage_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"保存存储失败: {e}")
    
    def _count_current_month(self) -> int:
        """计算本月已发布的推文数"""
        now = datetime.now()
        count = 0
        for tweet in self.tweets.values():
            created = datetime.fromisoformat(tweet.created_at)
            if created.year == now.year and created.month == now.month:
                count += 1
        return count
    
    def _check_rate_limits(self):
        """检查限流状态"""
        now = time.time()
        
        # 清理过期的分钟窗口
        self.minute_window = [
            t for t in self.minute_window 
            if now - t < 60
        ]
        
        # 检查每分钟限额
        if len(self.minute_window) >= self.per_minute_limit:
            oldest = min(self.minute_window)
            reset_time = int(oldest + 60)
            raise MockRateLimit(reset_time, f"每分钟限额 {self.per_minute_limit} 已达")
        
        # 检查每月限额
        if self.month_count >= self.monthly_limit:
            # 计算到下月重置的时间
            now_dt = datetime.now()
            if now_dt.month == 12:
                next_month = now_dt.replace(year=now_dt.year + 1, month=1, day=1)
            else:
                next_month = now_dt.replace(month=now_dt.month + 1, day=1)
            reset_time = int(next_month.timestamp())
            raise MockRateLimit(reset_time, f"月限额 {self.monthly_limit} 已达")
    
    def _simulate_delay(self):
        """模拟网络延迟"""
        if self.simulate_delay:
            delay = random.uniform(*self.delay_range)
            time.sleep(delay)
    
    def _generate_interactions(self) -> tuple:
        """生成模拟互动数据"""
        # 基于正态分布生成合理的互动数
        likes = max(0, int(random.gauss(15, 10)))
        retweets = max(0, int(likes * random.uniform(0.1, 0.3)))
        replies = max(0, int(likes * random.uniform(0.05, 0.15)))
        return likes, retweets, replies
    
    def post_tweet(
        self,
        text: str,
        reply_to_tweet_id: Optional[str] = None,
        reply_to_username: Optional[str] = None
    ) -> Dict:
        """
        模拟发布推文
        
        Returns:
            {
                "data": {
                    "id": "...",
                    "text": "..."
                },
                "meta": {
                    "simulated": True,
                    "delay_ms": 1200
                }
            }
        
        Raises:
            MockRateLimit: 触发限流时
        """
        # 检查限流
        self._check_rate_limits()
        
        # 模拟延迟
        start_time = time.time()
        self._simulate_delay()
        delay_ms = int((time.time() - start_time) * 1000)
        
        # 生成推文 ID
        tweet_id = f"mock_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        
        # 生成互动数据
        likes, retweets, replies = self._generate_interactions()
        
        # 创建推文
        tweet = MockTweet(
            id=tweet_id,
            text=text,
            author_id="mock_user_001",
            author_name="suisui_bot",
            created_at=datetime.now().isoformat(),
            reply_to_tweet_id=reply_to_tweet_id,
            reply_to_username=reply_to_username,
            like_count=likes,
            retweet_count=retweets,
            reply_count=replies
        )
        
        # 存储
        self.tweets[tweet_id] = tweet
        self._save_storage()
        
        # 更新限流追踪
        self.minute_window.append(time.time())
        self.month_count += 1
        
        logger.info(f"📝 模拟发布推文: {tweet_id}")
        logger.info(f"   内容: {text[:50]}{'...' if len(text) > 50 else ''}")
        logger.info(f"   互动: 👍{likes} 🔁{retweets} 💬{replies}")
        
        return {
            "data": {
                "id": tweet_id,
                "text": text
            },
            "meta": {
                "simulated": True,
                "delay_ms": delay_ms,
                "interactions": {
                    "likes": likes,
                    "retweets": retweets,
                    "replies": replies
                }
            }
        }
    
    def get_rate_limit_status(self) -> Dict:
        """获取限流状态"""
        now = time.time()
        
        # 清理分钟窗口
        self.minute_window = [t for t in self.minute_window if now - t < 60]
        
        # 计算重置时间
        minute_reset = None
        if self.minute_window:
            minute_reset = int(max(self.minute_window) + 60)
        
        now_dt = datetime.now()
        if now_dt.month == 12:
            next_month = now_dt.replace(year=now_dt.year + 1, month=1, day=1)
        else:
            next_month = now_dt.replace(month=now_dt.month + 1, day=1)
        monthly_reset = int(next_month.timestamp())
        
        return {
            "per_minute": {
                "limit": self.per_minute_limit,
                "remaining": self.per_minute_limit - len(self.minute_window),
                "reset_time": minute_reset
            },
            "monthly": {
                "limit": self.monthly_limit,
                "remaining": self.monthly_limit - self.month_count,
                "reset_time": monthly_reset
            }
        }
    
    def get_timeline(self, count: int = 20) -> List[MockTweet]:
        """获取模拟时间线"""
        sorted_tweets = sorted(
            self.tweets.values(),
            key=lambda x: x.created_at,
            reverse=True
        )
        return sorted_tweets[:count]
    
    def get_tweet(self, tweet_id: str) -> Optional[MockTweet]:
        """获取单条推文"""
        return self.tweets.get(tweet_id)
    
    def delete_tweet(self, tweet_id: str) -> bool:
        """删除推文"""
        if tweet_id in self.tweets:
            del self.tweets[tweet_id]
            self._save_storage()
            self.month_count = max(0, self.month_count - 1)
            return True
        return False
    
    def reset_limits(self):
        """重置限流（用于测试）"""
        self.minute_window = []
        self.month_count = 0
        logger.info("🔄 限流已重置")


# ==================== 便捷函数 ====================

def create_mock_api(
    storage_path: str = "data/mock_tweets.json",
    monthly_limit: int = 100
) -> MockTwitterAPI:
    """创建 Mock API 实例"""
    return MockTwitterAPI(
        storage_path=storage_path,
        monthly_limit=monthly_limit,
        per_minute_limit=5,
        simulate_delay=True
    )


# ==================== 测试代码 ====================

if __name__ == "__main__":
    print("Mock Twitter API Test\n")
    print("=" * 60)
    
    # 创建实例
    api = MockTwitterAPI(
        storage_path="data/test_mock_tweets.json",
        monthly_limit=10,  # 低限额方便测试
        per_minute_limit=3,
        simulate_delay=True,
        delay_range=(0.1, 0.3)
    )
    
    # 测试发布
    print("\nTesting post tweet:\n")
    
    test_replies = [
        ("这真是个有趣的观点！🚀", "1234567890", "elonmusk"),
        ("哈哈哈哈太真实了 😂", "9876543210", "tech_guru"),
        ("虽然但是，科学救不了你的晚餐 🍳", "555566667777", "foodie_lisa"),
    ]
    
    for i, (text, reply_id, username) in enumerate(test_replies, 1):
        print(f"测试 {i}/{len(test_replies)}")
        print("-" * 60)
        
        try:
            result = api.post_tweet(
                text=text,
                reply_to_tweet_id=reply_id,
                reply_to_username=username
            )
            
            print(f"[OK] 发布成功")
            print(f"   ID: {result['data']['id']}")
            print(f"   延迟: {result['meta']['delay_ms']}ms")
            interactions = result['meta']['interactions']
            print(f"   模拟互动: [Likes]{interactions['likes']} [RT]{interactions['retweets']} [Reply]{interactions['replies']}")
            
        except MockRateLimit as e:
            print(f"[X] 触发限流: {e.message}")
            print(f"   重置时间: {datetime.fromtimestamp(e.reset_time)}")
        
        print()
    
    # 显示限流状态
    print("=" * 60)
    print("Rate Limit Status:\n")
    
    status = api.get_rate_limit_status()
    print(f"每分钟限额: {status['per_minute']['remaining']}/{status['per_minute']['limit']}")
    if status['per_minute']['reset_time']:
        print(f"   重置: {datetime.fromtimestamp(status['per_minute']['reset_time'])}")
    
    print(f"每月限额: {status['monthly']['remaining']}/{status['monthly']['limit']}")
    print(f"   重置: {datetime.fromtimestamp(status['monthly']['reset_time'])}")
    
    # 显示存储的推文
    print(f"\n[Storage] 已存储 {len(api.tweets)} 条推文")
    
    print("\n" + "=" * 60)
    print("[OK] Mock API 测试完成！")
    print(f"\n存储文件: {api.storage_path}")
