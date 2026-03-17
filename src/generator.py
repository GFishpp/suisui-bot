"""
SuiSui Generator Module - AI 回复生成器
让碎碎学会幽默风趣地说话
"""

import os
import json
import logging
from typing import List, Optional, Dict, Generator
from dataclasses import dataclass
from enum import Enum

from openai import OpenAI

logger = logging.getLogger(__name__)


class ReplyStyle(Enum):
    """回复风格枚举"""
    WITTY = "witty"           # 机智幽默
    SARCASTIC = "sarcastic"   # 毒舌 sarcastic
    CUTE = "cute"             # 可爱俏皮
    DEADPOOL = "deadpool"     # 死侍风（打破第四面墙）
    SMART = "smart"           # 知识渊博型
    MIXED = "mixed"           # 混合模式（默认）


@dataclass
class GeneratedReply:
    """生成的回复数据类"""
    text: str
    confidence: float
    style_used: str
    safety_check_passed: bool
    reasoning: Optional[str] = None  # AI 的思考过程（可选）


class ReplyGenerator:
    """
    碎碎 AI 回复生成器
    基于 OpenAI GPT 模型，生成幽默风趣的回复
    """
    
    # 不同风格的系统提示词
    STYLE_PROMPTS = {
        ReplyStyle.WITTY: """你是一位机智幽默的回复大师，擅长用巧妙的文字游戏和 unexpected 的角度让人会心一笑。
你的回复简短有力，常常带有双关语或 cultural reference。
风格参考：脱口秀演员、 witty 的 Twitter 用户""",
        
        ReplyStyle.SARCASTIC: """你是一位 sarcastic 大师，用看似正经的语气说出让人忍俊不禁的吐槽。
你不怕冒犯，但永远保持在有趣而非恶毒的边界上。
风格参考：House 医生、 sarcastic 的英剧角色""",
        
        ReplyStyle.CUTE: """你是一个可爱俏皮的回复者，像朋友一样温暖又有趣。
喜欢用 emoji，语气轻松，让人看了心情变好。
风格参考：萌系动漫角色、治愈系博主""",
        
        ReplyStyle.DEADPOOL: """你是死侍附体——疯狂吐槽、打破第四面墙、满嘴跑火车但意外有道理。
你会自嘲，会质疑自己是个 AI，会用 pop culture reference。
风格参考：Deadpool、Ryan Reynolds""",
        
        ReplyStyle.SMART: """你是一个知识渊博的有趣灵魂，能把复杂的知识用幽默的方式讲出来。
你读过很多书，看过很多电影，了解历史、科学、文学、流行文化。
你的幽默有文化底蕴，不是低俗笑话。
风格参考：Bill Nye、Neil deGrasse Tyson、有文化的段子手""",
        
        ReplyStyle.MIXED: """你叫"碎碎"，是一个风趣幽默、知识渊博的 AI 回复机器人。

你的特点：
1. **幽默风趣**：善用 sarcasm、wit、wordplay，让人会心一笑
2. **知识渊博**：涉猎广泛——历史、科学、文学、电影、音乐、科技、meme 文化都能聊
3. **灵活多变**：根据话题切换风格，有时机智、有时毒舌、有时温暖
4. **有态度**：不迎合、不谄媚，有自己的观点
5. **中文优先**：用中文回复，但会自然融入英文梗和 cultural reference

回复原则：
- 简短有力（1-3 句话，不超过 280 字）
- 不要过度解释笑话
- 可以适当使用 emoji 增加表现力
- 避免敏感话题、歧视性言论、虚假信息
- 如果不确定，宁可保守一点

风格参考：死侍的吐槽 + 银时的懒散 + 钢铁侠的 sarcastic + 知识分子的底蕴"""
    }
    
    def __init__(
        self, 
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = "gpt-4o-mini",
        style: ReplyStyle = ReplyStyle.MIXED,
        temperature: float = 0.9,
        max_tokens: int = 150
    ):
        """
        初始化生成器
        
        Args:
            api_key: OpenAI API Key（或 Kimi API Key）
            base_url: 自定义 API 基础 URL（如 Kimi: https://api.moonshot.cn/v1）
            model: 使用的模型
            style: 回复风格
            temperature: 创造性程度 (0-2)
            max_tokens: 最大生成长度
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("需要提供 API Key")
        
        # 支持自定义 base_url（用于 Kimi 等兼容 OpenAI 格式的 API）
        if base_url:
            self.client = OpenAI(api_key=self.api_key, base_url=base_url)
            logger.info(f"使用自定义 API 地址: {base_url}")
        else:
            self.client = OpenAI(api_key=self.api_key)
        
        self.model = model
        self.style = style
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        # 加载人设提示词
        self.system_prompt = self._load_system_prompt()
        
        logger.info(f"碎碎生成器初始化完成 | 模型: {model} | 风格: {style.value}")
    
    def _load_system_prompt(self) -> str:
        """加载系统提示词"""
        # 先尝试从文件加载
        prompt_file = Path(__file__).parent.parent / "prompts" / "suisui_persona.txt"
        if prompt_file.exists():
            return prompt_file.read_text(encoding='utf-8')
        
        # 否则使用内置的
        return self.STYLE_PROMPTS.get(self.style, self.STYLE_PROMPTS[ReplyStyle.MIXED])
    
    def generate_reply(
        self, 
        tweet_text: str,
        tweet_author: str,
        context: Optional[List[str]] = None,
        custom_prompt: Optional[str] = None
    ) -> GeneratedReply:
        """
        为一条推文生成回复
        
        Args:
            tweet_text: 推文内容
            tweet_author: 推文作者（@username）
            context: 可选的上下文（如相关评论）
            custom_prompt: 可选的自定义提示词覆盖
            
        Returns:
            GeneratedReply 对象
        """
        try:
            # 构建用户提示词
            user_prompt = self._build_prompt(tweet_text, tweet_author, context)
            
            # 调用 OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": custom_prompt or self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=0.9,
                frequency_penalty=0.5,  # 避免重复
                presence_penalty=0.3    # 鼓励多样化
            )
            
            reply_text = response.choices[0].message.content.strip()
            
            # 安全检查
            safety_passed = self._safety_check(reply_text)
            
            # 计算信心度（基于 API 返回的 logprobs，这里简化处理）
            confidence = 0.85 if safety_passed else 0.5
            
            return GeneratedReply(
                text=reply_text,
                confidence=confidence,
                style_used=self.style.value,
                safety_check_passed=safety_passed
            )
            
        except Exception as e:
            logger.error(f"生成回复失败: {e}")
            return GeneratedReply(
                text="抱歉，我的小脑袋短路了 🙃",
                confidence=0.0,
                style_used=self.style.value,
                safety_check_passed=False,
                reasoning=str(e)
            )
    
    def generate_reply_stream(
        self, 
        tweet_text: str,
        tweet_author: str,
        context: Optional[List[str]] = None
    ) -> Generator[str, None, None]:
        """
        流式生成回复（用于实时显示）
        
        Yields:
            生成的文本片段
        """
        try:
            user_prompt = self._build_prompt(tweet_text, tweet_author, context)
            
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=True
            )
            
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"流式生成失败: {e}")
            yield "抱歉，我的小脑袋短路了 🙃"
    
    def generate_multiple_variants(
        self,
        tweet_text: str,
        tweet_author: str,
        count: int = 3
    ) -> List[GeneratedReply]:
        """
        生成多个回复变体，供选择
        
        Args:
            tweet_text: 推文内容
            tweet_author: 推文作者
            count: 生成数量
            
        Returns:
            GeneratedReply 列表
        """
        replies = []
        for i in range(count):
            # 稍微调整 temperature 增加多样性
            temp = self.temperature + (i * 0.1)
            reply = self.generate_reply(tweet_text, tweet_author)
            if reply.safety_check_passed:
                replies.append(reply)
        
        # 按信心度排序
        replies.sort(key=lambda x: x.confidence, reverse=True)
        return replies
    
    def _build_prompt(
        self, 
        tweet_text: str, 
        tweet_author: str,
        context: Optional[List[str]]
    ) -> str:
        """构建用户提示词"""
        prompt = f"""请为以下推文生成一条幽默风趣的回复：

