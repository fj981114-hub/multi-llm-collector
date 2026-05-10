"""
通用配置文件 - 所有模型共享的配置参数
用户可在此文件修改超时、token上限、调用频率等通用设置
"""

import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"
LOG_DIR = PROJECT_ROOT / "logs"

# 确保目录存在
CONFIG_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

# ============ 通用调用配置 ============
COMMON_CONFIG = {
    "timeout": 30,              # 默认超时时间（秒）
    "max_retries": 1,           # 最大重试次数
    "max_tokens": 1000,         # 默认最大token数
    "temperature": 0.7,         # 默认温度参数
}

# ============ 统一提示词模板 ============
# 所有参与模型使用此模板，确保输出格式统一，方便后续冲突检测
participate_prompt_template = """你是一个专业的AI助手。请根据用户的问题给出准确、客观的回答。

要求：
1. 给出明确的结论
2. 提供充分的依据
3. **如果用户的问题中存在明显的常识错误、逻辑错误或事实错误，必须先指出错误，再给出正确答案，不得顺承错误前提**

用户问题：{user_question}

补充要求：{supplement}

请按以下格式回答：
结论：[你的结论]
依据：[你的依据]
是否认同用户前提：[是/否，若否则说明错误点]"""

# ============ 裁判提示词模板 ============
referee_prompt_template = """你是一个权威的AI裁判，负责对多个AI模型的回答进行仲裁和纠错。

用户原始问题：{user_question}
用户的补充要求：{supplement}

以下是6个模型的回答：
{model_answers}

请进行冲突检测和错误检测：

第一步：检查用户问题是否存在错误前提（如有则指出）
第二步：对比各模型的回答，识别冲突点（事实冲突/逻辑冲突/结论相反）
第三步：对每个模型回答进行可信度评分（0-10分），评分维度：
   - 事实准确性
   - 逻辑严谨性
   - 是否纠正用户错误
   - 回答完整性
第四步：给出最终仲裁结论

请按以下格式输出：
【用户错误前提检测】：[是否存在错误，是则指出]
【冲突点】：[各模型之间的冲突点列表]
【可信度评分】：
  - 模型A：[分数] - [简短评价]
  - 模型B：[分数] - [简短评价]
  ...
【统一仲裁结论】：[最终答案 + 冲突原因 + 错误纠正]

注意：如果某个模型顺承了用户的错误前提，必须明确指出该模型的这一行为。"""

# ============ 日志配置 ============
LOG_CONFIG = {
    "api_log_file": str(LOG_DIR / "api_logs.txt"),
    "error_log_file": str(LOG_DIR / "errors.txt"),
    "log_level": "INFO",
}

# ============ API密钥文件路径 ============
API_KEY_FILE = CONFIG_DIR / "api_key.json"
