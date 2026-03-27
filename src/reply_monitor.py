"""
SuiSui Reply Monitor - 自动监听并回复推文评论
监听自己推文下的评论，用 AI 智能生成回复并自动发送
"""

import json
import time
import logging
from pathlib import Path
from typing import List, Dict, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime, timezone

import requests

try:
    from requests_oauthlib import OAuth1
    HAS_OAUTH = True
except ImportError:
    HAS_OAUTH = False
    OAuth1 = None

logger = logging.getLogger(__name__)


# ==================== 数据类 ====================

@dataclass
class Reply:
    """评论数据"""
    id: str
    text: str
    author_id: str
    author_username: str
    in_reply_to_tweet_id: str
    created_at: str
    
    def __repr__(self):
        return f"Reply(@{self.author_username}: {self.text[:50]}...)"


@dataclass 
class MonitorState:
    """监听状态持久化"""
    processed_reply_ids: List[str]
    last_check_time: str
    my_user_id: str = ""
    my_username: str = ""
    
    def save(self, path: str):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(asdict(self), f, ensure_ascii=False, indent=2)
    
    @classmethod
    def load(cls, path: str) -> 'MonitorState':
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return cls(**data)
        except (FileNotFoundError, json.JSONDecodeError):
            return cls(
                processed_reply_ids=[],
                last_check_time=datetime.now(timezone.utc).isoformat()
            )


# ==================== 核心模块 ====================

