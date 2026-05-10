"""
API 工厂模块 - 统一管理所有模型的创建和初始化
支持从配置文件加载所有已启用的模型实例
"""
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from config.config import API_KEY_FILE
from .deepseek_api import DeepSeekAPI, create_deepseek_instance
from .qwen_api import QwenAPI, create_qwen_instance
from .minimax_api import MiniMaxAPI, create_minimax_instance
from .doubao_api import DoubaoAPI, create_doubao_instance
from .custom_api import CustomAPI, create_custom_instance
from .base_api import BaseAPI


def load_api_config() -> Dict:
    """加载 API 配置"""
    if not API_KEY_FILE.exists():
        raise FileNotFoundError(
            f"配置文件不存在：{API_KEY_FILE}\n"
            f"请复制 config/api_key.json.example 为 config/api_key.json，"
            f"并填入你的 API 密钥。"
        )

    with open(API_KEY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def get_all_enabled_models(config: Dict) -> List[Tuple[str, BaseAPI]]:
    """
    获取所有已启用且配置有效的模型实例
    返回: [(模型名称, API实例), ...]
    """
    models = []

    # DeepSeek V4 PRO
    if not config["deepseek"]["api_key"].startswith("YOUR_"):
        try:
            models.append(("DeepSeek V4 PRO", create_deepseek_instance(config, "v4_pro")))
        except Exception:
            pass

    # DeepSeek Flash
    if not config["deepseek"]["api_key"].startswith("YOUR_"):
        try:
            models.append(("DeepSeek Flash", create_deepseek_instance(config, "flash")))
        except Exception:
            pass

    # Qwen Max
    if not config["qwen"]["api_key"].startswith("YOUR_"):
        try:
            models.append(("Qwen Max", create_qwen_instance(config, "max")))
        except Exception:
            pass

    # Qwen Plus
    if not config["qwen"]["api_key"].startswith("YOUR_"):
        try:
            models.append(("Qwen Plus", create_qwen_instance(config, "plus")))
        except Exception:
            pass

    # MiniMax
    if not config["minimax"]["api_key"].startswith("YOUR_"):
        try:
            models.append(("MiniMax", create_minimax_instance(config)))
        except Exception:
            pass

    # 豆包
    if not config["doubao"]["api_key"].startswith("YOUR_"):
        try:
            models.append(("豆包", create_doubao_instance(config)))
        except Exception:
            pass

    # 自定义模型
    try:
        custom_cfg = config.get("custom", {})
        if custom_cfg.get("enabled") and not custom_cfg.get("api_key", "").startswith("YOUR_"):
            models.append(("自定义模型", create_custom_instance(config)))
    except Exception:
        pass

    return models


def check_api_status(config: Dict) -> Dict[str, str]:
    """
    快速检测各模型 API 连接状态
    返回: {模型名称: "正常" / "异常" / "未配置"}
    """
    status = {}

    for provider, key_name in [
        ("deepseek", "deepseek"),
        ("qwen", "qwen"),
        ("minimax", "minimax"),
        ("doubao", "doubao")
    ]:
        if config.get(key_name, {}).get("api_key", "").startswith("YOUR_"):
            status[provider] = "未配置"
        else:
            status[provider] = "已配置（请确保密钥有效）"

    custom_cfg = config.get("custom", {})
    if not custom_cfg.get("enabled"):
        status["custom"] = "未启用"
    elif custom_cfg.get("api_key", "").startswith("YOUR_"):
        status["custom"] = "未配置"
    else:
        status["custom"] = "已配置"

    return status
