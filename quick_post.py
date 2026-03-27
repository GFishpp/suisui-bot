#!/usr/bin/env python3
"""
快速发推测试
"""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

options = Options()
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
options.add_argument('--window-size=1400,900')

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 20)

print('[SuiSui] 浏览器已启动')
print('[SuiSui] 正在访问 Twitter...')

driver.get('https://twitter.com')
time.sleep(3)

print(f'当前页面: {driver.current_url}')

# 检查登录状态
try:
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
    print('[OK] 已检测到登录状态！')
    logged_in = True
except Exception as e:
    print(f'[!] 未登录: {e}')
    logged_in = False

if logged_in:
    try:
        # 直接发推
        tweet = 'hello，疯狂星期四'
        print(f'准备发推: {tweet}')
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]').click()
        time.sleep(2)
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]').send_keys(tweet)
        time.sleep(1)
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="tweetButton"]').click()
        print('[OK] 已发送！')
        time.sleep(5)
    except Exception as e:
        print(f'[X] 发推失败: {e}')
else:
    print('[!] 请先手动登录，然后重新运行')
    time.sleep(10)
    
driver.quit()
