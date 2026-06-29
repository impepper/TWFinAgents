import os
import json
from datetime import datetime
from typing import Dict, Any, Optional

from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, AnalystOutput
from shared.data_gateway import gateway

class TechnicalAnalyst(BaseAgent):
    """
    台股技術面分析師 Agent。
    負責價量指標計算、支撐壓力位判斷及趨勢解讀。
    """
    
    def __init__(self, agents_dir: Optional[str] = None):
        super().__init__("TechnicalAnalyst", agents_dir)

    def run(self, session: AnalysisSession) -> AnalysisSession:
        """
        執行技術面分析流程。
        """
        ticker = session.metadata.ticker
        self.log_step(session, "Initialization", f"Running TechnicalAnalyst for {ticker}...")

        # 1. 檢索歷史經驗與事實 (結合 DataGateway 獲取最新技術數據)
        history = self.memory_mgr.get_stock_history(self.agent_name, ticker)
        tech_data = gateway.get_technical_data(ticker)
        
        # 2. 合成 Prompt
        prompt_template = self._load_md("Prompt.md")
        methodology = self._load_global_doc("TRADING_METHODOLOGY.md")
        standards = self._load_global_doc("STANDARDS.md")
        
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### 系統標準協定 (System Standards):
        {standards}
        
        ### 全局交易準則 (Prescriptive Methodology):
        {methodology}
        
        ### 當前任務數據:
        Ticker: {ticker}
        Technical Data: {tech_data}
        History context: {history}
        
        ### 具體執行 SOP:
        {prompt_template}
        
        ### 輸出格式特別要求:
        請務必在產出的最後，增加一個標籤區段 `[[SUMMARY]]`，並在其中包含一段超過 200 字的精簡總結（供最終報告摘要使用）。
        分析報告主體內容（不含摘要）必須超過 500 字。
        """
        
        self.log_step(session, "LLM Reasoning", "Requesting technical analysis from LLM Provider...")
        
        # 3. 獲取真實推理結果
        report_text = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的台股技術面分析師，請針對量價、均線與指標進行深度解讀。"
        )

        # 4. 解析輸出 (分離全文與精簡總結)
        if "[[SUMMARY]]" in report_text:
            full_report, summary = report_text.split("[[SUMMARY]]")
            full_report = full_report.strip()
            summary = summary.strip()
        else:
            full_report = report_text
            summary = "Summary generation failed. See full report."

        # 5. 建立輸出物件
        output = AnalystOutput(
            data={"trend": "See report", "momentum": "See report"},
            report=full_report,
            summary=summary,
            source="Gemini-AI" if self.llm.mode == "api" else "Antigravity-Native"
        )

        # 4. 更新 Session
        session.tier1_data.technical = output
        
        # 5. 儲存 Session 與 軌跡
        self.bus.save_session(session)
        self.log_step(session, "Completion", "Technical analysis completed using real LLM reasoning.")
        
        return session

if __name__ == "__main__":
    # 簡單測試
    from shared.models import create_test_session
    
    test_session = create_test_session("1815")
    analyst = TechnicalAnalyst()
    updated_session = analyst.run(test_session)
    print(f"Technical Report: {updated_session.tier1_data.technical.report}")
