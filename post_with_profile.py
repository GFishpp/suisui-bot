#!/usr/bin/env python3
"""
使用用户已有的 Chrome 登录状态发推
"""
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os

options = Options()

# 使用用户已有的 Chrome 配置
# 这样会自动带登录状态
chrome_user_data = os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\User Data')

if os.path.exists(chrome_user_data):
    print(f'[SuiSui] 找到 Chrome 配置: {chrome_user_data}')
    options.add_argument(f'--user-data-dir={chrome_user_data}')
    # 使用默认 profile
    options.add_argument('--profile-directory=Default')
else:
    print('[!] 未找到 Chrome 配置，将使用新浏览器')

options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
options.add_argument('--window-size=1400,900')
# 避免"正受到自动测试软件控制"提示
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

try:
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 20)

    print('[SuiSui] 浏览器已启动（使用你的登录状态）')
    print('[SuiSui] 正在访问 Twitter...')

    driver.get('https://twitter.com')
    time.sleep(5)

    print(f'当前页面: {driver.current_url}')

    # 检查登录状态
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]')))
        print('[OK] 已登录！')
        logged_in = True
    except Exception as e:
        print(f'[!] 未检测到登录: {e}')
        logged_in = False

    if logged_in:
        # 发推
        tweet = 'hello，疯狂星期四'
        print(f'准备发推: {tweet}')
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]').click()
        time.sleep(2)
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]').send_keys(tweet)
        time.sleep(1)
        
        driver.find_element(By.CSS_SELECTOR, '[data-testid="tweetButton"]').click()
        print('[OK] 已发送！')
        time.sleep(5)
    else:
        print('[!] 请在浏览器中登录后重新运行')
        time.sleep(10)
        
    driver.quit()
    
except Exception as e:
    print(f'[X] 错误: {e}')
    print('[提示] 如果 Chrome 正在运行，请先关闭 Chrome 再运行此脚本')
