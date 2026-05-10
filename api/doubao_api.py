"""豆包（字节跳动）API 封装"""
from typing import Dict, List, Any
from .base_api import BaseAPI


class DoubaoAPI(BaseAPI):
    """豆包5.0 通用封装"""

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


def create_doubao_instance(config: Dict) -> DoubaoAPI:
    """工厂函数：从配置创建豆包实例"""
    model_config = config["doubao"]["models"]["pro"]
    return DoubaoAPI(
        api_key=config["doubao"]["api_key"],
        base_url=config["doubao"]["base_url"],
        model_name=model_config["name"],
        timeout=model_config.get("timeout", 30),
        max_tokens=model_config.get("max_tokens", 1000),
        temperature=model_config.get("temperature", 0.7)
    )
