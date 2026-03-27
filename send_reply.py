# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')

import os
os.chdir('C:/Users/GFish/.openclaw/workspace/projects/suisui')

from src.poster import TwitterPoster

# 创建poster（真实发送模式）
poster = TwitterPoster(
    api_key='ouLCO0ifFzNIY7xliHtsFw8uX',
    api_secret='J83pRNf35lqMqsKQjOM6y4PUw7S8DpYijP0qQWft7lEVCM4AWd',
    access_token='3151835746-Mrl4J18klUcUm7raVfm1unF5W0VuaLOtfuWvrpl',
    access_token_secret='CKin7bwg9CQloqZoEGIeZqKn5Hyqm4Ow88tEnzlxRW0e4',
    dry_run=False  # 真实发送
)

# 碎碎评论内容
reply_text = """马斯克"明年"承诺的兑现率≈2-5年弹性区间。但狗狗币登月是营销/payload问题而非技术挑战，成本<1000万美元。

更深层信号：马斯克选择性回应这条，说明他仍在运营DOGE作为商业生态叙事工具。登月大概率会发生，但"明年"听听就好。"""

print("正在发送回复...")
result = poster.post_reply(
    reply_text=reply_text,
    reply_to_tweet_id='2018605896188956992',
    reply_to_username='GFishVision'
)

print(f"状态: {'成功' if result.success else '失败'}")
print(f"消息: {result.message}")
if result.tweet_id:
    print(f"推文ID: {result.tweet_id}")
if result.url:
    print(f"链接: {result.url}")
