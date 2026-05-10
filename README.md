# 多大模型集合体 · 冲突仲裁 + 错误纠正

**Multi-LLM Collector — Conflict Arbitration & Error Correction**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 项目简介

解决两个核心痛点：

1. **多模型回答互斥** — 同一个问题问多个AI模型，答案互相矛盾，不知道该信谁
2. **AI顺承用户错误** — 用户说"1+1=3"，AI不纠正反而顺着推导，越答越错

本工具将多个模型的回答进行并行调用，通过**冲突检测** + **错误检测** + **裁判仲裁**，给出一个客观、可信、有纠错的最终答案。

## 核心功能

- 🔄 **多模型并行调用** — 同时调用 DeepSeek、Qwen、MiniMax、豆包 等模型
- ⚖️ **冲突检测** — 自动识别事实冲突、逻辑冲突、结论相反
- 🚫 **错误检测** — 检测用户输入中的错误前提，标记"顺承错误"的模型
- 🏛️ **裁判仲裁** — 权威模型担任裁判，给出统一结论和可信度评分
- 📊 **可视化输出** — 分栏展示各模型回答、冲突分析、仲裁结论
- 🔧 **高度可扩展** — 支持添加任意 OpenAI 兼容格式的自定义模型

## 支持的模型

| 模型 | 角色 | 状态 |
|------|------|------|
| DeepSeek V4 PRO | 参与 + 裁判（默认） | 需配置 |
| DeepSeek Flash | 参与 | 需配置 |
| Qwen Max | 参与 | 需配置 |
| Qwen Plus | 参与 | 需配置 |
| MiniMax | 参与 | 需配置 |
| 豆包 | 参与 | 需配置 |
| 自定义模型 | 参与 + 裁判 | 需配置 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API 密钥

```bash
# 复制配置模板
cp config/api_key.json.example config/api_key.json

# 编辑配置文件，填入你的 API 密钥
```

配置示例：

```json
{
    "deepseek": {
        "api_key": "sk-your-deepseek-key",
        "base_url": "https://api.deepseek.com/v1",
        "models": {
            "v4_pro": { "name": "deepseek-chat/deepseek-v4-pro", "timeout": 30 }
        }
    },
    "qwen": {
        "api_key": "sk-your-qwen-key",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1"
    },
    "minimax": {
        "api_key": "sk-your-minimax-key",
        "base_url": "https://api.minimax.chat/v1"
    },
    "doubao": {
        "api_key": "sk-your-doubao-key",
        "base_url": "https://ark.cn-beijing.volces.com/api/v3"
    }
}
```

### 3. 检查 API 状态

```bash
python main.py status
```

### 4. 执行仲裁

**交互模式：**

```bash
python main.py
```

**单次执行：**

```bash
python main.py run "你认为1+1=3，对吗？"
python main.py run "请比较Python和JavaScript的区别" -s "请重点指出我思路中的错误"
```

**仅检测用户错误（不调用模型）：**

```bash
python main.py check "地球是平的，对吗？"
```

## 项目结构

```
multi-llm-collector/
├── main.py                    # CLI 主入口
├── requirements.txt           # 依赖清单
├── README.md                  # 本文档
├── LICENSE                   # MIT 许可证
├── .gitignore               # Git 忽略配置
│
├── config/                   # 配置目录（不上传 GitHub）
│   ├── config.py            # 通用配置（超时、提示词模板）
│   └── api_key.json         # API 密钥（需用户自行填写，不上传）
│
├── api/                      # API 接口封装
│   ├── __init__.py          # 工厂函数，加载所有已启用模型
│   ├── base_api.py          # 基础类（超时、重试、日志）
│   ├── deepseek_api.py      # DeepSeek 系列
│   ├── qwen_api.py          # Qwen 系列
│   ├── minimax_api.py       # MiniMax
│   ├── doubao_api.py        # 豆包
│   └── custom_api.py        # 自定义模型（OpenAI 兼容格式）
│
├── core/                     # 核心逻辑
│   ├── __init__.py
│   ├── conflict_detect.py   # 冲突检测模块
│   ├── error_detect.py      # 错误检测模块
│   ├── error_premise_db.py  # 错误前提知识库
│   └── referee.py           # 裁判仲裁模块
│
└── logs/                     # 日志目录（不上传 GitHub）
    ├── api_logs.txt         # API 调用日志
    └── errors.txt           # 错误日志
```

