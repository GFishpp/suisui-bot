#!/usr/bin/env python3
"""
碎碎 + 飞书推送
把生成的回复推送到飞书，你手动复制到 Twitter
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.generator import create_generator_from_config

# Mock 热门推文数据
mock_tweets = [
    {
        "id": "1234567890",
        "author": "elonmusk",
        "text": "AI is the future. We are living in the most interesting time in human history.",
        "like_count": 154000,
        "retweet_count": 28000
    },
    {
        "id": "9876543210",
        "author": "tech_guru",
        "text": "Just spent 6 hours debugging a one-line error. Programming is fun they said.",
        "like_count": 5200,
        "retweet_count": 890
    },
    {
        "id": "555566667777",
        "author": "foodie_lisa",
        "text": "My souffle collapsed again. Third time this week. I quit.",
        "like_count": 1200,
        "retweet_count": 150
    }
]

def generate_and_push():
    """生成回复并推送到飞书"""
    print("[SuiSui] 开始生成回复...")
    
    generator = create_generator_from_config()
    
    replies = []
    for i, tweet in enumerate(mock_tweets, 1):
        print(f"[推文 {i}] @{tweet['author']} - 生成中...")
        
        reply = generator.generate_reply(tweet['text'], tweet['author'])
        
        replies.append({
            "original_author": tweet['author'],
            "original_text": tweet['text'][:100],
            "reply_text": reply.text,
            "tweet_url": f"https://twitter.com/i/web/status/{tweet['id']}"
        })
    
    # 格式化消息
    message = format_feishu_message(replies)
    
    # 保存到文件（也可以直接发送）
    output_file = Path("replies_for_feishu.txt")
    output_file.write_text(message, encoding='utf-8')
    
    print(f"\n[OK] 已生成 {len(replies)} 条回复")
    print(f"[OK] 内容已保存到: {output_file}")
    
    return message

def format_feishu_message(replies):
    """格式化为飞书消息"""
    lines = []
    lines.append("🪙 **碎碎每日推荐回复** 🪙")
    lines.append("")
    lines.append("以下是 AI 生成的热门推文回复，可直接复制到 Twitter：")
    lines.append("---")
    
    for i, r in enumerate(replies, 1):
        lines.append(f"\n**回复 {i}**")
        lines.append(f"📌 原推: @{r['original_author']}")
        lines.append(f"💬 内容: {r['original_text']}...")
        lines.append(f"🔗 链接: {r['tweet_url']}")
        lines.append(f"\n✍️ **AI回复** (复制下面内容)：")
        lines.append(f"```")
        lines.append(r['reply_text'])
        lines.append(f"```")
        lines.append("---")
    
    lines.append("\n💡 **使用方式**：")
    lines.append("1. 点击推文链接")
    lines.append("2. 复制 AI 回复内容")
    lines.append("3. 粘贴到 Twitter 评论区发送")
    
    return "\n".join(lines)

if __name__ == "__main__":
    message = generate_and_push()
    print("\n" + "=" * 60)
    print("推送内容预览：")
    print("=" * 60)
    print(message[:500] + "...")
