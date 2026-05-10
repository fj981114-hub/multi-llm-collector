"""
裁判仲裁模块 - 对多模型回答进行最终仲裁
支持单裁判模式（推荐）和多裁判加权模式
"""
from typing import Dict, List, Optional
from dataclasses import dataclass
import json

from config.config import referee_prompt_template


@dataclass
class ModelAnswer:
    """模型回答记录"""
    model_name: str
    content: str
    is_valid: bool
    error_msg: str = ""
    raw_response: Optional[Dict] = None


@dataclass
class RefereeResult:
    """仲裁结果"""
    user_error_detected: bool
    user_error_description: str
    conflict_summary: str
    model_scores: Dict[str, float]  # model_name -> score 0-10
    model_evaluations: Dict[str, str]  # model_name -> evaluation text
    final_conclusion: str
    conflict_point: str  # 冲突点的核心原因
    error_correction: str  # 错误纠正说明


class Referee:
    """
    裁判模块
    使用专门的裁判提示词，让大模型作为权威仲裁者
    """

    def __init__(self, referee_api, participate_prompt_template: str):
        self.referee_api = referee_api  # 裁判模型的API实例
        self.participate_prompt_template = participate_prompt_template

    def arbitrate(
        self,
        user_question: str,
        model_answers: List[ModelAnswer],
        supplement: str = "",
        conflict_info: str = "",
        error_info: str = ""
    ) -> RefereeResult:
        """
        执行仲裁

        参数:
            user_question: 用户原始问题
            model_answers: 各模型的回答列表
            supplement: 用户的补充说明
            conflict_info: 冲突检测信息
            error_info: 错误检测信息
        """
        # 构建模型回答文本
        answers_text = ""
        for ans in model_answers:
            if ans.is_valid:
                answers_text += f"\n【{ans.model_name}】:\n{ans.content}\n"
            else:
                answers_text += f"\n【{ans.model_name}】: <未响应，错误: {ans.error_msg}>\n"

        # 构建裁判提示词
        prompt = referee_prompt_template.format(
            user_question=user_question,
            supplement=supplement or "无",
            model_answers=answers_text
        )

        # 调用裁判模型
        # 注入冲突检测和错误检测的先验信息，帮助裁判更好地判断
        if conflict_info:
            prompt += f"\n\n[冲突检测参考]: {conflict_info}"
        if error_info:
            prompt += f"\n\n[错误检测参考]: {error_info}"

        response = self.referee_api.get_response(
            user_message=prompt,
            system_prompt="你是一个严谨、客观的AI裁判。你的任务是给出公正、权威的仲裁结论。"
        )

        if not response["success"]:
            return RefereeResult(
                user_error_detected=False,
                user_error_description="",
                conflict_summary=conflict_info or "未检测到冲突",
                model_scores={},
                model_evaluations={},
                final_conclusion=f"裁判模型调用失败: {response['error']}",
                conflict_point="",
                error_correction=""
            )

        content = response["content"]

        # 解析裁判结果（简化版：直接返回原始内容）
        # 实际生产中可用结构化输出（JSON模式）获取更精确的解析
        return self._parse_referee_response(content, model_answers, conflict_info, error_info)

    def _parse_referee_response(
        self,
        content: str,
        model_answers: List[ModelAnswer],
        conflict_info: str,
        error_info: str
    ) -> RefereeResult:
        """
        解析裁判模型的原始输出
        简化实现：直接返回原始内容 + 尝试提取关键信息
        """
        # 尝试提取可信度评分（查找 "- 模型名：[分数]" 模式）
        import re
        scores = {}
        evaluations = {}

        score_pattern = re.compile(r'[◆●]\s*([^\s：]+)[:：]?\s*(\d+(?:\.\d+)?)\s*[-–]\s*(.+)')
        for match in score_pattern.finditer(content):
            model_name = match.group(1).strip()
            try:
                score = float(match.group(2))
                evaluation = match.group(3).strip()
                scores[model_name] = score
                evaluations[model_name] = evaluation
            except ValueError:
                pass

        # 检测用户错误（查找"用户错误前提"相关表述）
        user_error_detected = "用户错误前提" in content or "错误前提" in content

        # 简化提取最终结论（取最后一个"统一仲裁结论"后的内容）
        final_conclusion = ""
        if "【统一仲裁结论】" in content:
            final_conclusion = content.split("【统一仲裁结论】")[-1].strip()
        elif "仲裁结论" in content:
            parts = content.split("仲裁结论")
            if len(parts) > 1:
                final_conclusion = parts[-1].strip()[:500]
        else:
            final_conclusion = content[:500]

        return RefereeResult(
            user_error_detected=user_error_detected,
            user_error_description="检测到用户输入中存在错误前提" if user_error_detected else "",
            conflict_summary=conflict_info or "未检测到明显冲突",
            model_scores=scores,
            model_evaluations=evaluations,
            final_conclusion=final_conclusion,
            conflict_point=conflict_info or "各模型回答基本一致",
            error_correction=error_info or ""
        )


def create_referee(config: Dict, model_key: str = "v4_pro") -> Referee:
    """
    工厂函数：创建裁判实例
    默认使用 DeepSeek V4 PRO 作为裁判（推理能力最强）
    """
    from api.deepseek_api import create_deepseek_instance
    from api.qwen_api import create_qwen_instance
    from api.doubao_api import create_doubao_instance
    from api.custom_api import create_custom_instance
    from config.config import participate_prompt_template

    # 支持用户自定义裁判模型
    referee_type = config.get("referee", {}).get("type", "deepseek")
    referee_model_key = config.get("referee", {}).get("model_key", model_key)

    if referee_type == "qwen":
        api_instance = create_qwen_instance(config, referee_model_key)
    elif referee_type == "doubao":
        api_instance = create_doubao_instance(config)
    elif referee_type == "custom":
        api_instance = create_custom_instance(config)
    else:
        # 默认用 DeepSeek V4 PRO
        api_instance = create_deepseek_instance(config, "v4_pro")

    return Referee(api_instance, participate_prompt_template)
