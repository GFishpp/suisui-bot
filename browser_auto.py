#!/usr/bin/env python3
"""
碎碎浏览器自动化 - 无输入版本
启动后等待 30 秒让用户登录，然后自动继续
"""
import time
import json
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

COOKIE_FILE = Path("data/twitter_cookies.json")
COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)

class TwitterBot:
    def __init__(self):
        self.driver = None
        self.wait = None
        
    def start(self, headless=False):
        print("[SuiSui] 正在启动浏览器...")
        
        options = Options()
        if headless:
            options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1400,900")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.wait = WebDriverWait(self.driver, 20)
        
        # 隐藏 webdriver
        self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
        })
        
        print("[SuiSui] 浏览器启动成功")
        
    def stop(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
        print("[SuiSui] 浏览器已关闭")
        
    def is_logged_in(self):
        try:
            self.driver.find_element(By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')
            return True
        except:
            return False
            
    def login_and_post(self, tweet_text):
        """登录并发推"""
        # 访问 Twitter
        print("[SuiSui] 访问 Twitter...")
        self.driver.get("https://twitter.com")
        time.sleep(3)
        
        # 尝试 cookie 登录
        if COOKIE_FILE.exists():
            print("[SuiSui] 尝试使用已保存的 cookie...")
            try:
                with open(COOKIE_FILE, 'r') as f:
                    cookies = json.load(f)
                for cookie in cookies:
                    try:
                        cookie.pop('sameSite', None)
                        self.driver.add_cookie(cookie)
                    except:
                        pass
                self.driver.refresh()
                time.sleep(3)
            except Exception as e:
                print(f"[SuiSui] Cookie 加载失败: {e}")
        
        # 检查登录状态
        if self.is_logged_in():
            print("[SuiSui] 已登录！")
        else:
            print("[SuiSui] 需要登录")
            print("[SuiSui] 请在浏览器中完成 Twitter 登录")
            print("[SuiSui] 等待 30 秒...")
            
            # 等待用户登录
            for i in range(30, 0, -1):
                print(f"  还剩 {i} 秒...", end='\r')
                time.sleep(1)
                if self.is_logged_in():
                    print("\n[SuiSui] 检测到登录成功！")
                    break
            
            if not self.is_logged_in():
                print("\n[SuiSui] 登录超时，请重新运行")
                return False
        
        # 保存 cookie
        try:
            cookies = self.driver.get_cookies()
            with open(COOKIE_FILE, 'w') as f:
                json.dump(cookies, f, indent=2)
            print(f"[SuiSui] 已保存 {len(cookies)} 个 cookie")
        except Exception as e:
            print(f"[SuiSui] 保存 cookie 失败: {e}")
        
        # 发推
        print(f"[SuiSui] 准备发推: {tweet_text}")
        
        try:
            # 点击发推按钮
            compose_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]'))
            )
            compose_btn.click()
            time.sleep(2)
            
            # 输入内容
            text_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]'))
            )
            text_input.send_keys(tweet_text)
            time.sleep(1)
            
            # 发送
            send_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="tweetButton"]'))
            )
            send_btn.click()
            time.sleep(3)
            
            print("[SuiSui] 发推成功！")
            return True
            
        except Exception as e:
            print(f"[SuiSui] 发推失败: {e}")
            return False


def main():
    print("="*60)
    print("[SuiSui] 浏览器自动化 - 自动等待版本")
    print("="*60)
    
    bot = TwitterBot()
    
    try:
        bot.start(headless=False)
        
        tweet = "hello，疯狂星期四 - 来自碎碎"
        success = bot.login_and_post(tweet)
        
        if success:
            print("\n[OK] 完成！请在浏览器中查看推文")
            time.sleep(5)  # 保持几秒让你看到结果
        else:
            print("\n[X] 失败")
            
    except Exception as e:
        print(f"\n[X] 错误: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        bot.stop()


if __name__ == "__main__":
    main()
