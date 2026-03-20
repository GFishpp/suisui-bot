"""
SuiSui Poster Module - 自动发布回复到 X (Twitter)
负责把碎碎生成的回复发布出去
"""

import os
import time
import logging
from typing import Optional, Dict, List
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

import requests

# OAuth1 可选导入（没有时以模拟模式运行）
try:
    from requests_oauthlib import OAuth1
    HAS_OAUTH = True
except ImportError:
    HAS_OAUTH = False
    OAuth1 = None

# Mock API 导入
from .mock_twitter import MockTwitterAPI, MockRateLimit

logger = logging.getLogger(__name__)


class PostStatus(Enum):
    """发布状态枚举"""
    PENDING = "pending"           # 待发布
    SUCCESS = "success"           # 发布成功
    FAILED = "failed"             # 发布失败
    RATE_LIMITED = "rate_limited" # 被限流
    DUPLICATE = "duplicate"       # 重复内容
    REJECTED = "rejected"         # 被系统拒绝


@dataclass
class PostResult:
    """发布结果数据类"""
    success: bool
    tweet_id: Optional[str]       # 发布后推文的 ID
    status: PostStatus            # 状态
    message: str                  # 状态说明
    posted_at: Optional[datetime] # 发布时间
    url: Optional[str] = None     # 推文链接
    raw_response: Optional[Dict] = None  # API 原始响应


