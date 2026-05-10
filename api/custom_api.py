"""
自定义模型 API 封装
支持用户添加任何兼容 OpenAI 格式的 API（如本地模型、第三方模型）
"""
from typing import Dict, List, Any
from .base_api import BaseAPI


class CustomAPI(BaseAPI):
    """自定义模型通用封装（OpenAI 兼容格式）"""

    def _build_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def _build_payload(self, messages: List[Dict]) -> Dict[str, Any]:
        return {
            "model": self.model_name,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens
        }

    def _parse_response(self, response: Dict) -> str:
        return response["choices"][0]["message"]["content"]


def create_custom_instance(config: Dict) -> CustomAPI:
    """工厂函数：从配置创建自定义模型实例"""
    custom_cfg = config.get("custom", {})
    if not custom_cfg.get("enabled") or not custom_cfg.get("api_key"):
        raise ValueError("自定义模型未启用或未配置 API 密钥")

    return CustomAPI(
        api_key=custom_cfg["api_key"],
        base_url=custom_cfg["base_url"],
        model_name=custom_cfg["model_name"],
        timeout=custom_cfg.get("timeout", 30),
        max_tokens=custom_cfg.get("max_tokens", 1000),
        temperature=custom_cfg.get("temperature", 0.7)
    )
