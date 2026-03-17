# 碎碎 (SuiSui) - X 自动热评机器人

## 项目简介
一个能自动找到 X (Twitter) 上热门帖子，并生成风趣幽默回复的机器人。

## 名字由来
- **碎碎** = 碎碎念，话痨但可爱
- 风格：风趣幽默、略带毒舌但讨喜

## 当前状态
🚧 MVP 开发中...

## 技术栈
- Python 3.10+
- RapidAPI (X API 替代方案，用于抓取)
- OpenAI / **Kimi K2.5** / 兼容 OpenAI 格式的 API (AI 回复生成)
- Twitter API v2 (用于发布回复)

## 项目结构
```
suisui/
├── README.md                    # 项目说明
├── requirements.txt             # Python 依赖
├── main.py                      # 主入口
├── config/
│   └── settings.example.yaml    # 配置模板
├── prompts/
│   └── suisui_persona.txt       # 碎碎人设提示词 ✅
└── src/
    ├── __init__.py
    ├── fetcher.py               # 抓取热门帖子 ✅
    ├── generator.py             # AI 生成回复 ✅
    ├── poster.py                # 自动发布 ✅
    ├── mock_twitter.py          # 本地 Mock Twitter API ✅
    └── analyzer.py              # 热度分析筛选
```

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置 API Keys
```bash
cp config/settings.example.yaml config/settings.yaml
# 编辑 config/settings.yaml，填入：
# - RapidAPI Key (X 数据源，用于抓取)
# - OpenAI API Key 或 Kimi API Key (AI 回复生成)
# - Twitter API 凭证 (用于发布回复，可选)
```

#### AI 模型选择

支持任何兼容 OpenAI API 格式的服务：

**OpenAI:**
```yaml
openai:
  api_key: "sk-your-openai-key"
  model: "gpt-4o-mini"
```

**Kimi K2.5 (月之暗面) - 推荐中文场景:**
```yaml
openai:
  api_key: "sk-your-kimi-key"           # 从 https://platform.moonshot.cn/ 获取
  model: "kimi-k2.5"                     # 或 "kimi-latest"
  base_url: "https://api.moonshot.cn/v1"
```

### 3. 测试运行

**测试抓取模块：**
```bash
python main.py test-fetch
```

**测试 AI 回复生成：**
```bash
python main.py test-generate
```

**测试发布模块（模拟模式）：**
```bash
python main.py test-poster
```

**测试完整流程（模拟模式）：**
```bash
python main.py test-full
```

**运行（模拟模式，安全）：**
```bash
python main.py run
```

**运行（真实发布）：**
```bash
# ⚠️ 确保 Twitter API 已配置，且 dry_run: false
python main.py run --live
```

## 碎碎的人设

碎碎是一个**风趣幽默、知识渊博**的 AI 回复机器人：

- 🎭 **风格**：机智幽默 + 知识分子的底蕴
- 🧠 **知识面**：历史、科学、文学、电影、音乐、科技、meme 文化
- 🌏 **语言**：中文为主，自然融入英文梗和 cultural reference
- 💬 **特点**：简短有力（≤280字）、有态度、不迎合

可以在 `prompts/suisui_persona.txt` 中自定义碎碎的性格！

## 模块说明

| 模块 | 状态 | 功能 |
|------|------|------|
| fetcher.py | ✅ 完成 | 抓取 X 热门帖子，支持热度筛选 |
| generator.py | ✅ 完成 | AI 生成幽默回复，多种风格可选 |
| poster.py | ✅ 完成 | 自动发布回复到 X |
| mock_twitter.py | ✅ 完成 | 本地 Mock Twitter API，无需真实账号 |
| analyzer.py | 🚧 待开发 | 热度分析和帖子筛选优化 |

## 三种发布模式

碎碎支持三种运行模式，适应不同开发阶段：

### 模式 1: Mock API 模式（推荐开发和测试）

**无需 Twitter 开发者账号**，本地模拟完整的 Twitter API 行为。

**特性：**
- ✅ 模拟限流（每月/每分钟限额）
- ✅ 模拟网络延迟
- ✅ 生成模拟互动数据（点赞、转发、评论）
- ✅ 数据持久化到本地 JSON
- ✅ 零成本、零风险

**启用方式：**
```yaml
# config/settings.yaml
twitter:
  use_mock: true
  mock_monthly_limit: 100
```

### 模式 2: Dry Run 模式（模拟打印）

只打印推文内容，不实际发布。用于验证配置和查看回复效果。

**启用方式：**
```yaml
# config/settings.yaml
twitter:
  dry_run: true
  use_mock: false
```

### 模式 3: 真实发布（生产环境）

⚠️ **谨慎使用！** 推文将被真实发送到 X。

**启用方式：**
```yaml
# config/settings.yaml
twitter:
  dry_run: false
  use_mock: false
  # 必须配置有效凭证
  api_key: "your_api_key"
  api_secret: "your_api_secret"
  access_token: "your_access_token"
  access_token_secret: "your_access_token_secret"
```

## Mock API 详解

`mock_twitter.py` 提供了一个功能完整的本地 Twitter API 模拟器。

### 使用示例

```python
from src.mock_twitter import MockTwitterAPI

# 创建 Mock API 实例
api = MockTwitterAPI(
    storage_path="data/mock_tweets.json",
    monthly_limit=100,
    per_minute_limit=5,
    simulate_delay=True
)

# 发布推文
try:
    result = api.post_tweet(
        text="@elonmusk 这真是个有趣的观点！🚀",
        reply_to_tweet_id="1234567890",
        reply_to_username="elonmusk"
    )
    print(f"发布成功: {result['data']['id']}")
    print(f"模拟互动: {result['meta']['interactions']}")
except MockRateLimit as e:
    print(f"触发限流: {e.message}")

# 查看限流状态
status = api.get_rate_limit_status()
print(f"剩余额度: {status['monthly']['remaining']}/{status['monthly']['limit']}")
```

### 存储格式

Mock API 会将推文持久化到 JSON 文件：

```json
{
  "tweets": [
    {
      "id": "mock_1710651234567_1234",
      "text": "@elonmusk 这真是个有趣的观点！🚀",
      "author_id": "mock_user_001",
      "author_name": "suisui_bot",
      "created_at": "2024-03-17T10:00:00",
      "reply_to_tweet_id": "1234567890",
      "reply_to_username": "elonmusk",
      "like_count": 23,
      "retweet_count": 5,
      "reply_count": 2
    }
  ],
  "last_updated": "2024-03-17T10:00:00"
}
```

---
_创建者: 索尔 + 金币诈骗犯 🪙_
