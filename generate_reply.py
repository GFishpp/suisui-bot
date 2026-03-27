#!/usr/bin/env python3
"""
碎碎回复推文 - 先生成内容预览
"""
import yaml
from openai import OpenAI
from pathlib import Path
import requests
from requests_oauthlib import OAuth1

def load_config():
    with open("config/settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def generate_reply(tweet_text, author):
    """AI 生成回复"""
    config = load_config()
    openai_config = config.get("openai", {})
    
    client = OpenAI(
        api_key=openai_config.get("api_key"),
        base_url=openai_config.get("base_url", "https://api.moonshot.cn/v1")
    )
    
    prompt = f"""你是碎碎，一个风趣幽默的 Twitter 用户。

原推文作者: @{author}
原推文内容: {tweet_text}

请生成一条风趣、幽默、有梗的回复（中文）：
要求:
1. 风格: witty（机智幽默）
2. 可以吐槽、调侃、或者有趣的互动
3. 可以适当使用 emoji
4. 长度适合 Twitter 回复（不超过 280 字符）
5. 如果有梗，可以玩梗

直接输出回复内容，不要解释。"""
    
    response = client.chat.completions.create(
        model=openai_config.get("model", "moonshot-v1-8k"),
        messages=[
            {"role": "system", "content": "你是一个风趣幽默的 Twitter 用户，擅长吐槽和互动。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.8,
        max_tokens=150
    )
    
    return response.choices[0].message.content.strip()

def post_reply(reply_text, tweet_id, username):
    """使用 Twitter API 回复推文"""
    config = load_config()
    twitter_config = config.get("twitter", {})
    
    auth = OAuth1(
        twitter_config["api_key"],
        twitter_config["api_secret"],
        twitter_config["access_token"],
        twitter_config["access_token_secret"]
    )
    
    # 构建回复内容（添加 @mention）
    mention = f"@{username} "
    full_text = mention + reply_text
    
    # 检查长度
    if len(full_text) > 280:
        full_text = full_text[:277] + "..."
    
    # 使用 v2 API
    url = "https://api.twitter.com/2/tweets"
    payload = {
        "text": full_text,
        "reply": {
            "in_reply_to_tweet_id": tweet_id
        }
    }
    
    try:
        response = requests.post(url, auth=auth, json=payload, timeout=30)
        
        if response.status_code == 201:
            data = response.json()
            return {
                "success": True,
                "tweet_id": data["data"]["id"],
                "url": f"https://twitter.com/i/web/status/{data['data']['id']}"
            }
        else:
            # 尝试 v1.1
            url_v1 = "https://api.twitter.com/1.1/statuses/update.json"
            payload_v1 = {
                "status": full_text,
                "in_reply_to_status_id": tweet_id,
                "auto_populate_reply_metadata": "true"
            }
            response = requests.post(url_v1, auth=auth, data=payload_v1, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "tweet_id": data["id"],
                    "url": f"https://twitter.com/i/web/status/{data['id']}"
                }
            else:
                return {"success": False, "error": f"API error: {response.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def main():
    # 推文信息
    tweet_url = "https://x.com/GFishVision/status/2034201277953876196"
    tweet_id = "2034201277953876196"
    author = "GFishVision"
    
    # 由于没有抓取功能，假设推文内容（用户应该提供）
    # 这里用占位符，实际应该让用户输入
    tweet_content = "推文内容（需要用户提供原文）"
    
    print("=" * 60)
    print("[SuiSui] 生成推文回复")
    print("=" * 60)
    print()
    print(f"目标推文: {tweet_url}")
    print(f"作者: @{author}")
    print()
    
    # 生成回复
    print("[Step 1] AI 生成回复...")
    reply = generate_reply(tweet_content, author)
    
    # 显示预览
    print()
    print("-" * 60)
    print("[预览] 生成的回复:")
    print("-" * 60)
    print(f"@{author} {reply}")
    print("-" * 60)
    print(f"字符数: {len(reply) + len(author) + 1} / 280")
    print()
    
    # 保存到文件供查看
    preview_file = Path("reply_preview.txt")
    preview_file.write_text(f"@{author} {reply}", encoding="utf-8")
    print(f"[OK] 预览已保存到: {preview_file}")
    
    return reply, tweet_id, author

if __name__ == "__main__":
    reply, tweet_id, author = main()
