#!/usr/bin/env python3
"""
碎碎 (SuiSui) - 主入口
X 自动热评机器人
"""

import sys
import argparse
import time
from pathlib import Path
from typing import Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.fetcher import create_fetcher_from_config, Tweet
from src.generator import create_generator_from_config, GeneratedReply
from src.poster import create_poster_from_config, PostResult
from src.reply_monitor import create_monitor_from_config


def run_bot(
    fetch_count: int = 5,
    min_engagement: int = 100,
    auto_post: bool = False,
    dry_run: bool = True
):
    """
    运行碎碎机器人完整流程
    
    流程: 抓取热门推文 → 生成回复 → (可选) 自动发布
    
    Args:
        fetch_count: 抓取推文数量
        min_engagement: 最小互动数门槛
        auto_post: 是否自动发布（否则询问确认）
        dry_run: True 为模拟模式（安全），False 为真实发布
    """
    print("🪙 碎碎启动！")
    print("=" * 60)
    
    try:
        # 初始化各模块
        print("📡 正在初始化...")
        fetcher = create_fetcher_from_config()
        generator = create_generator_from_config()
        poster = create_poster_from_config()
        
        # 强制安全模式
        if dry_run:
            poster.enable_dry_run()
            print("🔮 模拟模式已启用（不会真的发推）")
        else:
            poster.enable_live_mode()
            print("⚠️  真实发布模式！推文将被发送！")
        
        # 测试连接
        print("\n🔌 测试连接...")
        if not fetcher.test_connection():
            print("❌ 抓取 API 连接失败")
            return
        print("✅ 抓取 API 连接正常")
        
        # 抓取热门推文
        print(f"\n📊 抓取 {fetch_count} 条热门推文...")
        tweets = fetcher.get_trending_tweets(
            count=fetch_count,
            min_engagement=min_engagement
        )
        
        if not tweets:
            print("❌ 没有抓取到符合条件的推文")
            return
        
        print(f"✅ 抓到 {len(tweets)} 条推文\n")
        
        # 处理每条推文
        results = []
        for i, tweet in enumerate(tweets, 1):
            print(f"\n{'─' * 60}")
            print(f"📝 [{i}/{len(tweets)}] 处理推文")
            print(f"   作者: @{tweet.author}")
            print(f"   内容: {tweet.text[:120]}{'...' if len(tweet.text) > 120 else ''}")
            print(f"   互动: 👍{tweet.like_count} 🔁{tweet.retweet_count} 💬{tweet.reply_count}")
            
            # 生成回复
            print("\n   🤖 生成回复中...")
            reply = generator.generate_reply(
                tweet_text=tweet.text,
                tweet_author=tweet.author
            )
            
            if not reply.safety_check_passed:
                print(f"   ⚠️  安全检查未通过，跳过")
                continue
            
            print(f"   💬 {reply.text}")
            print(f"   📊 信心度: {reply.confidence:.2f}")
            
            # 发布回复
            should_post = auto_post
            if not auto_post:
                confirm = input("\n   是否发布? [y/N/q]: ").lower().strip()
                if confirm == 'q':
                    print("   👋 用户退出")
                    break
                should_post = confirm == 'y'
            
            if should_post:
                post_result = poster.post_reply(
                    reply_text=reply.text,
                    reply_to_tweet_id=tweet.id,
                    reply_to_username=tweet.author
                )
                
                if post_result.success:
                    print(f"   ✅ 发布成功: {post_result.url or post_result.tweet_id}")
                else:
                    print(f"   ❌ 发布失败: {post_result.message}")
                
                results.append({
                    'tweet': tweet,
                    'reply': reply,
                    'post': post_result
                })
                
                # 避免触发限流
                if i < len(tweets):
                    time.sleep(2)
            else:
                print("   ⏭️  跳过发布")
        
        # 汇总
        print(f"\n{'=' * 60}")
        print("📋 运行汇总")
        print(f"   抓取推文: {len(tweets)}")
        print(f"   成功生成: {len([r for r in results if r['reply'].safety_check_passed])}")
        print(f"   尝试发布: {len(results)}")
        print(f"   发布成功: {len([r for r in results if r['post'].success])}")
        print(f"   模式: {'模拟' if dry_run else '真实'}")
        print("=" * 60)
        
    except FileNotFoundError as e:
        print(f"❌ 配置文件错误: {e}")
        print("请复制: cp config/settings.example.yaml config/settings.yaml")
        print("然后填入你的 API 密钥")
    except Exception as e:
        print(f"❌ 运行错误: {e}")
        import traceback
        traceback.print_exc()


