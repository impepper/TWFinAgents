import os
import json
import logging
from enum import Enum
from typing import Optional, Dict, Any
import requests

class LLMMode(Enum):
    NATIVE = "native"
    API = "api"

class LLMProvider:
    """
    TWFinAgents LLM 提供者。
    支援雙軌模式：
    1. Native 模式: 強制產出 [[NATIVE_LLM_REQUEST]] 標籤，委派給 Antigravity 平台。
    2. API 模式: 呼叫本地或外部 API (如 Ollama, OpenAI)，適合自動化數據採集。
    """
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.config = self._load_config()
        
        # 優先讀取環境變數，若無則讀取 config.json
        env_mode = os.getenv("ANTIGRAVITY_ENV", "").lower()
        if env_mode == "true":
            self.mode = LLMMode.NATIVE
        elif env_mode == "false":
            self.mode = LLMMode.API
        else:
            self.mode = LLMMode(self.config.get("llm_mode", "native"))

    def _load_config(self) -> Dict[str, Any]:
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
        try:
            if os.path.exists(config_path):
                with open(config_path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logging.error(f"Failed to load config: {e}")
        return {}

    def get_completion(self, prompt: str, system_instruction: str = "") -> str:
        """
        獲取 LLM 推理結果。
        """
        if self.mode == LLMMode.NATIVE:
            return self._get_native_completion(prompt, system_instruction)
        else:
            return self._get_api_completion(prompt, system_instruction)

    def _get_native_completion(self, prompt: str, system_instruction: str) -> str:
        delegate_msg = {
            "agent": self.agent_name,
            "intent": "reasoning",
            "context": {
                "system": system_instruction,
                "prompt": prompt
            }
        }
        return f"[[NATIVE_LLM_REQUEST: {json.dumps(delegate_msg, ensure_ascii=False)}]]"

    def _get_api_completion(self, prompt: str, system_instruction: str) -> str:
        settings = self.config.get("api_settings", {})
        try:
            # 這裡實作標準的 OpenAI 兼容 API 呼叫
            # 適合在 API 模式下強制執行工具循環後的數據分析
            response = requests.post(
                f"{settings.get('base_url')}/chat/completions",
                json={
                    "model": settings.get("model", "llama3"),
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.1
                },
                headers={"Authorization": f"Bearer {settings.get('api_key')}"},
                timeout=120
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            logging.error(f"API call failed: {e}")
            # 如果 API 失敗，回退到 Native 標籤作為保險
            return self._get_native_completion(prompt, system_instruction)

def get_llm(agent_name: str) -> LLMProvider:
    return LLMProvider(agent_name)
