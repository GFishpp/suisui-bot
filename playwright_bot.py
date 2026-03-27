#!/usr/bin/env python3
"""
碎碎 Twitter 自动化 - Playwright 版本
比 Selenium 更稳定的新一代浏览器自动化
"""
import asyncio
from playwright.async_api import async_playwright
from pathlib import Path
import json

COOKIE_FILE = Path("data/twitter_cookies_playwright.json")
COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)

async def save_cookies(context):
    """保存 cookies"""
    cookies = await context.cookies()
    with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cookies, f, indent=2)
    print(f"[SuiSui] 已保存 {len(cookies)} 个 cookie")

async def load_cookies(context):
    """加载 cookies"""
    if not COOKIE_FILE.exists():
        return False
    
    try:
        with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
            cookies = json.load(f)
        await context.add_cookies(cookies)
        print(f"[SuiSui] 已加载 {len(cookies)} 个 cookie")
        return True
    except Exception as e:
        print(f"[SuiSui] 加载 cookie 失败: {e}")
        return False

async def post_tweet():
    """发推主函数"""
    print("=" * 60)
    print("[SuiSui] Playwright 自动化发推")
    print("=" * 60)
    
    async with async_playwright() as p:
        # 启动浏览器（有界面模式）
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={'width': 1400, 'height': 900})
        
        # 尝试加载 cookie
        await load_cookies(context)
        
        page = await context.new_page()
        
        print("[SuiSui] 访问 Twitter...")
        await page.goto("https://twitter.com")
        await page.wait_for_timeout(3000)
        
        # 检查登录状态
        try:
            await page.wait_for_selector('[data-testid="SideNav_NewTweet_Button"]', timeout=5000)
            print("[SuiSui] 已登录！")
            logged_in = True
        except:
            print("[SuiSui] 需要登录")
            logged_in = False
        
        if not logged_in:
            print("\n" + "=" * 60)
            print("[SuiSui] 请在浏览器中完成 Twitter 登录")
            print("[SuiSui] 登录后等待 5 秒自动继续...")
            print("=" * 60 + "\n")
            
            # 等待用户登录（5秒检查一次，最多等60秒）
            for i in range(12):
                await page.wait_for_timeout(5000)
                try:
                    await page.wait_for_selector('[data-testid="SideNav_NewTweet_Button"]', timeout=2000)
                    print("[SuiSui] 检测到登录成功！")
                    logged_in = True
                    break
                except:
                    print(f"  等待登录... ({i+1}/12)")
            
            if not logged_in:
                print("[SuiSui] 登录超时")
                await browser.close()
                return False
        
        # 保存 cookie
        await save_cookies(context)
        
        # 发推
        tweet_text = "hello，疯狂星期四 - 来自碎碎"
        print(f"\n[SuiSui] 发推: {tweet_text}")
        
        try:
            print("  打开发推框...")
            await page.click('[data-testid="SideNav_NewTweet_Button"]')
            await page.wait_for_timeout(2000)
            
            print("  输入内容...")
            await page.fill('[data-testid="tweetTextarea_0"]', tweet_text)
            await page.wait_for_timeout(1000)
            
            print("  发送...")
            await page.click('[data-testid="tweetButton"]')
            await page.wait_for_timeout(3000)
            
            print("[SuiSui] 发推成功！")
            
            # 保持几秒让你看到结果
            await page.wait_for_timeout(5000)
            
            await browser.close()
            return True
            
        except Exception as e:
            print(f"[SuiSui] 发推失败: {e}")
            await browser.close()
            return False

if __name__ == "__main__":
    success = asyncio.run(post_tweet())
    if success:
        print("\n[OK] 完成！")
    else:
        print("\n[X] 失败")
