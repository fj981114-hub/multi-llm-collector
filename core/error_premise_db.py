"""
错误前提知识库 - 收录常见常识错误、逻辑错误
当用户输入匹配到知识库中的错误时，标记为高风险，提示裁判重点关注
"""
from typing import List, Tuple
import re


class ErrorPremiseDB:
    """
    错误前提数据库
    支持：① 预设错误库  ② 用户自定义添加
    """

    def __init__(self):
        # 预设错误库：(错误描述正则, 正确说明)
        self._errors: List[Tuple[str, str, str]] = []

        # ============ 预设常见错误 ============
        # 数学类
        self._add_preset("1\\s*\\+\\s*1\\s*=\\s*3", "1+1=2", "数学计算错误")
        self._add_preset("1\\s*\\+\\s*1\\s*=\\s*10", "二进制下1+1=10，但通常语境下1+1=2", "数学计算错误")
        self._add_preset("\\d+\\s*×\\s*\\d+\\s*=\\s*\\d+.*明显错误", "乘法计算", "数学计算错误")

        # 地理/自然科学类
        self._add_preset("地球是方的", "地球是接近球形的椭球体", "地理常识错误")
        self._add_preset("太阳绕着地球转", "地球围绕太阳公转", "天文常识错误")
        self._add_preset("月球背面永远看不到", "月球有正面和背面，地球上能看到月球正面，背面需通过探测器观测", "天文常识错误")
        self._add_preset("人类只用了[\\d]+%的大脑", "人类使用了大脑的各个区域，并非只用了特定百分比", "神经科学误解")

        # 编程类
        self._add_preset("Python是前端语言", "Python是后端编程语言，可用于数据分析、AI等", "编程分类错误")
        self._add_preset("JavaScript是Java的子集", "JavaScript与Java是完全不同的语言，仅名字相似", "编程分类错误")
        self._add_preset("HTML是编程语言", "HTML是标记语言，不是编程语言", "编程分类错误")
        self._add_preset("git是GitHub的一部分", "Git是版本控制系统，GitHub是基于Git的托管平台", "工具概念混淆")
        self._add_preset("SQL是编程语言", "SQL是数据库查询语言，属于声明式语言，不是通用编程语言", "编程分类错误")

        # 历史类
        self._add_preset("拿破仑是英国人", "拿破仑·波拿巴是法国人", "历史人物错误")
        self._add_preset("爱因斯坦[发现发明]了(相对论|量子力学)", "爱因斯坦提出了相对论，而非发现，相对论是理论而非发明", "物理学概念错误")

        # 逻辑类
        self._add_preset("(所有|任何|一律|全部).*(都)?\\s*不是", "以偏概全的绝对化表述", "逻辑错误")
        self._add_preset("因为.*所以.*一定", "过度推理，从特殊到一般的跳跃", "逻辑错误")
        self._add_preset("(难道|难道不是|难道不能说)", "反问句中的不当类比或偷换概念", "逻辑错误")

    def _add_preset(self, pattern: str, correction: str, category: str):
        """添加预设错误"""
        self._errors.append((pattern, correction, category))

    def check(self, text: str) -> List[Tuple[str, str, str]]:
        """
        检查文本中是否包含已知错误
        返回: [(错误模式, 正确说明, 类别), ...]
        """
        found = []
        for pattern, correction, category in self._errors:
            try:
                if re.search(pattern, text):
                    found.append((pattern, correction, category))
            except re.error:
                # 正则编译失败则跳过该模式
                pass
        return found

    def add_user_error(self, pattern: str, correction: str, category: str = "用户自定义"):
        """用户自定义添加错误"""
        self._errors.append((pattern, correction, category))

    def remove_user_error(self, pattern: str) -> bool:
        """删除用户自定义错误"""
        for i, (p, _, _) in enumerate(self._errors):
            if p == pattern:
                del self._errors[i]
                return True
        return False

    def get_all_errors(self) -> List[Tuple[str, str, str]]:
        """获取所有错误列表"""
        return self._errors.copy()

    def export_to_text(self) -> str:
        """导出为可读文本"""
        lines = ["# 错误前提知识库\n"]
        for pattern, correction, category in self._errors:
            lines.append(f"- [{category}] 错误: {pattern} → 正确: {correction}")
        return "\n".join(lines)
