#!/usr/bin/env python3
"""
直接发推 - 假设已登录
"""
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def post_tweet_direct(text: str) -> bool:
    """直接发推（假设已登录）"""
    print("[SuiSui] 启动浏览器...")
    
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1400,900")
    # chrome_options.add_argument("--headless")  # 有界面模式
    
    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 15)
    
    try:
        print("[SuiSui] 访问 Twitter...")
        driver.get("https://twitter.com")
        time.sleep(5)
        
        print("[SuiSui] 等待页面加载...")
        print(f"当前URL: {driver.current_url}")
        
        # 检查是否已登录
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
            print("[SuiSui] 检测到已登录！")
        except:
            print("[SuiSui] 可能未登录，请手动登录后按回车...")
            input()
        
        print(f"[SuiSui] 准备发推: {text}")
        
        # 点击发推按钮
        print("  打开发推框...")
        compose_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
        compose_btn.click()
        time.sleep(2)
        
        # 输入内容
        print("  输入推文内容...")
        text_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]')))
        text_input.send_keys(text)
        time.sleep(1)
        
        # 点击发送
        print("  点击发送...")
        send_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="tweetButton"]')))
        send_btn.click()
        time.sleep(3)
        
        print("[OK] 发推成功！")
        return True
        
    except Exception as e:
        print(f"[X] 发推失败: {e}")
        print(f"当前URL: {driver.current_url}")
        return False
        
    finally:
        print("[SuiSui] 保持浏览器打开，请查看结果")
        print("按回车关闭浏览器...")
        input()
        driver.quit()

if __name__ == "__main__":
    tweet = "hello，疯狂星期四 - 来自碎碎"
    print("=" * 60)
    print("[SuiSui] 直接发推")
    print("=" * 60)
    post_tweet_direct(tweet)
