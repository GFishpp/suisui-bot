#!/usr/bin/env python3
"""
碎碎实战工具 - 回复指定推文
用法: python reply_to.py <推文URL或内容>
"""
import sys
import re
import os

sys.path.insert(0, 'src')

from generator import create_generator_from_config
from poster import create_poster_from_config

def extract_tweet_info(text: str):
    """
    从输入提取推文信息
    支持:
    1. Twitter/X URL: https://twitter.com/username/status/1234567890
    2. 直接文本: @username: 推文内容
    """
    # 尝试匹配 URL
    url_pattern = r'https?://(?:twitter\.com|x\.com)/(\w+)/status/(\d+)'
    match = re.search(url_pattern, text)
    
    if match:
        return {
            'type': 'url',
            'author': match.group(1),
            'tweet_id': match.group(2),
            'url': match.group(0)
        }
    
    # 尝试匹配 @username: content 格式
    mention_pattern = r'@?(\w+):\s*(.+)'
    match = re.search(mention_pattern, text, re.DOTALL)
    
    if match:
        return {
            'type': 'text',
            'author': match.group(1),
            'content': match.group(2).strip()
        }
    
    # 默认：整个输入作为内容，作者为 unknown
    return {
        'type': 'text',
        'author': 'unknown',
        'content': text.strip()
    }


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  python reply_to.py 'https://twitter.com/elonmusk/status/1234567890'")
        print("  python reply_to.py '@elonmusk: Mars is looking nice'")
        print("  python reply_to.py '推文内容...'")
        sys.exit(1)
    
    # 获取输入
    input_text = " ".join(sys.argv[1:])
    
    print("=" * 60)
    print("碎碎实战模式 - 生成回复")
    print("=" * 60)
    print()
    
    # 解析推文信息
    tweet_info = extract_tweet_info(input_text)
    
    if tweet_info['type'] == 'url':
        print(f"解析到推文链接:")
        print(f"  作者: @{tweet_info['author']}")
        print(f"  ID: {tweet_info['tweet_id']}")
        print(f"  URL: {tweet_info['url']}")
        print()
        print("⚠️  注意: 当前需要手动输入推文内容")
        print("  （自动抓取功能需要 RapidAPI）")
        print()
        content = input("请输入该推文的内容: ").strip()
        author = tweet_info['author']
        tweet_id = tweet_info['tweet_id']
    else:
        author = tweet_info['author']
        content = tweet_info['content']
        tweet_id = None
        print(f"推文作者: @{author}")
        print(f"推文内容: {content[:100]}{'...' if len(content) > 100 else ''}")
        print()
    
    if not content:
        print("❌ 推文内容为空，退出")
        sys.exit(1)
    
    # 生成回复
    print("🤖 碎碎正在生成回复...")
    print("-" * 60)
    
    try:
        generator = create_generator_from_config()
        reply = generator.generate_reply(content, author)
        
        if not reply.safety_check_passed:
            print("⚠️  回复未通过安全检查，建议跳过")
            sys.exit(1)
        
        print(f"\n💬 生成的回复:")
        print(f"  {reply.text}")
        print(f"\n  [信心度: {reply.confidence:.2f}]")
        print()
        
        # 询问是否发布
        if tweet_id:
            confirm = input("是否发布此回复? [y/N]: ").strip().lower()
            if confirm == 'y':
                poster = create_poster_from_config()
                result = poster.post_reply(
                    reply_text=reply.text,
                    reply_to_tweet_id=tweet_id,
                    reply_to_username=author
                )
                
                if result.success:
                    print(f"\n✅ 发布成功!")
                    if result.url:
                        print(f"   链接: {result.url}")
                else:
                    print(f"\n❌ 发布失败: {result.message}")
            else:
                print("\n⏭️  已取消发布")
        else:
            print("\nℹ️  未提供推文ID，仅在本地生成回复")
            print("   （要发布，请提供推文URL）")
    
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
