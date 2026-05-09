import os
import json
from dataclasses import asdict
from typing import List, Optional, Dict, Any
from .models import AgentMessage, AnalysisSession

class MessageBus:
    """
    持久化通訊匯流排
    負責 Agent 間的訊息傳遞與存檔，並管理 AnalysisSession 的生命週期。
    """

    def __init__(self, base_dir: str = "reports/Tracing"):
        self.base_dir = base_dir

    def _get_session_dir(self, session_id: str) -> str:
        session_dir = os.path.join(self.base_dir, session_id)
        os.makedirs(session_dir, exist_ok=True)
        return session_dir

    def _get_messages_dir(self, session_id: str) -> str:
        messages_dir = os.path.join(self._get_session_dir(session_id), "messages")
        os.makedirs(messages_dir, exist_ok=True)
        return messages_dir

    def send_message(self, message: AgentMessage):
        """
        發送並持久化訊息
        """
        msg_dir = self._get_messages_dir(message.session_id)
        # 檔名格式: {timestamp}_{sender}_{message_id}.json
        filename = f"{message.timestamp.replace(':', '-')}_{message.sender}_{message.message_id[:8]}.json"
        filepath = os.path.join(msg_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(asdict(message), f, indent=2, ensure_ascii=False)
        
        print(f"[MessageBus] Message from {message.sender} saved to {filepath}")

    def save_session(self, session: AnalysisSession):
        """
        持久化完整的 AnalysisSession 狀態
        """
        session_dir = self._get_session_dir(session.metadata.session_id)
        filepath = os.path.join(session_dir, "session_state.json")
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(asdict(session), f, indent=2, ensure_ascii=False)
        
        print(f"[MessageBus] Session {session.metadata.session_id} state saved.")

    def load_session(self, session_id: str) -> Optional[AnalysisSession]:
        """
        從文件系統載入會話狀態
        """
        filepath = os.path.join(self.base_dir, session_id, "session_state.json")
        if not os.path.exists(filepath):
            return None
            
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            # 注意: 這裡僅作示範，實際轉換可能需要更複雜的 Marshaling 
            # (例如使用 marshmallow 或 dacite)
            # 為了簡化，目前假設手動重建或直接使用 Dict
            return data 

    def get_messages(self, session_id: str) -> List[Dict]:
        """
        獲取特定會話的所有歷史訊息
        """
        msg_dir = self._get_messages_dir(session_id)
        messages = []
        if not os.path.exists(msg_dir):
            return messages
            
        for filename in sorted(os.listdir(msg_dir)):
            if filename.endswith(".json"):
                with open(os.path.join(msg_dir, filename), "r", encoding="utf-8") as f:
                    messages.append(json.load(f))
        return messages
