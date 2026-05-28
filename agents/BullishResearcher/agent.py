import os
from typing import Dict, Any, Optional
from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, AnalystOutput

class BullishResearcher(BaseAgent):
    """
    看多研究員 (Bullish Researcher)
    負責基於 Tier 1 數據建立看多論點，並在第二輪辯論中反駁空方。
    """

    def __init__(self, agents_dir: str = None):
        super().__init__("BullishResearcher", agents_dir)

    def run(self, session: AnalysisSession) -> AnalysisSession:
        """
        執行辯論邏輯
        """
        # 決定目前是第幾輪
        is_round_2 = (session.tier2_debate.round_1.bull_thesis != "" and 
                      session.tier2_debate.round_1.bear_antithesis != "")
        
        if not is_round_2:
            return self._run_round_1(session)
        else:
            return self._run_round_2(session)

    def _get_relevant_memories(self, ticker: str, industry: str = None) -> str:
        """
        獲取與當前標的相關的歷史記憶
        """
        tags = [industry] if industry else []
        insights = self.memory_mgr.get_v2_insights(ticker, tags=tags)
        
        if not insights:
            return "尚無相關歷史案例記憶。"
        
        mem_str = "### 歷史相似案例與教訓 (Insight Memory):\n"
        for i, ins in enumerate(insights[:3]): # 只取前三筆
            mem_str += f"{i+1}. [{ins['symbol']}] {ins['content']} (權重: {ins['weight']})\n"
        return mem_str

    def _run_round_1(self, session: AnalysisSession) -> AnalysisSession:
        self.log_step(session, "Debate Round 1", "Generating Bullish Thesis using LLM...")
        
        # 合成 Prompt
        prompt_template = self._load_md("Prompt.md")
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### Tier 1 專家分析數據:
        {session.tier1_data.to_json() if hasattr(session.tier1_data, 'to_json') else str(session.tier1_data)}
        
        {self._get_relevant_memories(session.metadata.ticker)}
        
        ### 任務要求:
        {prompt_template}
        請在你的論點中，嘗試引用上述「歷史教訓」來強化你的多頭邏輯。
        """
        
        # 獲取真實推理結果
        thesis = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的看多分析師，請基於數據提出有力的多頭論點。"
        )

        session.tier2_debate.round_1.bull_thesis = thesis
        self.log_step(session, "Round 1 Complete", "Bullish Thesis submitted.")
        return session

    def _run_round_2(self, session: AnalysisSession) -> AnalysisSession:
        self.log_step(session, "Debate Round 2", "Generating Rebuttal using LLM...")
        
        # 獲取對方論點
        bear_antithesis = session.tier2_debate.round_1.bear_antithesis
        
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### 你的原始論點 (Thesis):
        {session.tier2_debate.round_1.bull_thesis}
        
        ### 空方反對論點 (Antithesis):
        {bear_antithesis}
        
        ### 任務要求:
        請針對空方的質疑點進行逐一反駁，並強化你的看多立場。
        """
        
        rebuttal = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的看多分析師，請進行犀利的反駁，捍衛你的投資邏輯。"
        )

        session.tier2_debate.round_2.bull_rebuttal = rebuttal
        self.log_step(session, "Round 2 Complete", "Bullish Rebuttal submitted.")
        return session
