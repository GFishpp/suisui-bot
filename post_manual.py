#!/usr/bin/env python3
"""
手动登录后发推
"""
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

chrome_options = Options()
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--window-size=1400,900")

driver = webdriver.Chrome(options=chrome_options)
wait = WebDriverWait(driver, 30)

print("=" * 60)
print("[SuiSui] Twitter 发推工具")
print("=" * 60)
print()
print("1. 浏览器已打开")
print("2. 请在浏览器中完成 Twitter 登录")
print("3. 登录后回到这里按回车继续...")
print()

driver.get("https://twitter.com")

input("按回车继续...")

try:
    print("\n检查登录状态...")
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
    print("[OK] 已登录！")
    
    # 发推
    tweet = "hello，疯狂星期四 - 来自碎碎"
    print(f"\n准备发推: {tweet}")
    
    print("  打开发推框...")
    compose_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
    compose_btn.click()
    time.sleep(2)
    
    print("  输入内容...")
    text_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]')))
    text_input.send_keys(tweet)
    time.sleep(1)
    
    print("  发送...")
    send_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="tweetButton"]')))
    send_btn.click()
    time.sleep(3)
    
    print("\n[OK] 发推成功！请在浏览器中确认")
    print("10秒后自动关闭...")
    time.sleep(10)
    
except Exception as e:
    print(f"\n[X] 错误: {e}")
    print(f"当前页面: {driver.current_url}")
    print("按回车关闭...")
    input()
    
finally:
    driver.quit()
