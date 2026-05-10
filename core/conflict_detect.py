"""
冲突检测模块 - 检测多模型回答中的事实冲突、逻辑冲突、结论相反
支持对任意数量模型的回答进行两两对比
"""
from typing import Dict, List, Tuple, Set
from dataclasses import dataclass, field


@dataclass
class Conflict:
    """冲突记录"""
    type: str  # "fact" | "logic" | "conclusion"
    model_a: str
    model_b: str
    content_a: str
    content_b: str
    description: str


class ConflictDetector:
    """
    多模型冲突检测器
    通过关键信息提取 + 差异对比，识别模型间的冲突点
    """

    def __init__(self):
        self.conflicts: List[Conflict] = []
        self.model_answers: Dict[str, str] = {}

    def add_answer(self, model_name: str, answer: str):
        """添加模型的回答"""
        self.model_answers[model_name] = answer

    def detect_all(self) -> List[Conflict]:
        """
        执行全量冲突检测
        返回冲突列表
        """
        self.conflicts = []
        models = list(self.model_answers.keys())

        # 两两对比
        for i in range(len(models)):
            for j in range(i + 1, len(models)):
                model_a = models[i]
                model_b = models[j]
                self._compare_pair(model_a, model_b)

        return self.conflicts

    def _compare_pair(self, model_a: str, model_b: str):
        """对比两个模型的回答"""
        answer_a = self.model_answers[model_a]
        answer_b = self.model_answers[model_b]

        # 1. 检查结论相反
        conclusion_conflict = self._check_conclusion_conflict(
            model_a, answer_a, model_b, answer_b
        )
        if conclusion_conflict:
            self.conflicts.append(conclusion_conflict)
            return  # 结论相反优先级最高，不再检测其他

        # 2. 检查事实冲突（数字、数据等）
        fact_conflict = self._check_fact_conflict(
            model_a, answer_a, model_b, answer_b
        )
        if fact_conflict:
            self.conflicts.append(fact_conflict)

        # 3. 检查逻辑冲突
        logic_conflict = self._check_logic_conflict(
            model_a, answer_a, model_b, answer_b
        )
        if logic_conflict:
            self.conflicts.append(logic_conflict)

    def _check_conclusion_conflict(
        self, model_a: str, ans_a: str, model_b: str, ans_b: str
    ) -> Conflict | None:
        """检测结论是否相反"""
        # 提取结论关键词（是/否、可/不可、对/错等）
        positive_indicators = ["是", "正确", "可以", "可行", "支持", "同意", "应该", "肯定", "是的"]
        negative_indicators = ["否", "错误", "不可以", "不可行", "不支持", "不同意", "不应该", "否定", "不是"]

        def get_stance(text: str) -> str:
            # 先检测多字否定词（如"不是"优先于"是"被检测）
            has_neg = any(w in text for w in negative_indicators)
            has_pos = any(w in text for w in positive_indicators)
            # 如果同时有肯定和否定，优先判定为否定（消歧优先）
            if has_neg and has_pos:
                return "negative"
            elif has_pos:
                return "positive"
            elif has_neg:
                return "negative"
            return "neutral"

        stance_a = get_stance(ans_a)
        stance_b = get_stance(ans_b)

        if stance_a != "neutral" and stance_b != "neutral" and stance_a != stance_b:
            return Conflict(
                type="conclusion",
                model_a=model_a,
                model_b=model_b,
                content_a=ans_a[:100],
                content_b=ans_b[:100],
                description=f"两个模型得出了相反的结论（{model_a}倾向于肯定，{model_b}倾向于否定）"
            )
        return None

    def _check_fact_conflict(
        self, model_a: str, ans_a: str, model_b: str, ans_b: str
    ) -> Conflict | None:
        """检测事实冲突（数字、年份等可量化信息）"""
        import re

        # 提取数字
        numbers_a = set(re.findall(r'\d+(?:\.\d+)?', ans_a))
        numbers_b = set(re.findall(r'\d+(?:\.\d+)?', ans_b))

        # 找共同上下文中出现的不同数字
        common_contexts = ["年", "月", "日", "度", "%", "米", "千米", "公斤", "kg", "元", "人民币"]
        for ctx in common_contexts:
            nums_in_a = re.findall(rf'\d+(?:\.\d+)?\s*{ctx}', ans_a)
            nums_in_b = re.findall(rf'\d+(?:\.\d+)?\s*{ctx}', ans_b)
            if nums_in_a and nums_in_b and set(nums_in_a) != set(nums_in_b):
                return Conflict(
                    type="fact",
                    model_a=model_a,
                    model_b=model_b,
                    content_a=ans_a[:100],
                    content_b=ans_b[:100],
                    description=f"事实数据冲突：{nums_in_a} vs {nums_in_b}"
                )

        # 检查年份冲突
        years_a = set(re.findall(r'19\d{2}|20\d{2}', ans_a))
        years_b = set(re.findall(r'19\d{2}|20\d{2}', ans_b))
        conflicting_years = years_a & years_b  # same century range check
        if conflicting_years and years_a != years_b:
            diff_a = years_a - years_b
            diff_b = years_b - years_a
            if diff_a and diff_b:
                return Conflict(
                    type="fact",
                    model_a=model_a,
                    model_b=model_b,
                    content_a=ans_a[:100],
                    content_b=ans_b[:100],
                    description=f"数据冲突：A提到{list(diff_a)[0]}，B提到{list(diff_b)[0]}，数据不一致"
                )

        return None

    def _check_logic_conflict(
        self, model_a: str, ans_a: str, model_b: str, ans_b: str
    ) -> Conflict | None:
        """检测逻辑冲突（因果关系、推理过程矛盾）"""
        # 检查因果关系关键词
        cause_effect_pairs = [
            ("因为", "所以"), ("由于", "因此"), ("导致", "造成"),
            ("因此", "所以"), ("既然", "那么")
        ]

        for cause_a, effect_b in cause_effect_pairs:
            if cause_a in ans_a and effect_b in ans_b:
                # 检查是否得出了相反的因果结论
                if ("不" in ans_b.replace(effect_b, "")) != ("不" in ans_a.replace(cause_a, "")):
                    return Conflict(
                        type="logic",
                        model_a=model_a,
                        model_b=model_b,
                        content_a=ans_a[:100],
                        content_b=ans_b[:100],
                        description=f"逻辑推理过程存在矛盾，两个模型基于相似的因果关系得出了不同结论"
                    )

        return None

    def get_conflict_summary(self) -> str:
        """生成冲突检测总结"""
        if not self.conflicts:
            return "未检测到明显的冲突点。"

        summary = f"检测到 {len(self.conflicts)} 个冲突：\n"
        for i, c in enumerate(self.conflicts, 1):
            summary += f"\n{i}. [{c.type}] {c.description}\n"
            summary += f"   {c.model_a} vs {c.model_b}\n"

        return summary