def test_fetch():
    """测试抓取功能"""
    print("🪙 碎碎 Fetcher 测试\n")
    
    try:
        fetcher = create_fetcher_from_config()
        
        if fetcher.test_connection():
            print("\n📊 抓取热门推文...")
            tweets = fetcher.get_trending_tweets(count=5, min_engagement=50)
            
            print(f"\n✅ 抓到 {len(tweets)} 条热门推文：\n")
            for i, tweet in enumerate(tweets, 1):
                print(f"{'─' * 60}")
                print(f"{i}. @{tweet.author} | 互动: 👍{tweet.like_count} 🔁{tweet.retweet_count}")
                print(f"   {tweet.text[:150]}{'...' if len(tweet.text) > 150 else ''}")
                print(f"   {tweet.url}")
            print(f"{'─' * 60}")
        else:
            print("❌ API 连接失败，请检查 config/settings.yaml")
            
    except FileNotFoundError:
        print("❌ 配置文件不存在")
        print("请复制: cp config/settings.example.yaml config/settings.yaml")
        print("然后填入你的 RapidAPI Key")
    except Exception as e:
        print(f"❌ 错误: {e}")


def test_generate():
    """测试回复生成功能"""
    print("SuiSui Generator Test\n")
    
    test_tweets = [
        {
            "author": "elonmusk",
            "text": "Mars is looking nice this time of year"
        },
        {
            "author": "tech_guru",
            "text": "AI is going to replace all programmers by 2025, they said."
        },
        {
            "author": "foodie_lisa",
            "text": "Just spent 3 hours making a souffle and it collapsed. Life is pain."
        },
        {
            "author": "history_buff",
            "text": "Reading about the Roman Empire again. The parallels to modern politics are uncanny."
        }
    ]
    
    try:
        generator = create_generator_from_config()
        
        for i, tweet in enumerate(test_tweets, 1):
            print(f"\n{'─' * 60}")
            print(f"Test {i}/{len(test_tweets)}")
            print(f"Tweet: @{tweet['author']}")
            print(f"   {tweet['text']}")
            print(f"\nSuiSui Reply:")
            
            reply = generator.generate_reply(tweet['text'], tweet['author'])
            print(f"   [Text] {reply.text}")
            print(f"   [Score: {reply.confidence:.2f} | Style: {reply.style_used} | Safe: {'OK' if reply.safety_check_passed else 'FAIL'}]")
        
        print("-" * 60)
        print("Generator Test Complete!")
        
    except Exception as e:
        print(f"[Error] {e}")
        print("请确保 config/settings.yaml 中配置了 OpenAI API Key")


def test_poster():
    """测试发布功能（模拟模式）"""
    print("[SuiSui] Poster Test\n")
    
    # 创建强制模拟模式的 poster
    poster = create_poster_from_config()
    poster.enable_dry_run()
    
    test_cases = [
        {
            "text": "这真是个有趣的观点！让我想到《银河系漫游指南》里的那句话：不要恐慌 🚀",
            "reply_to_id": "1234567890",
            "reply_to_user": "elonmusk"
        },
        {
            "text": "哈哈哈哈太真实了，我也经历过同样的事，程序员的生活就是不断 debug 😂",
            "reply_to_id": "9876543210",
            "reply_to_user": "tech_guru"
        }
    ]
    
    print("[Simulate] 模拟发布测试（不会真实发推）:\n")
    
    for i, test in enumerate(test_cases, 1):
        print(f"测试 {i}/{len(test_cases)}")
        print("-" * 60)
        
        result = poster.post_reply(
            reply_text=test["text"],
            reply_to_tweet_id=test["reply_to_id"],
            reply_to_username=test["reply_to_user"]
        )
        
        print(f"结果: {'[OK] 成功' if result.success else '[X] 失败'}")
        print(f"说明: {result.message}")
        print(f"推文 ID: {result.tweet_id}")
        if result.url:
            print(f"链接: {result.url}")
        print()
    
    print("=" * 60)
    print("[Done] Poster 测试完成！")