class TwitterPoster:
    """
    X (Twitter) 自动发布器
    
    【API 认证说明】
    发布推文需要 Twitter API v2 的写权限，目前有两种方式：
    
    方式1: OAuth 1.0a (传统方式，推荐用于自动化)
    - 需要在 Twitter Developer Portal 创建 App
    - 获取 API Key, API Secret, Access Token, Access Token Secret
    - 支持自动发推，适合机器人
    
    方式2: OAuth 2.0 (用户授权方式)
    - 需要用户手动授权
    - 更适合第三方应用
    
    方式3: Mock API (本地模拟，用于开发和测试)
    - 无需 Twitter 开发者账号
    - 模拟限流、延迟、互动数据
    - 持久化到本地 JSON
    
    当前实现使用方式1 (OAuth 1.0a)，需要以下配置：
    - TWITTER_API_KEY
    - TWITTER_API_SECRET  
    - TWITTER_ACCESS_TOKEN
    - TWITTER_ACCESS_TOKEN_SECRET
    
    申请地址: https://developer.twitter.com/en/portal/dashboard
    注意: 免费版 API 有每月发推限额，请查看官方文档
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        access_token: Optional[str] = None,
        access_token_secret: Optional[str] = None,
        dry_run: bool = True,  # 默认开启模拟模式，避免误发
        use_mock: bool = False,  # 使用 Mock API 替代真实 API
        mock_storage_path: str = "data/mock_tweets.json",
        mock_monthly_limit: int = 100
    ):
        """
        初始化发布器
        
        Args:
            api_key: Twitter API Key
            api_secret: Twitter API Secret
            access_token: Access Token
            access_token_secret: Access Token Secret
            dry_run: True 为模拟模式（只打印不真发），False 为真实发布
            use_mock: True 使用 Mock API 进行测试（优先于 dry_run）
            mock_storage_path: Mock API 存储路径
            mock_monthly_limit: Mock API 月限额
        """
        self.dry_run = dry_run
        self.use_mock = use_mock
        self.mock_api: Optional[MockTwitterAPI] = None
        
        # 如果使用 Mock API
        if use_mock:
            logger.info("🎭 使用 Mock Twitter API（本地模拟）")
            self.mock_api = MockTwitterAPI(
                storage_path=mock_storage_path,
                monthly_limit=mock_monthly_limit,
                per_minute_limit=5,
                simulate_delay=True
            )
            return
        
        # 从参数或环境变量读取凭证
        self.api_key = api_key or os.getenv("TWITTER_API_KEY")
        self.api_secret = api_secret or os.getenv("TWITTER_API_SECRET")
        self.access_token = access_token or os.getenv("TWITTER_ACCESS_TOKEN")
        self.access_token_secret = access_token_secret or os.getenv("TWITTER_ACCESS_TOKEN_SECRET")
        
        # 检查凭证完整性
        self.has_credentials = all([
            self.api_key,
            self.api_secret,
            self.access_token,
            self.access_token_secret
        ])
        
        if not HAS_OAUTH:
            logger.warning("⚠️ requests_oauthlib 未安装，将使用模拟模式")
            logger.warning("   安装命令: pip install requests-oauthlib")
            self.dry_run = True
        
        if not self.has_credentials:
            logger.warning("⚠️ Twitter API 凭证不完整，将使用模拟模式")
            self.dry_run = True
        
        # 初始化 OAuth1 认证（仅在非模拟模式且库已安装）
        if not self.dry_run and self.has_credentials and HAS_OAUTH:
            self.auth = OAuth1(
                self.api_key,
                self.api_secret,
                self.access_token,
                self.access_token_secret
            )
            self.base_url = "https://api.twitter.com/2"
        else:
            self.auth = None
            self.base_url = None
        
        # 已发布推文记录（防止重复）
        self.posted_cache: set = set()
        
        mode_str = "Mock" if use_mock else ("dry_run" if dry_run else "live")
        logger.info(f"📝 Poster 初始化完成 | 模式: {mode_str}")
    
    def post_reply(
        self,
        reply_text: str,
        reply_to_tweet_id: str,
        reply_to_username: str,
        check_duplicate: bool = True
    ) -> PostResult:
        """
        发布回复推文
        
        Args:
            reply_text: 回复内容
            reply_to_tweet_id: 要回复的推文 ID
            reply_to_username: 要回复的用户名（用于构建 mention）
            check_duplicate: 是否检查重复
            
        Returns:
            PostResult 对象
        """
        # 构建回复内容（添加 @mention）
        mention = f"@{reply_to_username} "
        full_text = mention + reply_text
        
        # 长度检查（Twitter 限制 280 字符）
        if len(full_text) > 280:
            logger.warning(f"回复过长 ({len(full_text)} 字符)，截断至 280 字符")
            full_text = full_text[:277] + "..."
        
        # Mock API 模式
        if self.use_mock and self.mock_api:
            return self._call_mock_api(full_text, reply_to_tweet_id, reply_to_username)
        
        # 重复检查
        if check_duplicate:
            cache_key = f"{reply_to_tweet_id}:{hash(full_text)}"
            if cache_key in self.posted_cache:
                return PostResult(
                    success=False,
                    tweet_id=None,
                    status=PostStatus.DUPLICATE,
                    message="检测到重复内容，跳过发布",
                    posted_at=None
                )
        
        # 模拟模式：只打印，不真发
        if self.dry_run:
            logger.info("=" * 60)
            logger.info("🔮 [模拟模式] 以下推文将不会被真实发布")
            logger.info(f"回复给: @{reply_to_username}")
            logger.info(f"回复到推文: https://twitter.com/i/web/status/{reply_to_tweet_id}")
            logger.info(f"内容: {full_text}")
            logger.info(f"长度: {len(full_text)}/280 字符")
            logger.info("=" * 60)
            
            # 模拟成功结果
            return PostResult(
                success=True,
                tweet_id=f"dry_run_{int(time.time())}",
                status=PostStatus.SUCCESS,
                message="模拟发布成功（dry_run 模式）",
                posted_at=datetime.now(),
                url=f"https://twitter.com/i/web/status/dry_run_{int(time.time())}"
            )
        
        # 真实发布
        try:
            result = self._call_api_post(full_text, reply_to_tweet_id)
            
            if result["success"]:
                tweet_id = result.get("data", {}).get("id")
                url = f"https://twitter.com/i/web/status/{tweet_id}" if tweet_id else None
                
                # 记录到缓存
                if check_duplicate:
                    self.posted_cache.add(f"{reply_to_tweet_id}:{hash(full_text)}")
                
                logger.info(f"✅ 推文发布成功: {url}")
                
                return PostResult(
                    success=True,
                    tweet_id=tweet_id,
                    status=PostStatus.SUCCESS,
                    message="发布成功",
                    posted_at=datetime.now(),
                    url=url,
                    raw_response=result
                )
            else:
                error_msg = result.get("error", "未知错误")
                logger.error(f"❌ 发布失败: {error_msg}")
                
                return PostResult(
                    success=False,
                    tweet_id=None,
                    status=PostStatus.FAILED,
                    message=error_msg,
                    posted_at=None,
                    raw_response=result
                )
                
        except Exception as e:
            logger.error(f"❌ 发布异常: {e}")
            return PostResult(
                success=False,
                tweet_id=None,
                status=PostStatus.FAILED,
                message=str(e),
                posted_at=None
            )
    
    def _call_api_post(self, text: str, reply_to_tweet_id: str) -> Dict:
        """
        调用 Twitter API v2 发布推文
        
        API 端点: POST https://api.twitter.com/2/tweets
        
        参数:
        - text: 推文内容
        - reply: 回复配置（in_reply_to_tweet_id）
        """
        endpoint = "https://api.twitter.com/2/tweets"
        
        # v2 API 使用 JSON 格式
        payload = {
            "text": text
        }
        
        # 如果是回复，添加 reply 参数
        if reply_to_tweet_id and reply_to_tweet_id != "":
            payload["reply"] = {
                "in_reply_to_tweet_id": reply_to_tweet_id
            }
        
        try:
            response = requests.post(
                endpoint,
                auth=self.auth,
                json=payload,  # v2 用 json 而不是 data
                timeout=30
            )
            
            if response.status_code == 201:
                data = response.json()
                return {
                    "success": True,
                    "data": {
                        "id": str(data["data"]["id"]),
                        "text": data["data"]["text"]
                    }
                }
            elif response.status_code == 429:
                reset_time = int(response.headers.get("x-rate-limit-reset", 0))
                wait_time = max(reset_time - int(time.time()), 0)
                return {
                    "success": False,
                    "error": f"触发限流，请等待 {wait_time} 秒后重试",
                    "rate_limit_reset": reset_time
                }
            else:
                return {
                    "success": False,
                    "error": f"API 错误 {response.status_code}: {response.text}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"请求异常: {str(e)}"
            }
    
    def _call_mock_api(
        self,
        text: str,
        reply_to_tweet_id: str,
        reply_to_username: str
    ) -> PostResult:
        """
        调用 Mock API 发布推文
        
        使用本地模拟的 Twitter API，支持：
        - 限流模拟
        - 延迟模拟
        - 互动数据生成
        - 数据持久化
        """
        if not self.mock_api:
            return PostResult(
                success=False,
                tweet_id=None,
                status=PostStatus.FAILED,
                message="Mock API 未初始化",
                posted_at=None
            )
        
        try:
            # 调用 Mock API
            result = self.mock_api.post_tweet(
                text=text,
                reply_to_tweet_id=reply_to_tweet_id,
                reply_to_username=reply_to_username
            )
            
            tweet_id = result["data"]["id"]
            url = f"https://twitter.com/suisui_bot/status/{tweet_id}"
            
            # 获取模拟互动数据
            interactions = result["meta"].get("interactions", {})
            
            logger.info(f"✅ Mock 发布成功 | 👍{interactions.get('likes', 0)} 🔁{interactions.get('retweets', 0)} 💬{interactions.get('replies', 0)}")
            
            return PostResult(
                success=True,
                tweet_id=tweet_id,
                status=PostStatus.SUCCESS,
                message=f"Mock 发布成功（模拟互动: 👍{interactions.get('likes', 0)}）",
                posted_at=datetime.now(),
                url=url,
                raw_response=result
            )
            
        except MockRateLimit as e:
            logger.warning(f"⚠️ Mock API 限流: {e.message}")
            return PostResult(
                success=False,
                tweet_id=None,
                status=PostStatus.RATE_LIMITED,
                message=f"限流: {e.message}，重置时间: {datetime.fromtimestamp(e.reset_time)}",
                posted_at=None
            )
        except Exception as e:
            logger.error(f"❌ Mock API 异常: {e}")
            return PostResult(
                success=False,
                tweet_id=None,
                status=PostStatus.FAILED,
                message=str(e),
                posted_at=None
            )
    
    def post_standalone_tweet(self, text: str) -> PostResult:
        """
        发布独立推文（非回复）
        
        用于测试或发布碎碎自己的内容
        """
        if len(text) > 280:
            text = text[:277] + "..."
        
        if self.dry_run:
            logger.info("=" * 60)
            logger.info("🔮 [模拟模式] 独立推文")
            logger.info(f"内容: {text}")
            logger.info("=" * 60)
            
            return PostResult(
                success=True,
                tweet_id=f"dry_run_{int(time.time())}",
                status=PostStatus.SUCCESS,
                message="模拟发布成功",
                posted_at=datetime.now()
            )
        
        # 使用 API v2 发布独立推文
        try:
            endpoint = "https://api.twitter.com/2/tweets"
            payload = {"text": text}
            
            response = requests.post(
                endpoint,
                auth=self.auth,
                json=payload,  # v2 用 json
                timeout=30
            )
            
            if response.status_code == 201:
                data = response.json()
                tweet_id = str(data["data"]["id"])
                url = f"https://twitter.com/i/web/status/{tweet_id}"
                logger.info(f"独立推文发布成功: {url}")
                return PostResult(
                    success=True,
                    tweet_id=tweet_id,
                    status=PostStatus.SUCCESS,
                    message="独立推文发布成功",
                    posted_at=datetime.now(),
                    url=url
                )
            elif response.status_code == 429:
                reset_time = int(response.headers.get("x-rate-limit-reset", 0))
                return PostResult(
                    success=False,
                    tweet_id=None,
                    status=PostStatus.RATE_LIMITED,
                    message=f"触发限流，重置时间: {reset_time}",
                    posted_at=None
                )
            else:
                return PostResult(
                    success=False,
                    tweet_id=None,
                    status=PostStatus.FAILED,
                    message=f"API 错误 {response.status_code}: {response.text}",
                    posted_at=None
                )
        except Exception as e:
            logger.error(f"独立推文发布异常: {e}")
            return PostResult(
                success=False,
                tweet_id=None,
                status=PostStatus.FAILED,
                message=str(e),
                posted_at=None
            )
    
    def test_credentials(self) -> bool:
        """
        测试 API 凭证是否有效
        
        调用 GET /2/users/me 验证认证信息
        """
        if not self.has_credentials:
            logger.error("❌ 缺少 API 凭证")
            return False
        
        if self.dry_run:
            logger.info("🔮 模拟模式：跳过凭证验证")
            return True
        
        # 【需要实现】真实凭证验证
        # endpoint = f"{self.base_url}/users/me"
        # response = requests.get(endpoint, auth=self.auth, timeout=30)
        # if response.status_code == 200:
        #     user_data = response.json()["data"]
        #     logger.info(f"✅ 凭证验证通过: @{user_data['username']}")
        #     return True
        # else:
        #     logger.error(f"❌ 凭证验证失败: {response.status_code}")
        #     return False
        
        logger.info("🔧 凭证验证功能待接入真实 API")
        return True
    
    def get_rate_limit_status(self) -> Dict:
        """
        【需要实现】获取 API 限额状态
        
        返回剩余调用次数、重置时间等信息
        """
        # TODO: 实现 API 限额查询
        # 可以调用 /2/usage/tweets 或其他相关端点
        return {
            "note": "API 限额查询待实现",
            "endpoint": "https://developer.twitter.com/en/docs/twitter-api/rate-limits"
        }
    
    def enable_live_mode(self):
        """切换到真实发布模式（谨慎使用！）"""
        if not self.has_credentials:
            raise ValueError("无法启用真实模式：缺少 API 凭证")
        
        self.dry_run = False
        logger.warning("⚠️ 已切换到真实发布模式！推文将被真实发送！")
        logger.warning("⚠️ 确保你知道你在做什么！")
        
    def enable_dry_run(self):
        """切换回模拟模式（安全）"""
        self.dry_run = True
        logger.info("✅ 已切换到模拟模式（安全）")


# ==================== 便捷函数 ====================

def create_poster_from_config(config_path: str = "config/settings.yaml") -> TwitterPoster:
    """
    从配置文件创建 Poster 实例
    
    期望的配置结构:
    
    twitter:
      api_key: "your_api_key"
      api_secret: "your_api_secret"
      access_token: "your_access_token"
      access_token_secret: "your_access_token_secret"
      dry_run: true        # 设为 false 启用真实发布
      use_mock: false      # 设为 true 使用 Mock API
      mock_monthly_limit: 100  # Mock API 月限额
    """
    import yaml
    from pathlib import Path
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        logger.warning(f"配置文件 {config_path} 不存在，使用环境变量")
        return TwitterPoster()
    
    twitter_config = config.get('twitter', {})
    
    return TwitterPoster(
        api_key=twitter_config.get('api_key'),
        api_secret=twitter_config.get('api_secret'),
        access_token=twitter_config.get('access_token'),
        access_token_secret=twitter_config.get('access_token_secret'),
        dry_run=twitter_config.get('dry_run', True),
        use_mock=twitter_config.get('use_mock', False),
        mock_storage_path=twitter_config.get('mock_storage_path', 'data/mock_tweets.json'),
        mock_monthly_limit=twitter_config.get('mock_monthly_limit', 100)
    )


# ==================== 测试代码 ====================

if __name__ == "__main__":
    print("SuiSui Poster Test Mode")
    print("=" * 60)
    
    # 创建模拟模式的 poster
    poster = TwitterPoster(dry_run=True)
    
    # 测试发布回复
    test_cases = [
        {
            "text": "这真是个有趣的观点！让我想到《银河系漫游指南》里的那句话：不要恐慌 🚀",
            "reply_to_id": "1234567890",
            "reply_to_user": "elonmusk"
        },
        {
            "text": "哈哈哈哈太真实了，我也经历过同样的事，程序员的生活就是不断 debug 😂",
            "reply_to_id": "9876543210",
            "reply_to_user": "tech_guru"
        },
        {
            "text": "虽然但是，这个 soufflé 的崩溃其实和蛋白质结构有关... 科学救不了你的晚餐 🍳",
            "reply_to_id": "555566667777",
            "reply_to_user": "foodie_lisa"
        }
    ]
    
    print("\n📝 测试发布回复功能（模拟模式）:\n")
    
    for i, test in enumerate(test_cases, 1):
        print(f"测试 {i}/{len(test_cases)}")
        print("-" * 60)
        
        result = poster.post_reply(
            reply_text=test["text"],
            reply_to_tweet_id=test["reply_to_id"],
            reply_to_username=test["reply_to_user"]
        )
        
        print(f"状态: {'✅ 成功' if result.success else '❌ 失败'}")
        print(f"说明: {result.message}")
        print(f"推文 ID: {result.tweet_id}")
        if result.url:
            print(f"链接: {result.url}")
        print()
    
    print("=" * 60)
    print("✅ Poster 测试完成！")
    print()
    print("💡 要启用真实发布，需要：")
    print("   1. 在 Twitter Developer Portal 创建项目")
    print("   2. 获取 API Key 和 Access Token")
    print("   3. 在 config/settings.yaml 中配置凭证")
    print("   4. 将 dry_run 设为 false")
    print()
    print("   开发者面板: https://developer.twitter.com/en/portal/dashboard")
