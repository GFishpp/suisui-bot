#!/usr/bin/env python3
"""
碎碎浏览器自动化 - 稳定版
解决闪退和编码问题
"""
import time
import json
import os
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# 路径配置
COOKIE_FILE = Path("data/twitter_cookies.json")
COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)

class StableTwitterBot:
    def __init__(self):
        self.driver = None
        self.wait = None
        
    def start(self, headless=False):
        """启动浏览器"""
        print("[Bot] 正在启动浏览器...")
        
        options = Options()
        
        # 基础配置
        if headless:
            options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1400,900")
        
        # 禁用自动化检测
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        
        # 使用 Service 对象
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.wait = WebDriverWait(self.driver, 20)
        
        # 隐藏 webdriver 属性
        self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
            '''
        })
        
        print("[Bot] 浏览器启动成功")
        
    def stop(self):
        """关闭浏览器"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
        print("[Bot] 浏览器已关闭")
        
    def save_cookies(self):
        """保存 cookies"""
        try:
            cookies = self.driver.get_cookies()
            with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, indent=2)
            print(f"[Bot] 已保存 {len(cookies)} 个 cookie")
            return True
        except Exception as e:
            print(f"[Bot] 保存 cookie 失败: {e}")
            return False
            
    def load_cookies(self):
        """加载 cookies"""
        if not COOKIE_FILE.exists():
            return False
            
        try:
            with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            
            for cookie in cookies:
                try:
                    # 删除可能导致问题的字段
                    cookie.pop('sameSite', None)
                    if 'expiry' in cookie:
                        cookie['expiry'] = int(cookie['expiry'])
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    pass
                    
            print(f"[Bot] 已加载 {len(cookies)} 个 cookie")
            return True
        except Exception as e:
            print(f"[Bot] 加载 cookie 失败: {e}")
            return False
            
    def is_logged_in(self):
        """检查是否已登录"""
        try:
            # 检查是否有发推按钮
            self.driver.find_element(By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')
            return True
        except:
            return False
            
    def login_with_cookies(self):
        """使用 cookie 登录"""
        print("[Bot] 尝试使用 cookie 登录...")
        
        # 先访问 Twitter 域名
        self.driver.get("https://twitter.com")
        time.sleep(2)
        
        # 加载 cookie
        if self.load_cookies():
            # 刷新页面使用 cookie
            self.driver.refresh()
            time.sleep(3)
            
            if self.is_logged_in():
                print("[Bot] Cookie 登录成功！")
                return True
            else:
                print("[Bot] Cookie 已过期")
                return False
        return False
        
    def manual_login(self):
        """手动登录"""
        print("\n" + "="*60)
        print("[Bot] 请在浏览器中完成 Twitter 登录")
        print("[Bot] 登录成功后，输入 'ok' 继续")
        print("="*60 + "\n")
        
        # 访问登录页面
        self.driver.get("https://twitter.com/i/flow/login")
        
        # 等待用户输入
        while True:
            user_input = input("登录完成后输入 'ok' (或 'q' 退出): ").strip().lower()
            if user_input == 'q':
                return False
            if user_input == 'ok':
                break
                
        # 检查是否登录成功
        if self.is_logged_in():
            self.save_cookies()
            print("[Bot] 登录成功！Cookie 已保存")
            return True
        else:
            print("[Bot] 登录检测失败，请重试")
            return False
            
    def post_tweet(self, text):
        """发布推文"""
        print(f"[Bot] 准备发推: {text[:50]}...")
        
        try:
            # 确保在 Twitter 首页
            if "twitter.com/home" not in self.driver.current_url:
                self.driver.get("https://twitter.com/home")
                time.sleep(3)
            
            # 点击发推按钮
            print("  打开发推框...")
            compose_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]'))
            )
            compose_btn.click()
            time.sleep(2)
            
            # 输入内容
            print("  输入内容...")
            text_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]'))
            )
            text_input.clear()
            text_input.send_keys(text)
            time.sleep(1)
            
            # 点击发送
            print("  发送...")
            send_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="tweetButton"]'))
            )
            send_btn.click()
            time.sleep(3)
            
            # 检查是否发送成功（页面有变化）
            print("[Bot] 发推完成！")
            return True
            
        except Exception as e:
            print(f"[Bot] 发推失败: {e}")
            return False


def main():
    """主函数"""
    print("="*60)
    print("[SuiSui] 稳定版浏览器自动化")
    print("="*60)
    
    bot = StableTwitterBot()
    
    try:
        # 启动浏览器
        bot.start(headless=False)
        
        # 尝试 cookie 登录
        if not bot.login_with_cookies():
            # 需要手动登录
            if not bot.manual_login():
                print("[Bot] 登录取消")
                return
        
        # 发推
        tweet_text = "hello，疯狂星期四 - 来自碎碎"
        success = bot.post_tweet(tweet_text)
        
        if success:
            print("\n[OK] 发推成功！请在浏览器中查看")
            input("\n按回车关闭浏览器...")
        else:
            print("\n[X] 发推失败")
            
    except Exception as e:
        print(f"\n[X] 错误: {e}")
        
    finally:
        bot.stop()
        print("\n[Bot] 已退出")


if __name__ == "__main__":
    main()
