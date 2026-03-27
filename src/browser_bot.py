#!/usr/bin/env python3
"""
SuiSui Twitter 浏览器自动化模块 (Selenium 版本)
"""
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Cookie 存储路径
COOKIE_FILE = Path("data/twitter_cookies.json")
COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)


class TwitterBrowserBot:
    """
    Twitter 浏览器自动化机器人（Selenium 版本）
    """
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None
        
    def start(self):
        """启动浏览器"""
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1280,800")
        
        self.driver = webdriver.Chrome(options=chrome_options)
        print("[Browser] 浏览器启动成功")
        
    def stop(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
        print("[Browser] 浏览器已关闭")
            
    def _load_cookies(self):
        """加载保存的 cookie"""
        if COOKIE_FILE.exists():
            try:
                with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                for cookie in cookies:
                    try:
                        self.driver.add_cookie(cookie)
                    except:
                        pass
                print(f"[Browser] 已加载 {len(cookies)} 个 cookie")
            except Exception as e:
                print(f"[Browser] 加载 cookie 失败: {e}")
                
    def _save_cookies(self):
        """保存 cookie"""
        try:
            cookies = self.driver.get_cookies()
            with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, indent=2)
            print(f"[Browser] 已保存 {len(cookies)} 个 cookie")
        except Exception as e:
            print(f"[Browser] 保存 cookie 失败: {e}")
            
    def login(self) -> bool:
        """登录 Twitter"""
        print("[Browser] 访问 Twitter...")
        self.driver.get("https://twitter.com")
        time.sleep(3)
        
        # 尝试加载 cookie
        self._load_cookies()
        self.driver.refresh()
        time.sleep(3)
        
        # 检查是否已登录
        if self._is_logged_in():
            print("[Browser] 已登录（使用 cookie）")
            return True
            
        print("[Browser] 需要登录")
        return self._manual_login()
            
    def _is_logged_in(self) -> bool:
        """检查是否已登录"""
        try:
            # 查找 Home 按钮
            self.driver.find_element(By.CSS_SELECTOR, '[data-testid="AppTabBar_Home_Link"]')
            return True
        except NoSuchElementException:
            # 检查 URL
            return "login" not in self.driver.current_url and "i/flow/login" not in self.driver.current_url
            
    def _manual_login(self) -> bool:
        """手动登录"""
        print("=" * 60)
        print("[Browser] 请在浏览器中完成 Twitter 登录")
        print("[Browser] 登录成功后，按回车继续...")
        print("=" * 60)
        
        input()
        
        if self._is_logged_in():
            self._save_cookies()
            print("[Browser] 登录成功！Cookie 已保存")
            return True
        else:
            print("[Browser] 登录似乎未成功，请重试")
            return False
            
    def post_tweet(self, text: str) -> bool:
        """发布独立推文"""
        print(f"[Browser] 准备发推: {text[:50]}...")
        
        try:
            # 打开发推框
            compose_btn = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]'))
            )
            compose_btn.click()
            time.sleep(1)
            
            # 输入内容
            text_input = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]'))
            )
            text_input.send_keys(text)
            time.sleep(0.5)
            
            # 发送
            send_btn = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="tweetButton"]'))
            )
            send_btn.click()
            time.sleep(3)
            
            print("[Browser] 发推成功！")
            return True
            
        except Exception as e:
            print(f"[Browser] 发推失败: {e}")
            return False


def quick_post_tweet(text: str, headless: bool = False) -> bool:
    """快速发推（便捷函数）"""
    bot = TwitterBrowserBot(headless=headless)
    bot.start()
    
    try:
        if bot.login():
            success = bot.post_tweet(text)
            return success
        return False
    finally:
        bot.stop()


# ==================== 测试 ====================

if __name__ == "__main__":
    print("=" * 60)
    print("[SuiSui] Twitter 浏览器自动化测试 (Selenium)")
    print("=" * 60)
    
    tweet_text = "hello，疯狂星期四 - 来自碎碎浏览器自动化 🪙"
    success = quick_post_tweet(tweet_text, headless=False)
    
    print("=" * 60)
    if success:
        print("[OK] 发推成功！")
    else:
        print("[X] 发推失败")
