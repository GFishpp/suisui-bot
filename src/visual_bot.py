#!/usr/bin/env python3
"""
SuiSui Twitter 可视化浏览器自动化
在窗口中展示完整工作流程
"""
import json
import time
from pathlib import Path
from typing import Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Cookie 存储路径
COOKIE_FILE = Path("data/twitter_cookies.json")
COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)


class SuiSuiVisualizerBot:
    """
    碎碎可视化机器人 - 在浏览器中展示工作流程
    """
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None
        self.wait = None
        
    def start(self):
        """启动浏览器并展示启动画面"""
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1400,900")
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)
        
        # 显示启动画面
        self._show_startup_screen()
        print("[SuiSui] 浏览器启动成功")
        
    def _show_startup_screen(self):
        """显示碎碎启动画面"""
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    margin: 0;
                    padding: 0;
                    height: 100vh;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    color: white;
                }
                .container {
                    text-align: center;
                }
                .logo {
                    font-size: 80px;
                    margin-bottom: 20px;
                    animation: bounce 1s ease infinite;
                }
                h1 {
                    font-size: 48px;
                    margin: 0 0 10px 0;
                }
                .subtitle {
                    font-size: 20px;
                    opacity: 0.9;
                    margin-bottom: 30px;
                }
                .status {
                    background: rgba(255,255,255,0.2);
                    padding: 15px 30px;
                    border-radius: 30px;
                    font-size: 16px;
                    display: inline-block;
                }
                .workflow {
                    margin-top: 40px;
                    display: flex;
                    justify-content: center;
                    gap: 20px;
                }
                .step {
                    background: rgba(255,255,255,0.15);
                    padding: 15px 25px;
                    border-radius: 10px;
                    font-size: 14px;
                    opacity: 0.5;
                    transition: all 0.3s;
                }
                .step.active {
                    opacity: 1;
                    background: rgba(255,255,255,0.3);
                    transform: scale(1.05);
                }
                @keyframes bounce {
                    0%, 100% { transform: translateY(0); }
                    50% { transform: translateY(-10px); }
                }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="logo">🪙</div>
                <h1>SuiSui 碎碎</h1>
                <p class="subtitle">AI 自动热评机器人</p>
                <div class="status">正在初始化...</div>
                <div class="workflow">
                    <div class="step" id="step1">1. 抓取推文</div>
                    <div class="step" id="step2">2. AI 生成回复</div>
                    <div class="step" id="step3">3. 发布到 Twitter</div>
                </div>
            </div>
        </body>
        </html>
        """
        
        # 保存临时 HTML
        temp_html = Path("data/startup.html")
        temp_html.parent.mkdir(parents=True, exist_ok=True)
        temp_html.write_text(html_content, encoding='utf-8')
        
        self.driver.get(f"file:///{temp_html.absolute()}")
        time.sleep(2)
        
    def _update_status(self, message: str, active_step: int = 0):
        """更新状态显示"""
        try:
            # 更新状态文字
            script = f"document.querySelector('.status').textContent = '{message}';"
            self.driver.execute_script(script)
            
            # 激活对应步骤
            for i in range(1, 4):
                step_script = f"""
                    var step = document.getElementById('step{i}');
                    if ({i} === {active_step}) {{
                        step.classList.add('active');
                    }} else {{
                        step.classList.remove('active');
                    }}
                """
                self.driver.execute_script(step_script)
        except:
            pass
            
    def stop(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
        print("[SuiSui] 浏览器已关闭")
            
    def _load_cookies(self):
        """加载保存的 cookie"""
        if COOKIE_FILE.exists():
            try:
                with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                for cookie in cookies:
                    try:
                        self.driver.add_cookie(cookie)
                    except:
                        pass
                print(f"[SuiSui] 已加载 {len(cookies)} 个 cookie")
                return True
            except Exception as e:
                print(f"[SuiSui] 加载 cookie 失败: {e}")
        return False
                
    def _save_cookies(self):
        """保存 cookie"""
        try:
            cookies = self.driver.get_cookies()
            with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, indent=2)
            print(f"[SuiSui] 已保存 {len(cookies)} 个 cookie")
        except Exception as e:
            print(f"[SuiSui] 保存 cookie 失败: {e}")
            
    def login(self) -> bool:
        """登录 Twitter - 可视化版本"""
        self._update_status("正在连接 Twitter...", 0)
        
        self.driver.get("https://twitter.com")
        time.sleep(3)
        
        # 尝试加载 cookie
        if self._load_cookies():
            self.driver.refresh()
            time.sleep(3)
        
        # 检查是否已登录
        if self._is_logged_in():
            self._update_status("已登录！准备开始工作", 0)
            print("[SuiSui] 已登录（使用 cookie）")
            time.sleep(2)
            return True
            
        self._update_status("需要登录 Twitter", 0)
        return self._manual_login()
            
    def _is_logged_in(self) -> bool:
        """检查是否已登录"""
        try:
            self.driver.find_element(By.CSS_SELECTOR, '[data-testid="AppTabBar_Home_Link"]')
            return True
        except NoSuchElementException:
            return "login" not in self.driver.current_url
            
    def _manual_login(self) -> bool:
        """手动登录 - 可视化提示"""
        print("=" * 60)
        print("[SuiSui] 请在浏览器中完成 Twitter 登录")
        print("[SuiSui] 登录成功后，按回车继续...")
        print("=" * 60)
        
        input()
        
        if self._is_logged_in():
            self._save_cookies()
            self._update_status("登录成功！", 0)
            print("[SuiSui] 登录成功！Cookie 已保存")
            time.sleep(2)
            return True
        else:
            self._update_status("登录失败，请重试", 0)
            print("[SuiSui] 登录似乎未成功，请重试")
            return False
    
    def show_workflow_step(self, step_number: int, title: str, details: str):
        """展示工作流程步骤"""
        self._update_status(f"步骤 {step_number}: {title}", step_number)
        print(f"\n[SuiSui] 步骤 {step_number}: {title}")
        print(f"  {details}")
        time.sleep(1)
            
    def fetch_tweets_visual(self, keyword: str = "AI"):
        """可视化抓取推文"""
        self.show_workflow_step(1, "抓取热门推文", f"搜索关键词: {keyword}")
        
        # 访问搜索页面
        self.driver.get(f"https://twitter.com/search?q={keyword}&src=typed_query&f=live")
        time.sleep(3)
        
        # 显示抓取结果
        try:
            tweets = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="tweet"]')
            count = len(tweets)
            self._update_status(f"已抓取 {count} 条推文", 1)
            print(f"  成功抓取 {count} 条推文")
            time.sleep(2)
            return count
        except:
            self._update_status("抓取完成", 1)
            return 0
    
    def generate_reply_visual(self, tweet_text: str = "示例推文") -> str:
        """可视化生成回复"""
        self.show_workflow_step(2, "AI 生成回复", "正在思考幽默回复...")
        
        # 模拟 AI 思考过程
        thoughts = [
            "分析推文内容...",
            "寻找幽默角度...", 
            "生成 witty 回复...",
            "优化表达方式..."
        ]
        
        for thought in thoughts:
            self._update_status(f"AI 思考中: {thought}", 2)
            print(f"  {thought}")
            time.sleep(0.8)
        
        # 生成示例回复
        reply = f"哈哈，这太有意思了！让我想到一句话：生活就像代码，总有 bug 但还在跑 😄 #{int(time.time())}"
        
        self._update_status(f"回复生成完成: {reply[:30]}...", 2)
        print(f"  生成回复: {reply}")
        time.sleep(2)
        
        return reply
            
    def post_tweet_visual(self, text: str) -> bool:
        """可视化发推"""
        self.show_workflow_step(3, "发布到 Twitter", f"内容: {text[:40]}...")
        
        try:
            # 打开发推框
            compose_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="SideNav_NewTweet_Button"]'))
            )
            compose_btn.click()
            time.sleep(1)
            
            self._update_status("正在输入推文内容...", 3)
            
            # 输入内容
            text_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="tweetTextarea_0"]'))
            )
            text_input.send_keys(text)
            time.sleep(1)
            
            self._update_status("准备发送...", 3)
            
            # 发送
            send_btn = self.wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, '[data-testid="tweetButton"]'))
            )
            send_btn.click()
            time.sleep(3)
            
            self._update_status("发推成功！✓", 3)
            print("  发推成功！")
            time.sleep(2)
            return True
            
        except Exception as e:
            self._update_status(f"发推失败: {e}", 3)
            print(f"  发推失败: {e}")
            return False
    
    def show_completion(self, success: bool = True):
        """显示完成画面"""
        status = "任务完成！" if success else "任务失败"
        self._update_status(status, 0)
        
        # 显示完成动画
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: linear-gradient(135deg, {'#667eea 0%, #764ba2 100%' if success else '#ff6b6b 0%, #ee5a6f 100%'});
                    margin: 0;
                    padding: 0;
                    height: 100vh;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    color: white;
                    text-align: center;
                }}
                .container {{
                    animation: fadeIn 1s ease;
                }}
                .icon {{
                    font-size: 100px;
                    margin-bottom: 20px;
                }}
                h1 {{
                    font-size: 48px;
                    margin: 0 0 20px 0;
                }}
                p {{
                    font-size: 20px;
                    opacity: 0.9;
                }}
                @keyframes fadeIn {{
                    from {{ opacity: 0; transform: translateY(20px); }}
                    to {{ opacity: 1; transform: translateY(0); }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="icon">{'✅' if success else '❌'}</div>
                <h1>{'SuiSui 完成！' if success else '出了点问题'}</h1>
                <p>{'推文已成功发布' if success else '请检查网络或登录状态'}</p>
            </div>
        </body>
        </html>
        """
        
        temp_html = Path("data/complete.html")
        temp_html.write_text(html_content, encoding='utf-8')
        self.driver.get(f"file:///{temp_html.absolute()}")
        time.sleep(3)