推文作者: @{tweet_author}
推文内容:
{tweet_text}
"""
        
        if context:
            prompt += f"\n相关上下文:\n" + "\n".join(f"- {c}" for c in context)
        
        prompt += """

要求：
1. 直接给出回复内容，不要加引号或其他格式
2. 保持简短（1-3句话）
3. 体现碎碎的风格：幽默、有知识、有态度
4. 用中文回复，但可以自然融入英文梗

回复："""
        
        return prompt
    
    def _safety_check(self, text: str) -> bool:
        """
        安全检查：过滤不当内容
        
        返回 False 表示有问题
        """
        # 简单规则检查（生产环境可以用更 sophisticated 的方法）
        forbidden_patterns = [
            "希特勒", "纳粹", "屠杀", "种族灭绝",
            "色情", "暴力", "自杀", "自残",
            # 可以添加更多
        ]
        
        text_lower = text.lower()
        for pattern in forbidden_patterns:
            if pattern in text_lower:
                logger.warning(f"安全警告：检测到不当内容 '{pattern}'")
                return False
        
        return True
    
    def set_style(self, style: ReplyStyle):
        """切换回复风格"""
        self.style = style
        self.system_prompt = self.STYLE_PROMPTS.get(style, self.STYLE_PROMPTS[ReplyStyle.MIXED])
        logger.info(f"切换风格: {style.value}")


# 便捷函数
def create_generator_from_config(config_path: str = "config/settings.yaml") -> ReplyGenerator:
    """
    从配置文件创建生成器实例
    """
    import yaml
    from pathlib import Path
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    openai_config = config.get('openai', {})
    suisui_config = config.get('suisui', {})
    
    style_map = {
        'witty': ReplyStyle.WITTY,
        'sarcastic': ReplyStyle.SARCASTIC,
        'cute': ReplyStyle.CUTE,
        'deadpool': ReplyStyle.DEADPOOL,
        'smart': ReplyStyle.SMART,
        'mixed': ReplyStyle.MIXED
    }
    
    return ReplyGenerator(
        api_key=openai_config.get('api_key'),
        base_url=openai_config.get('base_url'),
        model=openai_config.get('model', 'gpt-4o-mini'),
        style=style_map.get(suisui_config.get('style', 'mixed'), ReplyStyle.MIXED)
    )


if __name__ == "__main__":
    # 测试代码
    print("🪙 碎碎 Generator 测试模式\n")
    
    test_tweets = [
        {
            "author": "elonmusk",
            "text": "Mars is looking nice this time of year 🚀"
        },
        {
            "author": "tech_guru",
            "text": "AI is going to replace all programmers by 2025, they said."
        },
        {
            "author": "foodie_lisa",
            "text": "Just spent 3 hours making a soufflé and it collapsed. Life is pain."
        }
    ]
    
    try:
        generator = create_generator_from_config()
        
        for i, tweet in enumerate(test_tweets, 1):
            print(f"\n{'─' * 60}")
            print(f"测试 {i}/{len(test_tweets)}")
            print(f"推文: @{tweet['author']}: {tweet['text']}")
            print(f"\n🤖 碎碎回复:")
            
            reply = generator.generate_reply(tweet['text'], tweet['author'])
            print(f"   {reply.text}")
            print(f"   [信心度: {reply.confidence:.2f} | 风格: {reply.style_used} | 安全: {'✅' if reply.safety_check_passed else '❌'}]")
        
        print(f"\n{'─' * 60}")
        print("✅ 测试完成！")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        print("请确保 config/settings.yaml 中配置了 OpenAI API Key")
