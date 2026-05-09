import os
import json
from typing import List, Dict, Optional

class MemoryManager:
    """
    記憶管理器 (Memory Manager)
    負責檢索 Agent 的歷史會話紀錄 (JSON) 以及個股事實記憶 (Memory.md)。
    """

    def __init__(self, agents_dir: Optional[str] = None):
        self.agents_dir = agents_dir or "agents"

    def get_stock_history(self, agent_name: str, ticker: str) -> List[Dict]:
        """
        從 agents/{agent}/memory/ 中尋找特定股票的歷史會話
        """
        memory_dir = os.path.join(self.agents_dir, agent_name, "memory")
        history = []
        
        if not os.path.exists(memory_dir):
            return history

        for filename in os.listdir(memory_dir):
            # 支援舊格式: session_{ticker}_{date}.json
            if filename.startswith(f"session_{ticker}_") and filename.endswith(".json"):
                path = os.path.join(memory_dir, filename)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        history.append(json.load(f))
                except Exception as e:
                    print(f"[MemoryManager] Error loading {path}: {e}")
        
        # 按時間排序 (假設檔名包含時間戳)
        history.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return history

    def get_stock_facts(self, agent_name: str, ticker: str) -> str:
        """
        讀取或初始化個股事實記憶 (Memory.md)
        """
        # 根據設計，Memory.md 存放於 agents/{agent}/memory/{ticker}/Memory.md
        stock_mem_dir = os.path.join(self.agents_dir, agent_name, "memory", ticker)
        os.makedirs(stock_mem_dir, exist_ok=True)
        path = os.path.join(stock_mem_dir, "Memory.md")
        
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# Memory - {ticker}\n\n## 關鍵事實 (Key Facts)\n- 尚未紀錄")
            return ""

        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    def update_stock_facts(self, agent_name: str, ticker: str, content: str):
        """
        更新個股事實記憶
        """
        stock_mem_dir = os.path.join(self.agents_dir, agent_name, "memory", ticker)
        os.makedirs(stock_mem_dir, exist_ok=True)
        path = os.path.join(stock_mem_dir, "Memory.md")
        
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[MemoryManager] Updated Memory.md for {ticker} at {path}")
