#!/usr/bin/env python3
"""
继续发推 - 用于已登录后
"""
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# 复用已有的浏览器（通过 debugger 模式）或新建
chrome_options = Options()
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--window-size=1400,900")

print("[SuiSui] 连接浏览器...")
driver = webdriver.Chrome(options=chrome_options)
wait = WebDriverWait(driver, 15)

try:
    # 访问 Twitter（应该已登录）
    driver.get("https://twitter.com")
    time.sleep(3)
    
    print(f"当前URL: {driver.current_url}")
    
    # 检查是否已登录
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
        print("[SuiSui] 已登录，准备发推...")
    except:
        print("[X] 未检测到登录状态，请先登录")
        driver.quit()
        exit(1)
    
    # 发推
    tweet = "hello，疯狂星期四 - 来自碎碎"
    print(f"[SuiSui] 发推: {tweet}")
    
    compose_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
    compose_btn.click()
    time.sleep(2)
    
    text_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]')))
    text_input.send_keys(tweet)
    time.sleep(1)
    
    send_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="tweetButton"]')))
    send_btn.click()
    time.sleep(3)
    
    print("[OK] 发推成功！请在浏览器中查看")
    time.sleep(10)  # 保持10秒让你看到结果
    
except Exception as e:
    print(f"[X] 错误: {e}")
    
finally:
    driver.quit()
