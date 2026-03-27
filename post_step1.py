#!/usr/bin/env python3
"""
第一步：打开浏览器访问 Twitter，让你手动登录
"""
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import json
from pathlib import Path

# 存储路径
COOKIE_FILE = Path("data/twitter_cookies.json")
COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)

options = Options()
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1400,900")
# 禁用自动化提示
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option('useAutomationExtension', False)

print("=" * 60)
print("[SuiSui] 步骤 1/2: 打开浏览器")
print("=" * 60)
print()
print("请完成以下操作：")
print("1. 在打开的浏览器中登录 Twitter")
print("2. 登录成功后，关闭浏览器")
print("3. 然后运行: python post_step2.py")
print()

driver = webdriver.Chrome(options=options)

# 访问 Twitter
driver.get("https://twitter.com")

print("[OK] 浏览器已打开，请登录 Twitter...")
print("(登录完成后关闭浏览器，然后运行 post_step2.py)")

# 等待浏览器关闭（用户手动关闭）
try:
    while True:
        try:
            # 检查浏览器是否还在
            driver.current_url
            time.sleep(1)
        except:
            break
except KeyboardInterrupt:
    pass

# 尝试保存 cookie
try:
    cookies = driver.get_cookies()
    with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cookies, f, indent=2)
    print(f"[OK] 已保存 {len(cookies)} 个 cookie")
except Exception as e:
    print(f"[!] 保存 cookie 失败: {e}")

driver.quit()
print("[OK] 步骤 1 完成")
