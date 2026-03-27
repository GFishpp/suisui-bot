#!/usr/bin/env python3
"""
碎碎自动发推 - 完整流程（带随机内容避免重复）
"""
import yaml
from openai import OpenAI
from pathlib import Path
import requests
from requests_oauthlib import OAuth1
import time

def load_config():
    with open("config/settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def generate_tweet(topic="疯狂星期四"):
    """AI 生成推文"""
    config = load_config()
    openai_config = config.get("openai", {})
    
    client = OpenAI(
        api_key=openai_config.get("api_key"),
        base_url=openai_config.get("base_url", "https://api.moonshot.cn/v1")
    )
    
    prompt = f"""你是一个风趣幽默的 Twitter 用户。

请围绕以下主题，生成一条风趣、幽默、有梗的推文（中文）：
主题: {topic}

要求:
1. 风格: witty（机智幽默）
2. 可以玩梗、吐槽、或者有趣的观察
3. 可以适当使用 emoji
4. 长度适合 Twitter（不超过 280 字符）
5. 不要加任何标签（如 #标签）

直接输出推文内容，不要解释。"""
    
    response = client.chat.completions.create(
        model=openai_config.get("model", "moonshot-v1-8k"),
        messages=[
            {"role": "system", "content": "你是一个风趣幽默的 Twitter 用户，擅长吐槽和玩梗。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.8,
        max_tokens=150
    )
    
    return response.choices[0].message.content.strip()

def post_tweet(text):
    """使用 Twitter API 发推"""
    config = load_config()
    twitter_config = config.get("twitter", {})
    
    auth = OAuth1(
        twitter_config["api_key"],
        twitter_config["api_secret"],
        twitter_config["access_token"],
        twitter_config["access_token_secret"]
    )
    
    url = "https://api.twitter.com/2/tweets"
    payload = {"text": text}
    
    try:
        response = requests.post(url, auth=auth, json=payload, timeout=30)
        
        if response.status_code == 201:
            data = response.json()
            tweet_id = data["data"]["id"]
            return {
                "success": True,
                "tweet_id": tweet_id,
                "url": f"https://twitter.com/i/web/status/{tweet_id}"
            }
        else:
            return {
                "success": False,
                "error": f"API error: {response.status_code}, {response.text[:100]}"
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

def main():
    print("=" * 60)
    print("[SuiSui] AI Generate + Twitter Auto Post")
    print("=" * 60)
    print()
    
    # 生成推文
    topic = "疯狂星期四"
    print("[Step 1] AI generating tweet...")
    print(f"Topic: {topic}")
    
    tweet_text = generate_tweet(topic)
    
    print("[OK] AI generation done")
    print()
    
    # 发推
    print("[Step 2] Posting to Twitter...")
    result = post_tweet(tweet_text)
    
    if result["success"]:
        print("[OK] Tweet posted!")
        print(f"Tweet ID: {result['tweet_id']}")
        print(f"URL: {result['url']}")
        
        # 保存记录
        log_file = Path("tweet_history.txt")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"{result['tweet_id']}: {tweet_text}\n")
        
        return True
    else:
        print(f"[X] Failed: {result['error']}")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
