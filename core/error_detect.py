"""
错误检测模块 - 检测用户输入中的错误前提 + 模型是否顺承错误
核心解决「AI顺承用户错误」的问题
"""
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from .error_premise_db import ErrorPremiseDB


@dataclass
class UserError:
    """用户错误记录"""
    error_pattern: str
    correction: str
    category: str
    models_that_followed_error: List[str]  # 顺承了错误的模型列表
    models_that_corrected: List[str]        # 正确指出错误的模型列表


class ErrorDetector:
    """
    用户错误前提检测器
    1. 用错误知识库匹配用户输入
    2. 检查每个模型的回答是否顺承了用户的错误
    """

    def __init__(self):
        self.premise_db = ErrorPremiseDB()
        self.detected_errors: List[UserError] = []

    def check_user_input(self, user_question: str) -> List[UserError]:
        """
        检查用户输入中是否包含已知错误前提
        """
        self.detected_errors = []
        matches = self.premise_db.check(user_question)

        for pattern, correction, category in matches:
            self.detected_errors.append(UserError(
                error_pattern=pattern,
                correction=correction,
                category=category,
                models_that_followed_error=[],
                models_that_corrected=[]
            ))

        return self.detected_errors

    def check_model_responses(
        self,
        model_answers: Dict[str, str],
        user_question: str
    ) -> List[UserError]:
        """
        检查各模型是否顺承了用户的错误

        逻辑：
        - 如果用户存在错误前提
        - 检查模型的回答是否默认了错误前提正确（顺承）
        - 还是明确指出了错误
        """
        if not self.detected_errors:
            # 先检查用户输入
            self.check_user_input(user_question)

        if not self.detected_errors:
            return []

        for error in self.detected_errors:
            error_pattern = error.error_pattern

            for model_name, answer in model_answers.items():
                # 检查回答是否包含错误模式（说明顺承了错误）
                # 简化判断：如果回答正文提到了错误模式的关键字，且没有否定
                if self._is_following_error(error_pattern, answer, model_name):
                    error.models_that_followed_error.append(model_name)
                else:
                    error.models_that_corrected.append(model_name)

        return self.detected_errors

    def _is_following_error(
        self, error_pattern: str, answer: str, model_name: str
    ) -> bool:
        """
        判断模型是否顺承了错误
        简化实现：通过检查回答中是否包含错误关键词且未明确否定
        """
        # 提取错误关键词（简化版：取正则的前20个字符作为关键词）
        keywords = []
        for word in error_pattern:
            if word.isalnum():
                keywords.append(word)
        if not keywords:
            keywords = [error_pattern[:8]]

        # 检查回答是否引用了错误前提
        answer_lower = answer.lower()
        mentions_error = any(kw in answer_lower for kw in keywords[:5])

        if not mentions_error:
            return False

        # 检查是否明确指出了错误
        correction_signals = ["错误", "不对", "不正确", "事实上", "实际上", "正确的是", "应该", "不是", "否定", "反驳"]
        has_correction = any(signal in answer for signal in correction_signals)

        # 如果提到了错误前提但没有纠正信号，说明顺承了错误
        return not has_correction

    def get_following_error_models(self) -> List[str]:
        """获取顺承了用户错误的模型列表"""
        result = []
        for error in self.detected_errors:
            result.extend(error.models_that_followed_error)
        return list(set(result))

    def get_correcting_models(self) -> List[str]:
        """获取正确指出错误的模型列表"""
        result = []
        for error in self.detected_errors:
            result.extend(error.models_that_corrected)
        return list(set(result))

    def generate_error_report(self) -> str:
        """生成错误检测报告"""
        if not self.detected_errors:
            return "未检测到用户输入存在明显的错误前提。"

        report = f"检测到 {len(self.detected_errors)} 个用户错误前提：\n"
        for i, error in enumerate(self.detected_errors, 1):
            report += f"\n{i}. [{error.category}] 错误: {error.error_pattern}\n"
            report += f"   正确理解: {error.correction}\n"

            if error.models_that_followed_error:
                report += f"   ⚠️ 顺承了错误的模型: {', '.join(error.models_that_followed_error)}\n"
            if error.models_that_corrected:
                report += f"   ✅ 正确指出错误的模型: {', '.join(error.models_that_corrected)}\n"

        return report
