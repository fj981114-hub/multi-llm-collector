"""
基础API调用类 - 所有模型API的基类
统一封装：超时处理、异常捕获、token统计、日志记录
"""
import time
import json
import logging
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from datetime import datetime

from config.config import LOG_CONFIG, COMMON_CONFIG


logger = logging.getLogger(__name__)


class BaseAPI(ABC):
    """所有模型API的统一基类"""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model_name: str,
        timeout: int = 30,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        max_retries: int = 1
    ):
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_retries = max_retries

    @abstractmethod
    def _build_headers(self) -> Dict[str, str]:
        """构建请求头 - 子类实现"""
        pass

    @abstractmethod
    def _build_payload(self, messages: List[Dict]) -> Dict[str, Any]:
        """构建请求体 - 子类实现"""
        pass

    @abstractmethod
    def _parse_response(self, response: Dict) -> str:
        """解析响应 - 子类实现"""
        pass

    def _log_api_call(
        self,
        model: str,
        status: str,
        tokens_used: int = 0,
        error: str = None
    ):
        """记录API调用日志"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = (
            f"[{timestamp}] {model} | status={status} | "
            f"tokens={tokens_used} | error={error}\n"
        )
        try:
            with open(LOG_CONFIG["api_log_file"], "a", encoding="utf-8") as f:
                f.write(log_entry)
        except Exception:
            pass

    def _make_request(self, messages: List[Dict]) -> Dict[str, Any]:
        """
        通用HTTP请求逻辑
        返回: {"success": bool, "content": str, "error": str, "tokens": int}
        """
        import requests

        headers = self._build_headers()
        payload = self._build_payload(messages)

        for attempt in range(self.max_retries + 1):
            try:
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                result = response.json()

                content = self._parse_response(result)
                tokens = result.get("usage", {}).get("total_tokens", 0)

                self._log_api_call(self.model_name, "success", tokens)
                return {"success": True, "content": content, "error": None, "tokens": tokens}

            except requests.exceptions.Timeout:
                self._log_api_call(self.model_name, "timeout", error="Request timeout")
                if attempt == self.max_retries:
                    return {"success": False, "content": None, "error": "请求超时", "tokens": 0}

            except requests.exceptions.HTTPError as e:
                error_msg = f"HTTP {e.response.status_code}: {e.response.text[:100]}"
                self._log_api_call(self.model_name, "http_error", error=error_msg)
                return {"success": False, "content": None, "error": error_msg, "tokens": 0}

            except Exception as e:
                self._log_api_call(self.model_name, "error", error=str(e))
                if attempt == self.max_retries:
                    return {"success": False, "content": None, "error": str(e), "tokens": 0}

            time.sleep(1)

        return {"success": False, "content": None, "error": "Max retries exceeded", "tokens": 0}

    def chat(self, messages: List[Dict]) -> Dict[str, Any]:
        """对外暴露的聊天接口"""
        if not self.api_key or self.api_key.startswith("YOUR_"):
            return {
                "success": False,
                "content": None,
                "error": f"API密钥未配置，请检查 config/api_key.json",
                "tokens": 0
            }
        return self._make_request(messages)

    def get_response(self, user_message: str, system_prompt: str = None) -> Dict[str, Any]:
        """快捷接口：直接传入消息字符串"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_message})
        return self.chat(messages)
