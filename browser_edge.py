#!/usr/bin/env python3
"""
使用 Edge 浏览器发推
"""
import time
from selenium import webdriver
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager

print("="*60)
print("[SuiSui] 使用 Edge 浏览器发推")
print("="*60)

options = EdgeOptions()
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1400,900")

# 使用 Edge 用户数据（如果有登录的话）
# options.add_argument("--user-data-dir=C:/Users/你的用户名/AppData/Local/Microsoft/Edge/User Data")

try:
    print("[SuiSui] 正在启动 Edge...")
    service = EdgeService(EdgeChromiumDriverManager().install())
    driver = webdriver.Edge(service=service, options=options)
    wait = WebDriverWait(driver, 30)
    
    print("[SuiSui] 访问 Twitter...")
    driver.get("https://twitter.com")
    
    print("[SuiSui] 请在浏览器中登录 Twitter")
    print("等待 30 秒...")
    
    # 等待登录
    logged_in = False
    for i in range(30, 0, -1):
        try:
            driver.find_element(By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')
            print(f"\n[OK] 已登录！")
            logged_in = True
            break
        except:
            pass
        time.sleep(1)
    
    if not logged_in:
        print("\n[X] 登录超时")
        driver.quit()
        exit(1)
    
    # 发推
    tweet = "hello，疯狂星期四 - 来自碎碎"
    print(f"\n发推: {tweet}")
    
    driver.find_element(By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]').click()
    time.sleep(2)
    
    driver.find_element(By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]').send_keys(tweet)
    time.sleep(1)
    
    driver.find_element(By.CSS_SELECTOR, '[data-testid="tweetButton"]').click()
    time.sleep(3)
    
    print("[OK] 发推成功！")
    time.sleep(5)
    driver.quit()
    
except Exception as e:
    print(f"[X] 错误: {e}")
    import traceback
    traceback.print_exc()