def test_full():
    """测试完整流程：抓取 + 生成回复 + 模拟发布"""
    print("[SuiSui] 完整流程测试\n")
    
    try:
        # 抓取
        print("[Step 1] 抓取热门推文...")
        fetcher = create_fetcher_from_config()
        
        if not fetcher.test_connection():
            print("[X] API 连接失败，终止测试")
            return
        
        tweets = fetcher.get_trending_tweets(count=3, min_engagement=100)
        print(f"[OK] 抓到 {len(tweets)} 条推文\n")
        
        # 生成回复
        print("[Step 2] AI 生成回复...")
        generator = create_generator_from_config()
        
        # 模拟发布
        print("[Step 3] 模拟发布...")
        poster = create_poster_from_config()
        poster.enable_dry_run()
        
        for i, tweet in enumerate(tweets, 1):
            print(f"\n{'─' * 60}")
            print(f"推文 {i}: @{tweet.author}")
            print(f"内容: {tweet.text[:100]}{'...' if len(tweet.text) > 100 else ''}")
            print(f"互动: [点赞]{tweet.like_count} [转发]{tweet.retweet_count}")
            
            reply = generator.generate_reply(tweet.text, tweet.author)
            print(f"\n[回复] 生成回复: {reply.text}")
            
            post_result = poster.post_reply(
                reply_text=reply.text,
                reply_to_tweet_id=tweet.id,
                reply_to_username=tweet.author
            )
            print(f"[发布] 结果: {post_result.message}")
        
        print(f"\n{'─' * 60}")
        print("[OK] 完整流程测试完成！")
        
    except Exception as e:
        print(f"[X] 错误: {e}")


def monitor_replies(dry_run: bool = True, tweet_count: int = 5, loop: bool = False, interval: int = 300):
    """
    监听自己推文的评论并自动回复
    
    Args:
        dry_run: True 为模拟模式
        tweet_count: 检查最近几条推文
        loop: 是否循环运行
        interval: 循环间隔（秒）
    """
    print("🔍 碎碎回复监听器")
    print("=" * 60)
    
    try:
        # 初始化
        monitor = create_monitor_from_config()
        generator = create_generator_from_config()
        
        # 覆盖 dry_run 设置
        monitor.dry_run = dry_run
        
        if dry_run:
            print("🔮 模拟模式（不会真实发送回复）")
        else:
            print("⚠️  真实模式！回复将被真实发送！")
        
        if loop:
            monitor.run_loop(generator, interval_seconds=interval, tweet_count=tweet_count)
        else:
            monitor.run_once(generator, tweet_count=tweet_count)
    
    except FileNotFoundError as e:
        print(f"❌ 配置文件错误: {e}")
    except Exception as e:
        print(f"❌ 运行错误: {e}")
        import traceback
        traceback.print_exc()


def main():
    parser = argparse.ArgumentParser(
        description='碎碎 - X 自动热评机器人 + 评论自动回复',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py test-fetch        # 测试抓取
  python main.py test-generate     # 测试回复生成
  python main.py test-poster       # 测试发布（模拟）
  python main.py test-full         # 测试完整流程
  python main.py run               # 运行热评（模拟模式）
  python main.py run --live        # 运行热评（真实发布）
  python main.py monitor           # 监听评论并回复（模拟模式）
  python main.py monitor --live    # 监听评论并回复（真实发布）
  python main.py monitor --loop    # 循环监听（每5分钟检查一次）
        """
    )
    parser.add_argument(
        'command',
        choices=['test-fetch', 'test-generate', 'test-poster', 'test-full', 'run', 'monitor'],
        help='命令'
    )
    parser.add_argument(
        '--live',
        action='store_true',
        help='启用真实发布模式（默认模拟）'
    )
    parser.add_argument(
        '--auto',
        action='store_true',
        help='自动发布，不询问确认（仅 run 命令有效）'
    )
    parser.add_argument(
        '--count',
        type=int,
        default=5,
        help='推文数量（默认: 5）'
    )
    parser.add_argument(
        '--loop',
        action='store_true',
        help='循环监听模式（仅 monitor 命令有效）'
    )
    parser.add_argument(
        '--interval',
        type=int,
        default=300,
        help='循环间隔秒数（默认: 300 = 5分钟）'
    )
    
    args = parser.parse_args()
    
    if args.command == 'test-fetch':
        test_fetch()
    elif args.command == 'test-generate':
        test_generate()
    elif args.command == 'test-poster':
        test_poster()
    elif args.command == 'test-full':
        test_full()
    elif args.command == 'run':
        run_bot(
            fetch_count=args.count,
            auto_post=args.auto,
            dry_run=not args.live
        )
    elif args.command == 'monitor':
        monitor_replies(
            dry_run=not args.live,
            tweet_count=args.count,
            loop=args.loop,
            interval=args.interval
        )


if __name__ == "__main__":
    main()
