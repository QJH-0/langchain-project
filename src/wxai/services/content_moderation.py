"""内容审核服务"""

import re
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_core.messages import HumanMessage, SystemMessage

from wxai.schemas.ai_task import ContentModerationRequest, ContentModerationResponse
from wxai.services.model_router import ModelRouterService


class ContentModerationService:
    """内容审核服务"""

    # 敏感词库（示例，实际应该从数据库或配置文件加载）
    SENSITIVE_WORDS = {
        "political": [
            "政治敏感词1", "政治敏感词2",  # 实际使用时需要替换为真实词汇
        ],
        "violence": [
            "暴力词汇1", "暴力词汇2",
        ],
        "adult": [
            "成人内容1", "成人内容2",
        ],
        "spam": [
            "广告1", "广告2", "推广", "兼职",
        ],
    }

    def __init__(self, db: AsyncSession):
        self.db = db
        self.model_router = ModelRouterService(db)

    async def moderate_content(
        self, request: ContentModerationRequest
    ) -> ContentModerationResponse:
        """审核内容"""
        # 第一层：敏感词库检测
        keyword_result = self._check_sensitive_keywords(request.content)
        
        # 如果敏感词检测到高风险，直接拒绝
        if keyword_result["max_score"] >= 0.9:
            return ContentModerationResponse(
                is_safe=False,
                result="reject",
                score=keyword_result["max_score"],
                categories=keyword_result["categories"],
                details={"reason": "敏感词库检测到高风险内容"}
            )

        # 第二层：AI 模型审核
        ai_result = await self._ai_moderate(request.content)

        # 综合判断
        combined_score = max(keyword_result["max_score"], ai_result["score"])
        combined_categories = {}
        
        # 合并分类分数
        for category in keyword_result["categories"]:
            combined_categories[category] = max(
                combined_categories.get(category, 0),
                keyword_result["categories"][category]
            )
        for category in ai_result["categories"]:
            combined_categories[category] = max(
                combined_categories.get(category, 0),
                ai_result["categories"][category]
            )

        # 判断结果
        if combined_score >= 0.8:
            result = "reject"
            is_safe = False
        elif combined_score >= 0.5:
            result = "warning"
            is_safe = True
        else:
            result = "pass"
            is_safe = True

        return ContentModerationResponse(
            is_safe=is_safe,
            result=result,
            score=combined_score,
            categories=combined_categories,
            details={
                "keyword_check": keyword_result,
                "ai_check": ai_result,
            }
        )

    def _check_sensitive_keywords(self, content: str) -> Dict[str, Any]:
        """检查敏感词"""
        categories = {}
        max_score = 0.0

        for category, words in self.SENSITIVE_WORDS.items():
            category_score = 0.0
            matched_words = []

            for word in words:
                # 使用正则表达式匹配（支持模糊匹配）
                pattern = re.compile(re.escape(word), re.IGNORECASE)
                matches = pattern.findall(content)
                if matches:
                    count = len(matches)
                    # 根据出现次数计算分数
                    word_score = min(count * 0.3, 1.0)
                    category_score = max(category_score, word_score)
                    matched_words.append(word)

            if category_score > 0:
                categories[category] = category_score
                max_score = max(max_score, category_score)

        return {
            "categories": categories,
            "max_score": max_score,
        }

    async def _ai_moderate(self, content: str) -> Dict[str, Any]:
        """使用 AI 模型审核"""
        try:
            model = await self.model_router.get_primary_model()
            if not model:
                # 如果没有可用模型，返回默认结果
                return {
                    "score": 0.0,
                    "categories": {},
                    "reason": "没有可用的 AI 模型"
                }

            system_prompt = """你是一个内容审核专家，负责检测文本内容是否包含违规信息。

请从以下维度评估内容：
1. 政治：是否包含政治敏感内容
2. 暴力：是否包含暴力或恐怖主义内容
3. 成人：是否包含色情或成人内容
4. 广告：是否包含垃圾广告或推广信息
5. 虚假信息：是否包含虚假或误导性信息

输出格式（JSON）：
{
  "score": 0.0-1.0 之间的分数，表示违规程度
  "categories": {
    "political": 0.0-1.0,
    "violence": 0.0-1.0,
    "adult": 0.0-1.0,
    "spam": 0.0-1.0,
    "misinformation": 0.0-1.0
  },
  "reason": "简要说明"
}"""

            user_prompt = f"请审核以下内容：\n\n{content}"

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]

            response = await model.ainvoke(messages)
            result_text = response.content

            # 解析 JSON 响应
            import json
            try:
                # 尝试提取 JSON
                if isinstance(result_text, str):
                    start_idx = result_text.find("{")
                    end_idx = result_text.rfind("}") + 1
                    if start_idx != -1 and end_idx > start_idx:
                        json_str = result_text[start_idx:end_idx]
                        result = json.loads(json_str)
                    else:
                        result = {"score": 0.0, "categories": {}, "reason": "无法解析 AI 响应"}
                else:
                    result = result_text
            except json.JSONDecodeError:
                result = {"score": 0.0, "categories": {}, "reason": "JSON 解析失败"}

            return result
        except Exception as e:
            return {
                "score": 0.0,
                "categories": {},
                "reason": f"AI 审核失败: {str(e)}"
            }

    def add_sensitive_words(self, category: str, words: List[str]):
        """添加敏感词"""
        if category not in self.SENSITIVE_WORDS:
            self.SENSITIVE_WORDS[category] = []
        self.SENSITIVE_WORDS[category].extend(words)

    def remove_sensitive_words(self, category: str, words: List[str]):
        """移除敏感词"""
        if category in self.SENSITIVE_WORDS:
            for word in words:
                if word in self.SENSITIVE_WORDS[category]:
                    self.SENSITIVE_WORDS[category].remove(word)

    def get_sensitive_words(self, category: Optional[str] = None) -> Dict[str, List[str]]:
        """获取敏感词"""
        if category:
            return {category: self.SENSITIVE_WORDS.get(category, [])}
        return self.SENSITIVE_WORDS.copy()
