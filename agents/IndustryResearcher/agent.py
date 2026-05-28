import os
import json
from datetime import datetime
from typing import Dict, Any, Optional

from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, IndustryOutput

class IndustryResearcher(BaseAgent):
    """
    台股產業研究員 Agent。
    負責產業鏈梳理、競爭格局分析及產業環境獲利潛力評估。
    """
    
    def __init__(self, agents_dir: Optional[str] = None):
        super().__init__("IndustryResearcher", agents_dir)

    def run(self, session: AnalysisSession) -> AnalysisSession:
        """
        執行產業研究分析流程。
        """
        ticker = session.metadata.ticker
        self.log_step(session, "Initialization", f"Running IndustryResearcher for {ticker}...")

        # 1. 檢索事實
        facts = self.memory_mgr.get_stock_facts(self.agent_name, ticker)
        
        # 2. 合成 Prompt
        prompt_template = self._load_md("Prompt.md")
        standards = self._load_global_doc("STANDARDS.md")
        
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### 系統標準協定 (System Standards):
        {standards}
        
        ### 當前任務數據:
        Ticker: {ticker}
        Known Facts: {facts}
        
        ### 具體執行 SOP:
        {prompt_template}
        
        ### 輸出格式特別要求:
        請務必在產出的最後，增加一個標籤區段 `[[SUMMARY]]`，並在其中包含一段超過 200 字的精簡總結（供最終報告摘要使用）。
        產業觀察報告主體內容（不含摘要）必須超過 800 字。
        """
        
        self.log_step(session, "LLM Reasoning", "Performing deep industry research using LLM...")
        
        # 3. 獲取真實推理結果
        raw_response = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的產業分析師，擅長從宏觀到微觀解析產業鏈與企業競爭力。"
        )

        # 4. 解析輸出 (分離全文與精簡總結)
        if "[[SUMMARY]]" in raw_response:
            full_report, summary = raw_response.split("[[SUMMARY]]")
            full_report = full_report.strip()
            summary = summary.strip()
        else:
            full_report = raw_response
            summary = "Summary generation failed. See full report."

        # 5. 封裝輸出
        output = IndustryOutput(
            chain_level="UNKNOWN",
            competitors=[],
            report=full_report,
            summary=summary
        )

        # 6. 更新 Session
        session.tier1_data.industry = output
        
        # 7. 儲存與記錄
        self.bus.save_session(session)
        self.log_step(session, "Completion", "Industry research analysis completed using real LLM reasoning.")
        
        return session

    def _fetch_mock_industry_data(self, ticker: str) -> str:
        return f"Mock industry data for {ticker}: Market growth 15%, Peer competition intense, AI upgrade driven."
