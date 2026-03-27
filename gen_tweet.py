import yaml
from openai import OpenAI
from pathlib import Path

with open('config/settings.yaml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)

openai_config = config.get('openai', {})
client = OpenAI(
    api_key=openai_config.get('api_key'),
    base_url=openai_config.get('base_url', 'https://api.moonshot.cn/v1')
)

prompt = """你是一个风趣幽默的 Twitter 用户。

请围绕以下主题，生成一条风趣、幽默、有梗的推文（中文）：
主题: 疯狂星期四，我要吃烤翅

要求:
1. 风格: witty（机智幽默）
2. 可以玩梗、吐槽、或者有趣的观察
3. 可以适当使用 emoji
4. 长度适合 Twitter（不超过 280 字符）
5. 不要加任何标签

直接输出推文内容，不要解释。"""

response = client.chat.completions.create(
    model=openai_config.get('model', 'moonshot-v1-8k'),
    messages=[
        {'role': 'system', 'content': '你是一个风趣幽默的 Twitter 用户，擅长吐槽和玩梗。'},
        {'role': 'user', 'content': prompt}
    ],
    temperature=0.8,
    max_tokens=150
)

tweet = response.choices[0].message.content.strip()

# 保存到文件
Path('tweet_output.txt').write_text(tweet, encoding='utf-8')
print('Tweet generated and saved to tweet_output.txt')