## 架构说明

### 四层架构

```
┌─────────────────────────────────────────────┐
│              输入层                          │
│   用户问题 + 补充说明（"请指出我的错误"）     │
└──────────────────┬──────────────────────────┘
                   ▼
┌─────────────────────────────────────────────┐
│           并行调用层                          │
│   DeepSeek / Qwen / MiniMax / 豆包           │
│   同时调用，互不干扰，独立输出                 │
└──────────────────┬──────────────────────────┘
                   ▼
┌─────────────────────────────────────────────┐
│           核心处理层                           │
│   ① 冲突检测（事实/逻辑/结论冲突）            │
│   ② 错误检测（用户错误前提 + 模型顺承）        │
└──────────────────┬──────────────────────────┘
                   ▼
┌─────────────────────────────────────────────┐
│           裁判输出层                          │
│   统一结论 + 冲突拆解 + 错误纠正               │
│   + 各模型可信度评分                          │
└─────────────────────────────────────────────┘
```

### 裁判模型

默认使用 **DeepSeek V4 PRO** 作为裁判（推理能力最强）。

支持切换为：Qwen Max / 豆包 / 自定义模型。

在 `config/api_key.json` 中配置：

```json
{
    "referee": {
        "type": "deepseek",
        "model_key": "v4_pro"
    }
}
```

## 错误前提知识库

内置常见错误前提检测（数学、地理、编程、历史、逻辑），覆盖以下类型：

- ❌ 数学计算错误（如"1+1=3"）
- ❌ 地理常识错误（如"地球是方的"）
- ❌ 编程概念错误（如"Python是前端语言"）
- ❌ 历史人物错误（如"拿破仑是英国人"）
- ❌ 逻辑错误（以偏概全、过度推理）

支持用户自定义添加错误模式：

```python
from core.error_premise_db import ErrorPremiseDB

db = ErrorPremiseDB()
db.add_user_error("你的错误模式", "正确理解", "自定义类别")
```

## 扩展：添加自定义模型

如果你的模型使用 OpenAI 兼容格式（`/v1/chat/completions`），可以在 `config/api_key.json` 中添加：

```json
{
    "custom": {
        "enabled": true,
        "api_key": "your-key",
        "base_url": "https://your-model-endpoint/v1",
        "model_name": "your-model-name",
        "temperature": 0.7,
        "max_tokens": 1000,
        "timeout": 30
    }
}
```

同时在配置中设置裁判类型为 `custom` 即可将其作为裁判使用。

## 注意事项

1. **API 密钥安全** — `config/api_key.json` 包含密钥，已在 `.gitignore` 中忽略，**不要提交到 GitHub**
2. **调用频率** — 部分模型有 API 限流，本工具未做限流保护，生产环境请自行添加
3. **成本控制** — 所有模型调用均消耗 token，请合理设置 `max_tokens` 避免额外开销
4. **裁判模型选择** — DeepSeek V4 PRO 推理能力最强，优先推荐；其他模型可作为参与模型

## 常见问题

**Q: 运行报"配置文件不存在"**

```bash
cp config/api_key.json.example config/api_key.json
# 编辑文件，填入密钥
```

**Q: 所有模型都返回"API密钥未配置"**

检查 `config/api_key.json` 是否存在且格式正确，确保没有以 `YOUR_` 开头。

**Q: 冲突检测没反应？**

冲突检测基于关键词对比，当两个模型结论明显相反（如一个说"可以"一个说"不可以"）时才能检测到。

**Q: 如何只用一个模型测试？**

在 `config/api_key.json` 中只填写一个模型的密钥，其他留空或填 `YOUR_KEY`。

## 后续计划

- [ ] 桌面端 UI（Electron / PyQt）
- [ ] Web 服务模式（FastAPI + 前端）
- [ ] 支持 Gemini（待解决 API 注册问题）
- [ ] 生图模型接入（GPT Image 2）
- [ ] 批量提问功能

## License

MIT — 详见 [LICENSE](LICENSE) 文件。
