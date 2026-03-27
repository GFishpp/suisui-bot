#!/usr/bin/env python3
"""
使用本地 Chrome 用户数据 - 保留登录状态
"""
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# 使用你本地的 Chrome 用户数据
chrome_user_data = Path.home() / "AppData/Local/Google/Chrome/User Data"

options = Options()

# 关键：使用你本地的 Chrome 配置
options.add_argument(f"--user-data-dir={chrome_user_data}")
options.add_argument("--profile-directory=Default")

# 其他配置
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1400,900")

# 注意：使用本地数据时，必须先关闭所有 Chrome 窗口！

print("="*60)
print("[SuiSui] 使用本地 Chrome 登录状态发推")
print("="*60)
print()
print(f"Chrome 数据路径: {chrome_user_data}")
print()

if not chrome_user_data.exists():
    print("[X] 未找到 Chrome 数据路径")
    exit(1)

print("[SuiSui] 正在启动 Chrome...")
print("(会使用你已有的登录状态)")
print()

try:
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    wait = WebDriverWait(driver, 20)
    
    print("[SuiSui] 访问 Twitter...")
    driver.get("https://twitter.com")
    time.sleep(5)
    
    # 检查是否已登录
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
        print("[OK] 检测到已登录！")
        logged_in = True
    except:
        print("[X] 未登录，请在浏览器中登录后重试")
        logged_in = False
    
    if logged_in:
        # 发推
        tweet = "hello，疯狂星期四 - 来自碎碎"
        print(f"\n[SuiSui] 发推: {tweet}")
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]').click()
        time.sleep(2)
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]').send_keys(tweet)
        time.sleep(1)
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="tweetButton"]').click()
        time.sleep(3)
        
        print("[OK] 发推成功！")
        
        print("\n5秒后关闭...")
        time.sleep(5)
    
    driver.quit()
    
except Exception as e:
    print(f"\n[X] 错误: {e}")
    print("\n可能原因:")
    print("1. Chrome 正在运行 - 请先关闭所有 Chrome 窗口")
    print("2. ChromeDriver 版本不匹配")
    import traceback
    traceback.print_exc()
