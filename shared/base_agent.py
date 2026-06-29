import os
from abc import ABC, abstractmethod
from typing import Optional, List
from .models import AnalysisSession, AgentMessage
from .bus import MessageBus
from .evolution import EvolutionManager
from .memory import MemoryManager
from .tracing import TracingLogger

from .llm_provider import get_llm

class BaseAgent(ABC):
    """
    Agent 基礎類別 (Base Agent Class)
    提供所有 Agent 共用的核心功能：日誌、通訊、記憶管理、以及真實 LLM 推理。
    """

    def __init__(self, agent_name: str, agents_dir: Optional[str] = None):
        self.agent_name = agent_name
        self.agents_dir = agents_dir or "agents"
        self.agent_path = os.path.join(self.agents_dir, agent_name)
        
        # 組件初始化
        self.bus = MessageBus()
        self.evolution_mgr = EvolutionManager(agents_dir=agents_dir)
        self.memory_mgr = MemoryManager(agents_dir=agents_dir)
        self.logger = TracingLogger()
        self.llm = get_llm(agent_name)

        # 加載配置
        self.soul = self._load_md("Soul.md")
        self.identity = self._load_md("Identity.md")
        self.evolution = self.evolution_mgr.load_evolution(agent_name)

    def _load_md(self, filename: str) -> str:
        path = os.path.join(self.agent_path, filename)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        return ""

    def _load_global_doc(self, filename: str) -> str:
        """
        加載專案根目錄或 docs/ 目錄下的全局文檔
        """
        # 嘗試從專案根目錄或 docs/ 加載
        search_paths = [
            filename,
            os.path.join("docs", filename),
            os.path.join("..", filename),
            os.path.join("..", "docs", filename)
        ]
        for path in search_paths:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return f.read()
        return ""

    @abstractmethod
    def run(self, session: AnalysisSession) -> AnalysisSession:
        """
        Agent 執行主邏輯
        """
        pass

    def send_message(self, session_id: str, content: str, role: str = "analyst"):
        """
        發送訊息到 MessageBus
        """
        message = AgentMessage(
            sender=self.agent_name,
            content=content,
            role=role
        )
        self.bus.send_message(session_id, message)

    def log_step(self, session: AnalysisSession, step_name: str, content: str):
        """
        記錄執行軌跡
        """
        self.logger.log_event(session.metadata.session_id, self.agent_name, step_name, content)
