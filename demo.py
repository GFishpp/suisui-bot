#!/usr/bin/env python3
"""
碎碎功能演示 - 结果输出到文件
"""
import sys
from pathlib import Path
from datetime import datetime

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.generator import create_generator_from_config
from src.mock_twitter import MockTwitterAPI
from src.poster import TwitterPoster

def demo_suisui():
    """演示碎碎完整工作流程"""
    output_lines = []
    
    output_lines.append("=" * 70)
    output_lines.append("[SuiSui] 碎碎功能演示")
    output_lines.append("=" * 70)
    output_lines.append("")
    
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
    
    # 初始化组件
    output_lines.append("[初始化] 加载 AI 生成器和发布器...")
    generator = create_generator_from_config()
    poster = TwitterPoster(dry_run=True, use_mock=True)
    output_lines.append("[OK] 组件加载完成")
    output_lines.append("")
    
    # 处理每条推文
    for i, tweet in enumerate(mock_tweets, 1):
        output_lines.append("-" * 70)
        output_lines.append(f"[推文 {i}/3]")
        output_lines.append(f"作者: @{tweet['author']}")
        output_lines.append(f"内容: {tweet['text']}")
        output_lines.append(f"互动: [点赞]{tweet['like_count']} [转发]{tweet['retweet_count']}")
        output_lines.append("")
        
        # Step 2: AI 生成回复
        output_lines.append("[AI 思考中...]")
        reply = generator.generate_reply(tweet['text'], tweet['author'])
        # 过滤 emoji
        reply_text = reply.text.encode('ascii', errors='ignore').decode('ascii')
        output_lines.append(f"[生成回复]: {reply_text}")
        output_lines.append("")
        
        # Step 3: 模拟发布
        output_lines.append("[模拟发布...]")
        result = poster.post_reply(
            reply_text=reply.text,
            reply_to_tweet_id=tweet['id'],
            reply_to_username=tweet['author']
        )
        output_lines.append(f"[结果]: {result.message}")
        output_lines.append("")
    
    output_lines.append("-" * 70)
    output_lines.append("")
    output_lines.append("=" * 70)
    output_lines.append("[SuiSui] 演示完成!")
    output_lines.append("=" * 70)
    output_lines.append("")
    output_lines.append("说明:")
    output_lines.append("  - 以上使用的是 Mock 数据(非真实推文)")
    output_lines.append("  - AI 回复生成是真实调用 Kimi API")
    output_lines.append("  - 发布环节为模拟模式(未真实发推)")
    output_lines.append("")
    output_lines.append("要真实发推,需要:")
    output_lines.append("  1. Twitter API Basic 订阅 ($100/月)")
    output_lines.append("  2. 或使用浏览器自动化方案")
    
    # 写入文件
    output_file = Path("demo_result.txt")
    output_file.write_text("\n".join(output_lines), encoding='utf-8')
    
    # 打印到控制台(简单版本)
    print("=" * 70)
    print("[SuiSui] 碎碎功能演示")
    print("=" * 70)
    print()
    print("正在运行...")
    print()
    
    for i, tweet in enumerate(mock_tweets, 1):
        print(f"[推文 {i}] @{tweet['author']}")
        print(f"  原文: {tweet['text'][:60]}...")
        
        reply = generator.generate_reply(tweet['text'], tweet['author'])
        reply_text = reply.text.encode('ascii', errors='ignore').decode('ascii')
        print(f"  AI回复: {reply_text[:80]}...")
        print()
    
    print("=" * 70)
    print("[OK] 演示完成!")
    print(f"详细结果已保存到: {output_file.absolute()}")

if __name__ == "__main__":
    demo_suisui()
