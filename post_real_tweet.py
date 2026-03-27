#!/usr/bin/env python3
"""
使用真实 Twitter API 发推
"""
import requests
from requests_oauthlib import OAuth1
import yaml
from pathlib import Path

def load_config():
    with open("config/settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def post_tweet(text):
    """使用 Twitter API 发推"""
    config = load_config()
    twitter_config = config.get("twitter", {})
    
    # OAuth 1.0a 认证
    auth = OAuth1(
        twitter_config["api_key"],
        twitter_config["api_secret"],
        twitter_config["access_token"],
        twitter_config["access_token_secret"]
    )
    
    # 尝试 v2 API
    url_v2 = "https://api.twitter.com/2/tweets"
    payload = {"text": text}
    
    print("[SuiSui] 尝试使用 API v2 发推...")
    
    try:
        response = requests.post(url_v2, auth=auth, json=payload, timeout=30)
        
        print(f"[SuiSui] 状态码: {response.status_code}")
        
        if response.status_code == 201:
            data = response.json()
            tweet_id = data["data"]["id"]
            print("[OK] 发推成功!")
            print(f"[OK] Tweet ID: {tweet_id}")
            print(f"[OK] URL: https://twitter.com/i/web/status/{tweet_id}")
            return True
        else:
            print(f"[X] v2 API 失败: {response.status_code}")
            print(f"[X] 响应: {response.text[:200]}")
            
            # 尝试 v1.1 API
            print("\n[SuiSui] 尝试使用 API v1.1...")
            url_v1 = "https://api.twitter.com/1.1/statuses/update.json"
            response = requests.post(url_v1, auth=auth, data={"status": text}, timeout=30)
            
            print(f"[SuiSui] 状态码: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                tweet_id = data["id"]
                print("[OK] 发推成功!")
                print(f"[OK] Tweet ID: {tweet_id}")
                print(f"[OK] URL: https://twitter.com/i/web/status/{tweet_id}")
                return True
            else:
                print(f"[X] v1.1 API 也失败: {response.status_code}")
                print(f"[X] 响应: {response.text[:200]}")
                return False
            
    except Exception as e:
        print(f"[X] 错误: {e}")
        return False

if __name__ == "__main__":
    # 读取生成的推文
    tweet_file = Path("tweet_output.txt")
    if tweet_file.exists():
        tweet_text = tweet_file.read_text(encoding="utf-8").strip()
    else:
        # 默认推文
        tweet_text = "疯狂星期四，我终于可以光明正大地变成烤翅狂魔了！别问我为什么周四才吃，可能是因为周一到周三我都在忙着向老板证明我是个工作狂魔。不过现在，是时候让那些焦香四溢的鸡翅占领我的胃了！别担心，我保证不会吃出翅翼效应，明天依旧是个能坐办公室的正常人。#碎碎 #疯狂星期四"
    
    print("=" * 60)
    print("[SuiSui] Twitter API Real Post")
    print("=" * 60)
    print()
    
    success = post_tweet(tweet_text)
    
    print()
    if success:
        print("[OK] Done!")
    else:
        print("[X] Failed")