class ReplyMonitor:
    """
    推文评论监听器
    
    功能：
    1. 获取自己最近的推文
    2. 检查每条推文下的新评论
    3. 用 AI 生成回复
    4. 自动发送回复
    
    支持两种获取回复的方式：
    - Twitter API v2（需要 Basic tier）
    - RapidAPI（备用方案）
    """
    
    def __init__(
        self,
        bearer_token: str = "",
        api_key: str = "",
        api_secret: str = "",
        access_token: str = "",
        access_token_secret: str = "",
        rapidapi_key: str = "",
        rapidapi_host: str = "twitter-api45.p.rapidapi.com",
        state_path: str = "data/monitor_state.json",
        max_replies_per_run: int = 10,
        reply_delay_seconds: int = 5,
        dry_run: bool = True
    ):
        self.bearer_token = bearer_token
        self.rapidapi_key = rapidapi_key
        self.rapidapi_host = rapidapi_host
        self.state_path = state_path
        self.max_replies_per_run = max_replies_per_run
        self.reply_delay_seconds = reply_delay_seconds
        self.dry_run = dry_run
        
        # OAuth1 for both reading and posting (Free tier requires OAuth1 for most endpoints)
        self.auth = None
        if all([api_key, api_secret, access_token, access_token_secret]) and HAS_OAUTH:
            self.auth = OAuth1(api_key, api_secret, access_token, access_token_secret)
        
        # Read session: prefer OAuth1 (more permissions on Free tier), fallback to Bearer
        self.read_session = requests.Session()
        if self.auth:
            self.read_session.auth = self.auth
        elif bearer_token:
            self.read_session.headers.update({
                "Authorization": f"Bearer {bearer_token}"
            })
        
        # RapidAPI session (backup)
        self.rapid_session = requests.Session()
        if rapidapi_key:
            self.rapid_session.headers.update({
                "X-RapidAPI-Key": rapidapi_key,
                "X-RapidAPI-Host": rapidapi_host
            })
        
        # Load state
        self.state = MonitorState.load(state_path)
        self._processed_ids: Set[str] = set(self.state.processed_reply_ids)
        
        mode = "dry_run" if dry_run else "live"
        logger.info(f"🔍 ReplyMonitor 初始化 | 模式: {mode} | 已处理: {len(self._processed_ids)} 条")
    
    # ==================== 获取自己的信息 ====================
    
    def get_my_info(self) -> Dict:
        """获取自己的用户ID和用户名"""
        # 如果已经缓存了
        if self.state.my_user_id and self.state.my_username:
            return {"id": self.state.my_user_id, "username": self.state.my_username}
        
        # 通过 Twitter API v2
        if self.bearer_token:
            try:
                resp = self.read_session.get(
                    "https://api.twitter.com/2/users/me",
                    timeout=15
                )
                if resp.status_code == 200:
                    data = resp.json().get("data", {})
                    self.state.my_user_id = data.get("id", "")
                    self.state.my_username = data.get("username", "")
                    self._save_state()
                    logger.info(f"✅ 获取到用户信息: @{self.state.my_username} (ID: {self.state.my_user_id})")
                    return {"id": self.state.my_user_id, "username": self.state.my_username}
                else:
                    logger.warning(f"获取用户信息失败: {resp.status_code} - {resp.text[:200]}")
            except Exception as e:
                logger.error(f"获取用户信息异常: {e}")
        
        # 通过 OAuth1
        if self.auth:
            try:
                resp = requests.get(
                    "https://api.twitter.com/2/users/me",
                    auth=self.auth,
                    timeout=15
                )
                if resp.status_code == 200:
                    data = resp.json().get("data", {})
                    self.state.my_user_id = data.get("id", "")
                    self.state.my_username = data.get("username", "")
                    self._save_state()
                    logger.info(f"✅ 获取到用户信息 (OAuth): @{self.state.my_username}")
                    return {"id": self.state.my_user_id, "username": self.state.my_username}
            except Exception as e:
                logger.error(f"OAuth 获取用户信息失败: {e}")
        
        return {"id": "", "username": ""}
    
    # ==================== 获取自己的推文 ====================
    
    def get_my_recent_tweets(self, count: int = 5) -> List[Dict]:
        """获取自己最近发的推文"""
        my_info = self.get_my_info()
        if not my_info["id"]:
            logger.error("❌ 无法获取用户信息，无法查询推文")
            return []
        
        user_id = my_info["id"]
        
        # 方式1: Twitter API v2
        tweets = self._get_tweets_via_api(user_id, count)
        if tweets:
            return tweets
        
        # 方式2: RapidAPI 备用
        if self.rapidapi_key:
            tweets = self._get_tweets_via_rapidapi(my_info["username"], count)
            if tweets:
                return tweets
        
        logger.warning("⚠️ 无法获取推文，所有API均失败")
        return []
    
    def _get_tweets_via_api(self, user_id: str, count: int) -> List[Dict]:
        """通过 Twitter API v2 获取推文"""
        try:
            endpoint = f"https://api.twitter.com/2/users/{user_id}/tweets"
            params = {
                "max_results": max(min(count, 100), 5),  # Twitter API v2 要求 5-100
                "tweet.fields": "created_at,public_metrics,conversation_id",
                "exclude": "retweets,replies"  # 只要自己发的原创推文
            }
            
            resp = self.read_session.get(endpoint, params=params, timeout=15)
            
            if resp.status_code == 200:
                data = resp.json()
                tweets = data.get("data", [])
                logger.info(f"📋 通过 API v2 获取到 {len(tweets)} 条推文")
                return tweets
            else:
                logger.warning(f"API v2 获取推文失败: {resp.status_code} - {resp.text[:200]}")
                return []
        except Exception as e:
            logger.error(f"API v2 获取推文异常: {e}")
            return []
    
    def _get_tweets_via_rapidapi(self, username: str, count: int) -> List[Dict]:
        """通过 RapidAPI 获取推文"""
        try:
            endpoint = f"https://{self.rapidapi_host}/screenname.php"
            params = {"screenname": username, "count": count}
            
            resp = self.rapid_session.get(endpoint, params=params, timeout=15)
            
            if resp.status_code == 200:
                data = resp.json()
                timeline = data.get("timeline", [])
                
                # 转换为统一格式
                tweets = []
                for item in timeline:
                    tweets.append({
                        "id": item.get("tweet_id") or item.get("id"),
                        "text": item.get("text", ""),
                        "conversation_id": item.get("tweet_id") or item.get("id"),
                        "created_at": item.get("created_at", "")
                    })
                
                logger.info(f"📋 通过 RapidAPI 获取到 {len(tweets)} 条推文")
                return tweets
            else:
                logger.warning(f"RapidAPI 获取推文失败: {resp.status_code}")
                return []
        except Exception as e:
            logger.error(f"RapidAPI 获取推文异常: {e}")
            return []
    
    # ==================== 获取推文的评论 ====================
    
    def get_replies_to_tweet(self, tweet_id: str) -> List[Reply]:
        """获取某条推文下的评论"""
        
        # 方式1: Twitter API v2 搜索
        replies = self._get_replies_via_search(tweet_id)
        if replies is not None:
            return replies
        
        # 方式2: Twitter API v2 mentions
        my_info = self.get_my_info()
        if my_info["id"]:
            replies = self._get_replies_via_mentions(my_info["id"], tweet_id)
            if replies is not None:
                return replies
        
        # 方式3: RapidAPI
        if self.rapidapi_key:
            replies = self._get_replies_via_rapidapi(tweet_id)
            if replies is not None:
                return replies
        
        logger.warning(f"⚠️ 无法获取推文 {tweet_id} 的评论")
        return []
    
    def _get_replies_via_search(self, tweet_id: str) -> Optional[List[Reply]]:
        """通过搜索 API 获取回复 (需要 Basic tier)"""
        try:
            endpoint = "https://api.twitter.com/2/tweets/search/recent"
            params = {
                "query": f"conversation_id:{tweet_id}",
                "tweet.fields": "created_at,author_id,in_reply_to_user_id",
                "expansions": "author_id",
                "user.fields": "username",
                "max_results": 20
            }
            
            resp = self.read_session.get(endpoint, params=params, timeout=15)
            
            if resp.status_code == 200:
                return self._parse_api_replies(resp.json(), tweet_id)
            elif resp.status_code == 403:
                logger.info("搜索API不可用 (需要Basic tier)，尝试其他方式")
                return None
            else:
                logger.warning(f"搜索API失败: {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"搜索API异常: {e}")
            return None
    
    def _get_replies_via_mentions(self, user_id: str, target_tweet_id: str) -> Optional[List[Reply]]:
        """通过 mentions API 获取回复"""
        try:
            endpoint = f"https://api.twitter.com/2/users/{user_id}/mentions"
            params = {
                "tweet.fields": "created_at,author_id,in_reply_to_user_id,referenced_tweets",
                "expansions": "author_id",
                "user.fields": "username",
                "max_results": 50
            }
            
            resp = self.read_session.get(endpoint, params=params, timeout=15)
            
            if resp.status_code == 200:
                all_replies = self._parse_api_replies(resp.json(), target_tweet_id)
                # 过滤出回复目标推文的
                filtered = [r for r in all_replies if r.in_reply_to_tweet_id == target_tweet_id]
                return filtered
            elif resp.status_code == 403:
                logger.info("Mentions API 不可用 (需要 Basic tier)")
                return None
            else:
                logger.warning(f"Mentions API 失败: {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"Mentions API 异常: {e}")
            return None
    
    def _get_replies_via_rapidapi(self, tweet_id: str) -> Optional[List[Reply]]:
        """通过 RapidAPI 获取回复"""
        try:
            # twitter-api45 获取推文回复的端点
            endpoint = f"https://{self.rapidapi_host}/tweet_replies.php"
            params = {"id": tweet_id}
            
            resp = self.rapid_session.get(endpoint, params=params, timeout=15)
            
            if resp.status_code == 200:
                data = resp.json()
                replies_data = data.get("replies", data.get("timeline", []))
                
                replies = []
                for item in replies_data:
                    author = item.get("author", {})
                    if isinstance(author, str):
                        author_name = author
                        author_id = ""
                    else:
                        author_name = author.get("screen_name", "unknown")
                        author_id = author.get("id", "")
                    
                    reply = Reply(
                        id=str(item.get("tweet_id") or item.get("id", "")),
                        text=item.get("text", ""),
                        author_id=str(author_id),
                        author_username=author_name,
                        in_reply_to_tweet_id=tweet_id,
                        created_at=item.get("created_at", "")
                    )
                    replies.append(reply)
                
                logger.info(f"📬 通过 RapidAPI 获取到 {len(replies)} 条回复")
                return replies
            else:
                logger.warning(f"RapidAPI 回复获取失败: {resp.status_code}")
                return None
        except Exception as e:
            logger.error(f"RapidAPI 回复异常: {e}")
            return None
    
    def _parse_api_replies(self, data: Dict, target_tweet_id: str) -> List[Reply]:
        """解析 Twitter API v2 返回的回复数据"""
        replies = []
        
        # 建立 author_id -> username 映射
        users_map = {}
        for user in data.get("includes", {}).get("users", []):
            users_map[user["id"]] = user.get("username", "unknown")
        
        for tweet in data.get("data", []):
            # 跳过自己发的（不要回复自己）
            my_info = self.get_my_info()
            if tweet.get("author_id") == my_info.get("id"):
                continue
            
            # 检查是否是回复目标推文
            referenced = tweet.get("referenced_tweets", [])
            is_reply_to_target = any(
                ref.get("id") == target_tweet_id and ref.get("type") == "replied_to"
                for ref in referenced
            ) if referenced else True  # 如果没有 referenced_tweets 信息就保留
            
            if is_reply_to_target or tweet.get("conversation_id") == target_tweet_id:
                reply = Reply(
                    id=tweet["id"],
                    text=tweet.get("text", ""),
                    author_id=tweet.get("author_id", ""),
                    author_username=users_map.get(tweet.get("author_id", ""), "unknown"),
                    in_reply_to_tweet_id=target_tweet_id,
                    created_at=tweet.get("created_at", "")
                )
                replies.append(reply)
        
        return replies
    
    # ==================== 生成并发送回复 ====================
    
    def generate_reply_text(self, generator, original_tweet_text: str, comment: Reply) -> str:
        """用 AI 生成对评论的回复"""
        
        # 自定义 prompt，让碎碎知道这是回复评论
        custom_prompt = """你叫"碎碎"，是一个幽默风趣的推文机器人。

现在有人在你的推文下面评论了，请生成一条回复。

【核心原则】紧扣评论内容！回复必须和对方说的话直接相关，禁止扯无关话题。

风格要求：
1. **有礼貌** — 语气友善温暖
2. **幽默风趣** — 一点俏皮就好，不要硬凑笑话
3. **精简** — 一句话，最多两句，绝不啰嗦

语言规则：
- 对方用什么语言，你就用什么语言回复
- 中文评论 → 中文回复；英文评论 → 英文回复

回复策略：
- 对方提问 → 先给出有见地的简短回答，再加一点幽默
- 对方赞同 → 简短感谢 + 一句俏皮话
- 对方吐槽 → 自嘲或接梗
- 对方闲聊 → 友好互动

禁止事项：
- 禁止编造不相关的比喻或类比
- 禁止提及评论中没有出现的概念
- 禁止空洞的套话

直接输出回复内容，不加引号、不加前缀。
"""
        
        reply = generator.generate_reply(
            tweet_text=f"[你的原推文] {original_tweet_text}\n\n[对方的评论] @{comment.author_username}: {comment.text}",
            tweet_author=comment.author_username,
            custom_prompt=custom_prompt
        )
        
        return reply.text if reply.safety_check_passed else ""
    
    def send_reply(self, text: str, reply_to_tweet_id: str, reply_to_username: str) -> Dict:
        """发送回复"""
        if not self.auth:
            logger.error("❌ 未配置 OAuth，无法发送回复")
            return {"success": False, "error": "未配置 OAuth"}
        
        # 去掉 AI 生成内容中可能已有的 @mention，避免重复
        clean_text = text.lstrip()
        if clean_text.startswith(f"@{reply_to_username}"):
            clean_text = clean_text[len(f"@{reply_to_username}"):].lstrip()
        
        mention = f"@{reply_to_username} "
        full_text = mention + clean_text
        
        if len(full_text) > 280:
            full_text = full_text[:277] + "..."
        
        if self.dry_run:
            logger.info(f"🔮 [模拟] 回复 @{reply_to_username}: {full_text}")
            return {"success": True, "dry_run": True, "text": full_text}
        
        try:
            endpoint = "https://api.twitter.com/2/tweets"
            payload = {
                "text": full_text,
                "reply": {
                    "in_reply_to_tweet_id": reply_to_tweet_id
                }
            }
            
            resp = requests.post(endpoint, auth=self.auth, json=payload, timeout=30)
            
            if resp.status_code == 201:
                data = resp.json()
                tweet_id = data["data"]["id"]
                url = f"https://twitter.com/i/web/status/{tweet_id}"
                logger.info(f"✅ 回复成功: {url}")
                return {"success": True, "tweet_id": tweet_id, "url": url}
            elif resp.status_code == 429:
                logger.warning("⚠️ 触发限流")
                return {"success": False, "error": "rate_limited"}
            else:
                logger.error(f"❌ 回复失败: {resp.status_code} - {resp.text[:200]}")
                return {"success": False, "error": f"{resp.status_code}: {resp.text[:200]}"}
        except Exception as e:
            logger.error(f"❌ 回复异常: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== 主流程 ====================
    
    def run_once(self, generator, tweet_count: int = 5) -> Dict:
        """
        执行一次监听+回复流程
        
        Args:
            generator: ReplyGenerator 实例
            tweet_count: 检查最近几条推文
            
        Returns:
            运行结果统计
        """
        stats = {
            "tweets_checked": 0,
            "new_replies_found": 0,
            "replies_sent": 0,
            "replies_failed": 0,
            "details": []
        }
        
        print("🔍 碎碎回复监听器启动...")
        print("=" * 60)
        
        # 1. 获取自己的信息
        my_info = self.get_my_info()
        if not my_info["id"]:
            print("❌ 无法获取用户信息，终止")
            return stats
        
        print(f"👤 当前账号: @{my_info['username']} (ID: {my_info['id']})")
        
        # 2. 获取自己最近的推文
        print(f"\n📋 获取最近 {tweet_count} 条推文...")
        my_tweets = self.get_my_recent_tweets(count=tweet_count)
        
        if not my_tweets:
            print("❌ 没有获取到推文")
            return stats
        
        print(f"✅ 获取到 {len(my_tweets)} 条推文")
        
        replies_sent_total = 0
        
        # 3. 逐条检查回复
        for i, tweet in enumerate(my_tweets):
            tweet_id = tweet.get("id", "")
            tweet_text = tweet.get("text", "")
            
            print(f"\n{'─' * 60}")
            print(f"📝 [{i+1}/{len(my_tweets)}] 检查推文: {tweet_text[:80]}...")
            print(f"   ID: {tweet_id}")
            
            stats["tweets_checked"] += 1
            
            # 获取这条推文的回复
            replies = self.get_replies_to_tweet(tweet_id)
            
            if not replies:
                print("   💭 暂无评论")
                continue
            
            # 过滤已处理的
            new_replies = [r for r in replies if r.id not in self._processed_ids]
            
            if not new_replies:
                print(f"   💭 {len(replies)} 条评论均已处理")
                continue
            
            print(f"   🆕 发现 {len(new_replies)} 条新评论！")
            stats["new_replies_found"] += len(new_replies)
            
            # 处理每条新评论
            for reply in new_replies:
                if replies_sent_total >= self.max_replies_per_run:
                    print(f"\n⚠️ 已达到单次运行上限 ({self.max_replies_per_run} 条)")
                    break
                
                print(f"\n   💬 @{reply.author_username}: {reply.text[:100]}")
                
                # AI 生成回复
                print("   🤖 碎碎思考中...")
                reply_text = self.generate_reply_text(generator, tweet_text, reply)
                
                if not reply_text:
                    print("   ⚠️ 生成失败或未通过安全检查，跳过")
                    self._mark_processed(reply.id)
                    continue
                
                print(f"   📤 碎碎回复: {reply_text}")
                
                # 发送回复
                result = self.send_reply(
                    text=reply_text,
                    reply_to_tweet_id=reply.id,  # 回复评论本身
                    reply_to_username=reply.author_username
                )
                
                if result.get("success"):
                    stats["replies_sent"] += 1
                    replies_sent_total += 1
                    url = result.get("url", "")
                    mode = "[模拟]" if result.get("dry_run") else ""
                    print(f"   ✅ {mode} 回复成功! {url}")
                    
                    stats["details"].append({
                        "comment_by": reply.author_username,
                        "comment": reply.text[:100],
                        "reply": reply_text,
                        "url": url
                    })
                else:
                    stats["replies_failed"] += 1
                    print(f"   ❌ 回复失败: {result.get('error', '未知错误')}")
                
                # 标记为已处理
                self._mark_processed(reply.id)
                
                # 发送间隔，避免限流
                if replies_sent_total < self.max_replies_per_run:
                    time.sleep(self.reply_delay_seconds)
        
        # 4. 打印汇总
        print(f"\n{'=' * 60}")
        print("📊 运行汇总")
        print(f"   检查推文: {stats['tweets_checked']}")
        print(f"   新评论: {stats['new_replies_found']}")
        print(f"   成功回复: {stats['replies_sent']}")
        print(f"   失败: {stats['replies_failed']}")
        print(f"   模式: {'模拟' if self.dry_run else '真实'}")
        print(f"   已处理总计: {len(self._processed_ids)}")
        print("=" * 60)
        
        return stats
    
    def run_loop(self, generator, interval_seconds: int = 300, tweet_count: int = 5):
        """
        循环运行监听（每隔一段时间检查一次）
        
        Args:
            generator: ReplyGenerator 实例
            interval_seconds: 检查间隔（秒），默认5分钟
            tweet_count: 每次检查最近几条推文
        """
        print(f"🔄 碎碎回复监听器循环模式 | 间隔: {interval_seconds}秒")
        print("   按 Ctrl+C 停止\n")
        
        try:
            while True:
                self.run_once(generator, tweet_count)
                print(f"\n⏰ 下次检查: {interval_seconds} 秒后...\n")
                time.sleep(interval_seconds)
        except KeyboardInterrupt:
            print("\n\n👋 碎碎监听器已停止")
            self._save_state()
    
    # ==================== 辅助方法 ====================
    
    def _mark_processed(self, reply_id: str):
        """标记评论为已处理"""
        self._processed_ids.add(reply_id)
        self.state.processed_reply_ids = list(self._processed_ids)
        self.state.last_check_time = datetime.now(timezone.utc).isoformat()
        self._save_state()
    
    def _save_state(self):
        """保存状态"""
        Path(self.state_path).parent.mkdir(parents=True, exist_ok=True)
        self.state.save(self.state_path)
    
    def reset_state(self):
        """重置状态（清除所有已处理记录）"""
        self._processed_ids.clear()
        self.state = MonitorState(
            processed_reply_ids=[],
            last_check_time=datetime.now(timezone.utc).isoformat(),
            my_user_id=self.state.my_user_id,
            my_username=self.state.my_username
        )
        self._save_state()
        logger.info("🔄 状态已重置")


# ==================== 便捷函数 ====================

def create_monitor_from_config(config_path: str = "config/settings.yaml") -> ReplyMonitor:
    """从配置文件创建 ReplyMonitor"""
    import yaml
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    twitter_config = config.get('twitter', {})
    rapidapi_config = config.get('rapidapi', {})
    
    return ReplyMonitor(
        bearer_token=twitter_config.get('bearer_token', ''),
        api_key=twitter_config.get('api_key', ''),
        api_secret=twitter_config.get('api_secret', ''),
        access_token=twitter_config.get('access_token', ''),
        access_token_secret=twitter_config.get('access_token_secret', ''),
        rapidapi_key=rapidapi_config.get('key', ''),
        rapidapi_host=rapidapi_config.get('host', 'twitter-api45.p.rapidapi.com'),
        state_path="data/monitor_state.json",
        dry_run=twitter_config.get('dry_run', True)
    )
