import os
from typing import Dict, Any, Optional
from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, AnalystOutput

class BearishResearcher(BaseAgent):
    """
    看空研究員 (Bearish Researcher)
    負責識別風險與財務紅旗，並在第二輪辯論中挑戰多頭論點。
    """

    def __init__(self, agents_dir: str = None):
        super().__init__("BearishResearcher", agents_dir)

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
        獲取與當前標的相關的歷史記憶 (優先尋找紅旗與風險教訓)
        """
        tags = [industry, "risk", "red_flag"] if industry else ["risk", "red_flag"]
        insights = self.memory_mgr.get_v2_insights(ticker, tags=tags)
        
        if not insights:
            return "尚無相關歷史風險案例記憶。"
        
        mem_str = "### 歷史風險案例與教訓 (Insight Memory):\n"
        for i, ins in enumerate(insights[:3]):
            mem_str += f"{i+1}. [{ins['symbol']}] {ins['content']} (警示權重: {ins['weight']})\n"
        return mem_str

    def _run_round_1(self, session: AnalysisSession) -> AnalysisSession:
        self.log_step(session, "Debate Round 1", "Generating Bearish Antithesis using LLM...")
        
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
        請在你的論點中，引用上述「歷史教訓」來戳破多頭的樂觀泡沫。
        """
        
        # 獲取真實推理結果
        antithesis = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的看空分析師，請挖掘數據中的潛在風險與紅旗。"
        )

        session.tier2_debate.round_1.bear_antithesis = antithesis
        self.log_step(session, "Round 1 Complete", "Bearish Antithesis submitted.")
        return session

    def _run_round_2(self, session: AnalysisSession) -> AnalysisSession:
        self.log_step(session, "Debate Round 2", "Generating Rebuttal using LLM...")
        
        # 獲取對方論點
        bull_thesis = session.tier2_debate.round_1.bull_thesis
        
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### 你的原始立論 (Antithesis):
        {session.tier2_debate.round_1.bear_antithesis}
        
        ### 多頭反駁論點 (Thesis/Rebuttal):
        {bull_thesis}
        
        ### 任務要求:
        請針對多方的辯解進行深度質疑，並揭露被忽略的隱藏風險。
        """
        
        rebuttal = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的看空分析師，請精準打擊對方的樂觀假設。"
        )

        session.tier2_debate.round_2.bear_rebuttal = rebuttal
        self.log_step(session, "Round 2 Complete", "Bearish Rebuttal submitted.")
        return session
