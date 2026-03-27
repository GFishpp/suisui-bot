#!/usr/bin/env python3
"""
第二步：使用保存的 cookie 自动发推
"""
import time
import json
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

COOKIE_FILE = Path("data/twitter_cookies.json")

if not COOKIE_FILE.exists():
    print("[X] 未找到 cookie 文件，请先运行: python post_step1.py")
    exit(1)

options = Options()
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1400,900")
# 使用无头模式（不显示窗口）
options.add_argument("--headless")

print("=" * 60)
print("[SuiSui] 步骤 2/2: 自动发推")
print("=" * 60)

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 15)

try:
    # 先访问 Twitter 域名，才能添加 cookie
    driver.get("https://twitter.com")
    time.sleep(2)
    
    # 加载 cookie
    with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
        cookies = json.load(f)
    
    for cookie in cookies:
        try:
            # 删除可能导致问题的字段
            cookie.pop('sameSite', None)
            cookie.pop('secure', None)
            driver.add_cookie(cookie)
        except:
            pass
    
    print(f"[OK] 已加载 {len(cookies)} 个 cookie")
    
    # 刷新页面使用 cookie
    driver.refresh()
    time.sleep(3)
    
    # 检查登录状态
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
        print("[OK] 登录成功！")
    except:
        print("[X] Cookie 已过期，请重新运行 post_step1.py 登录")
        driver.quit()
        exit(1)
    
    # 发推
    tweet = "hello，疯狂星期四 - 来自碎碎"
    print(f"[SuiSui] 发推: {tweet}")
    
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
    
    print("[OK] 发推成功！")
    
except Exception as e:
    print(f"[X] 错误: {e}")
    
finally:
    driver.quit()
    print("[OK] 完成")
