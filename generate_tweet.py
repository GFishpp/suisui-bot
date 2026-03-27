#!/usr/bin/env python3
"""
碎碎生成特定推文并推送到飞书
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.generator import create_generator_from_config

def generate_tweet(text):
    """生成推文内容"""
    print(f"[SuiSui] 生成推文: {text}")
    
    generator = create_generator_from_config()
    
    # 使用 generator 的提示词模板生成风趣的推文
    prompt = f"""
你是一个风趣幽默的 Twitter 用户，叫"碎碎"。

请围绕以下主题，生成一条风趣、幽默、有梗的推文（中文）：
主题: {text}

要求:
1. 风格: witty（机智幽默）
2. 可以玩梗、吐槽、或者有趣的观察
3. 可以适当使用 emoji
4. 长度适合 Twitter（不超过 280 字符）
5. 结尾可以加上 #碎碎 #疯狂星期四 等标签

直接输出推文内容，不要解释。
"""
    
    # 调用 Kimi API 生成
    from src.generator import ReplyGenerator
    import os
    import yaml
    
    # 加载配置
    with open("config/settings.yaml", 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    openai_config = config.get('openai', {})
    
    from openai import OpenAI
    
    client = OpenAI(
        api_key=openai_config.get('api_key'),
        base_url=openai_config.get('base_url', 'https://api.moonshot.cn/v1')
    )
    
    response = client.chat.completions.create(
        model=openai_config.get('model', 'moonshot-v1-8k'),
        messages=[
            {"role": "system", "content": "你是一个风趣幽默的 Twitter 用户，擅长吐槽和玩梗。"},
            {"role": "user", "content": prompt}
        ],
        temperature=0.8,
        max_tokens=150
    )
    
    tweet = response.choices[0].message.content.strip()
    return tweet

if __name__ == "__main__":
    topic = "疯狂星期四，我要吃烤翅"
    tweet = generate_tweet(topic)
    
    print("\n" + "="*60)
    print("[SuiSui] 生成的推文：")
    print("="*60)
    print(tweet)
    print("="*60)
    
    # 保存到文件
    output_file = Path("generated_tweet.txt")
    output_file.write_text(tweet, encoding='utf-8')
    print(f"\n[OK] 已保存到: {output_file}")
