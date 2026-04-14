"""
# TWFinAgents 通訊協定
==========================================
Agent 間的標準化訊息格式與發布/訂閱機制。
確保關鍵資訊在上下文傳遞中不被遺漏。
"""
import json
import time
import asyncio
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Callable, Awaitable
from datetime import datetime
from enum import Enum


class MessageType(str, Enum):
    # 分析師 → 研究員
    FUNDAMENTAL_REPORT   = "fundamental_report"
    TECHNICAL_REPORT     = "technical_report"
    SENTIMENT_REPORT     = "sentiment_report"

    # 研究員 → 交易員
    RESEARCH_DEBATE      = "research_debate"
    DEBATE_ARGUMENT      = "debate_argument"

    # 交易員 → 風控
    TRADE_PROPOSAL       = "trade_proposal"

    # 風控 → 執行
    RISK_DECISION        = "risk_decision"

    # 系統訊息
    ERROR                = "error"
    HEARTBEAT            = "heartbeat"
    PIPELINE_COMPLETE    = "pipeline_complete"


@dataclass
class AgentMessage:
    """Agent 間標準化訊息格式"""
    sender: str                     # e.g. "fundamental_analyst"
    receiver: str                   # e.g. "bullish_researcher" 或 "broadcast"
    msg_type: MessageType
    payload: Any = None
    session_id: str = ""            # 同一輪分析的 session ID（e.g. "2330_20260412"）
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    correlation_id: str = ""        # 追蹤訊息鏈的 ID
    priority: int = 5               # 1=最高優先, 10=最低

    def to_json(self) -> str:
        d = asdict(self)
        d["payload"] = self.payload if isinstance(self.payload, dict) else str(self.payload)
        return json.dumps(d, ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> "AgentMessage":
        d = json.loads(json_str)
        d["msg_type"] = MessageType(d["msg_type"])
        return cls(**d)


class MessageBus:
    """
    簡易發布/訂閱機制。
    在 TWFinAgents 的 memory_write/memory_search 無法直接使用時，
    此 Python MessageBus 作為本地端備用通訊通道。
    """

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._message_log: List[AgentMessage] = []

    def subscribe(self, msg_type: MessageType, handler: Callable) -> None:
        key = msg_type.value
        if key not in self._subscribers:
            self._subscribers[key] = []
        self._subscribers[key].append(handler)

    def publish(self, message: AgentMessage) -> None:
        """同步發布訊息"""
        self._message_log.append(message)
        key = message.msg_type.value
        for handler in self._subscribers.get(key, []):
            handler(message)
        # broadcast 訊息也觸發全域監聽者
        for handler in self._subscribers.get("*", []):
            handler(message)

    async def publish_async(self, message: AgentMessage) -> None:
        """非同步發布訊息"""
        self._message_log.append(message)
        key = message.msg_type.value
        for handler in self._subscribers.get(key, []):
            if asyncio.iscoroutinefunction(handler):
                await handler(message)
            else:
                handler(message)

    def get_messages_by_session(self, session_id: str) -> List[AgentMessage]:
        """取出特定 session 的所有訊息（用於辯論記錄）"""
        return [m for m in self._message_log if m.session_id == session_id]

    def get_messages_by_type(self, msg_type: MessageType) -> List[AgentMessage]:
        return [m for m in self._message_log if m.msg_type == msg_type]

    def clear_session(self, session_id: str) -> None:
        self._message_log = [
            m for m in self._message_log if m.session_id != session_id
        ]


# 全局 MessageBus 實例（Orchestrator 使用）
_global_bus = MessageBus()


def get_global_bus() -> MessageBus:
    return _global_bus
