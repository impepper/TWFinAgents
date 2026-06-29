import os
import json
import logging
from typing import List, Dict, Any
from shared.base_agent import BaseAgent
from shared.models import AnalysisSession
from strategies.turnaround_strategy import TurnaroundStrategy

logger = logging.getLogger(__name__)

class StrategyAnalyst(BaseAgent):
    """
    策略分析師 (StrategyAnalyst)
    負責執行量化策略掃描，並產出策略洞察。
    """

    def __init__(self, agents_dir: str = None):
        super().__init__("StrategyAnalyst", agents_dir)
        self.strategy = TurnaroundStrategy()

    def run_scan(self) -> Dict[str, Any]:
        """
        執行全市場掃描流程 (Native 模式進入點)
        """
        print("[StrategyAnalyst] Executing quantitative market scan...")
        
        # 1. 執行選股算法
        candidates = self.strategy.filter(None)
        
        # 2. 準備 Prompt 給 LLM 進行策略解讀
        prompt_template = self._load_md("Prompt.md")
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### 當前掃描數據 (Candidates):
        {json.dumps(candidates[:10], ensure_ascii=False)} (顯示前 10 筆作為範例)
        
        ### 任務要求:
        {prompt_template}
        """
        
        # 3. 獲取 LLM 策略洞察
        insight = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的台股策略師，請根據掃描結果產出具備深度的策略分析。"
        )
        
        return {
            "candidates": candidates,
            "strategy_insight": insight
        }

if __name__ == "__main__":
    # 簡單測試
    agent = StrategyAnalyst()
    result = agent.run_scan()
    print(f"Total Candidates: {len(result['candidates'])}")
    print(f"Strategy Insight: {result['strategy_insight']}")
