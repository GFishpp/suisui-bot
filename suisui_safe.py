#!/usr/bin/env python3
"""
碎碎安全发推模式
默认 dry_run（仅预览），需要确认后才真正发推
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
5. 不要加任何标签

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

def preview_tweet(text):
    """预览推文"""
    print("\n" + "=" * 60)
    print("[预览模式] 生成的推文：")
    print("=" * 60)
    print(text)
    print("=" * 60)
    print(f"字符数: {len(text)} / 280")
    print()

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
                "error": f"API error: {response.status_code}"
            }
    except Exception as e:
        return {"success": False, "error": str(e)}

def main():
    print("=" * 60)
    print("[SuiSui] 安全发推模式")
    print("=" * 60)
    print()
    print("模式说明:")
    print("  1. AI 生成推文（预览）")
    print("  2. 你确认后才真正发推")
    print("  3. 不确认则仅保存，不发推")
    print()
    
    # 输入主题
    topic = input("请输入推文主题（默认: 疯狂星期四）: ").strip()
    if not topic:
        topic = "疯狂星期四"
    
    print(f"\n[Step 1] AI 生成推文...")
    print(f"主题: {topic}")
    
    tweet_text = generate_tweet(topic)
    
    # 预览
    preview_tweet(tweet_text)
    
    # 用户确认
    print("请选择操作:")
    print("  [y] 确认发推")
    print("  [n] 取消（仅保存）")
    print("  [r] 重新生成")
    
    choice = input("\n输入选择 (y/n/r): ").strip().lower()
    
    if choice == "r":
        # 重新生成
        print("\n重新生成...")
        tweet_text = generate_tweet(topic)
        preview_tweet(tweet_text)
        choice = input("确认发推? (y/n): ").strip().lower()
    
    if choice == "y":
        print("\n[Step 2] 发布到 Twitter...")
        result = post_tweet(tweet_text)
        
        if result["success"]:
            print("[OK] 发推成功!")
            print(f"Tweet ID: {result['tweet_id']}")
            print(f"URL: {result['url']}")
            
            # 保存记录
            log_file = Path("tweet_history.txt")
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {result['tweet_id']}: {tweet_text}\n")
        else:
            print(f"[X] 发推失败: {result['error']}")
    else:
        # 仅保存，不发推
        log_file = Path("tweet_drafts.txt")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {tweet_text}\n")
        print("\n[OK] 已保存到草稿箱，未发推")
    
    print("\n[SuiSui] 完成")

if __name__ == "__main__":
    main()