def run_visual_workflow(tweet_text: str = None, headless: bool = False) -> bool:
    """运行可视化工作流程"""
    if tweet_text is None:
        tweet_text = f"hello，疯狂星期四 - 来自碎碎 #{int(time.time())}"
    
    print("=" * 60)
    print("[SuiSui] 启动可视化工作流程")
    print("=" * 60)
    
    bot = SuiSuiVisualizerBot(headless=headless)
    bot.start()
    
    try:
        # 步骤 0: 登录
        if not bot.login():
            bot.show_completion(success=False)
            return False
        
        # 步骤 1: 抓取推文（可视化）
        bot.fetch_tweets_visual("疯狂星期四")
        
        # 步骤 2: 生成回复（可视化）
        reply = bot.generate_reply_visual("今天疯狂星期四")
        
        # 步骤 3: 发推（可视化）
        success = bot.post_tweet_visual(tweet_text)
        
        # 完成
        bot.show_completion(success=success)
        
        return success
        
    finally:
        time.sleep(3)
        bot.stop()
        print("=" * 60)
        print("[SuiSui] 工作流程结束")


if __name__ == "__main__":
    import sys
    
    tweet = sys.argv[1] if len(sys.argv) > 1 else None
    success = run_visual_workflow(tweet, headless=False)
    sys.exit(0 if success else 1)
