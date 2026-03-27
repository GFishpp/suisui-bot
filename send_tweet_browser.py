#!/usr/bin/env python3
"""
用浏览器自动化发送推文
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.browser_bot import quick_post_tweet

def main():
    tweet_text = "hello，疯狂星期四 - 来自碎碎"
    
    print("[SuiSui] 浏览器自动化发推")
    print(f"内容: {tweet_text}")
    print("-" * 60)
    
    # 使用有界面模式（方便第一次登录）
    success = quick_post_tweet(tweet_text, headless=False)
    
    if success:
        print("\n[OK] 发推成功！")
    else:
        print("\n[X] 发推失败")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
