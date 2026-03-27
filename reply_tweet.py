#!/usr/bin/env python3
"""
飞书推文测试工具
接收推文，调用碎碎生成回复
"""
import sys
sys.path.insert(0, 'src')

from generator import create_generator_from_config

def generate_reply_for_tweet(tweet_text: str, author: str = "user") -> str:
    """
    为推文生成碎碎回复
    """
    try:
        generator = create_generator_from_config()
        reply = generator.generate_reply(tweet_text, author)
        
        if reply.safety_check_passed:
            return f"碎碎回复:\n{reply.text}\n\n[信心度: {reply.confidence:.2f}]"
        else:
            return "回复未通过安全检查，建议跳过这条"
    except Exception as e:
        return f"生成失败: {e}"


if __name__ == "__main__":
    if len(sys.argv) > 1:
        tweet = " ".join(sys.argv[1:])
        result = generate_reply_for_tweet(tweet)
        # 保存到文件避免编码问题
        with open('reply_result.txt', 'w', encoding='utf-8') as f:
            f.write(result)
        print("Result saved to reply_result.txt")
    else:
        print("用法: python reply_tweet.py '推文内容'")
