#!/usr/bin/env python3
"""
发送独立推文 - 疯狂星期四
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.poster import create_poster_from_config

def send_tweet(text: str):
    """发送独立推文"""
    print(f"[SuiSui] 准备发送推文: {text}")
    print("-" * 60)
    
    # 创建 poster（使用配置文件中的设置）
    poster = create_poster_from_config("config/settings.yaml")
    
    # 检查当前模式
    if poster.dry_run:
        print("[!] 当前是模拟模式 (dry_run=true)，不会真实发送")
        print("[!] 要真实发送，请修改 config/settings.yaml 中的 dry_run: false")
        print()
    
    # 发送推文
    result = poster.post_standalone_tweet(text)
    
    print(f"结果: {'[OK] 成功' if result.success else '[X] 失败'}")
    print(f"状态: {result.status.value}")
    print(f"说明: {result.message}")
    if result.tweet_id:
        print(f"推文ID: {result.tweet_id}")
    if result.url:
        print(f"链接: {result.url}")
    
    return result.success

if __name__ == "__main__":
    tweet_text = "hello，疯狂星期四"
    success = send_tweet(tweet_text)
    sys.exit(0 if success else 1)
