#!/usr/bin/env python3
"""
删除指定推文
"""
import requests
from requests_oauthlib import OAuth1
import yaml

def load_config():
    with open("config/settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def delete_tweet(tweet_id):
    """删除推文"""
    config = load_config()
    twitter_config = config.get("twitter", {})
    
    auth = OAuth1(
        twitter_config["api_key"],
        twitter_config["api_secret"],
        twitter_config["access_token"],
        twitter_config["access_token_secret"]
    )
    
    # 使用 v2 API 删除
    url = f"https://api.twitter.com/2/tweets/{tweet_id}"
    
    try:
        response = requests.delete(url, auth=auth, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print(f"[OK] 推文 {tweet_id} 已删除")
            return True
        else:
            print(f"[X] 删除失败: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"[X] 错误: {e}")
        return False

# 删除有问题的推文
tweet_id = "2034619419352084857"
print("=" * 60)
print("删除推文")
print("=" * 60)
print(f"Tweet ID: {tweet_id}")
delete_tweet(tweet_id)
