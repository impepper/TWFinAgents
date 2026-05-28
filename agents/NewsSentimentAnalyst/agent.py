import os
import json
from datetime import datetime
from typing import Dict, Any, Optional

from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, SentimentOutput
from shared.data_gateway import gateway

class NewsSentimentAnalyst(BaseAgent):
    """
    台股新聞與情緒分析師 Agent。
    負責新聞抓取、情緒量化及供應鏈聯想分析。
    """
    
    def __init__(self, agents_dir: Optional[str] = None):
        super().__init__("NewsSentimentAnalyst", agents_dir)

    def run(self, session: AnalysisSession) -> AnalysisSession:
        """
        執行新聞情緒分析流程。
        """
        ticker = session.metadata.ticker
        self.log_step(session, "Initialization", f"Running NewsSentimentAnalyst for {ticker}...")

        # 1. 檢索最新新聞與情緒 (由 DataGateway 供應)
        news_data = gateway.get_news_sentiment(ticker)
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
        Latest News Context: {news_data}
        Known Facts: {facts}
        
        ### 具體執行 SOP:
        {prompt_template}
        
        ### 輸出格式特別要求:
        請務必在產出的最後，增加一個標籤區段 `[[SUMMARY]]`，並在其中包含一段超過 200 字的精簡總結（供最終報告摘要使用）。
        分析報告主體內容（不含摘要）必須超過 500 字。
        """
        
        self.log_step(session, "LLM Reasoning", "Scanning news and social sentiment using LLM...")
        
        # 3. 獲取真實推理結果
        report_text = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的輿情分析師，請針對新聞、社群與法人報告進行情緒量化分析。"
        )

        # 4. 解析輸出 (分離全文與精簡總結)
        if "[[SUMMARY]]" in report_text:
            full_report, summary = report_text.split("[[SUMMARY]]")
            full_report = full_report.strip()
            summary = summary.strip()
        else:
            full_report = report_text
            summary = "Summary generation failed. See full report."

        # 5. 封裝輸出
        output = SentimentOutput(
            score=0.5, # 預設中性，由 LLM 決定
            key_events=["See report"],
            report=full_report,
            summary=summary
        )

        # 6. 更新 Session
        session.tier1_data.news_sentiment = output
        
        # 6. 儲存與記錄
        self.bus.save_session(session)
        self.log_step(session, "Completion", "News sentiment analysis completed using real LLM reasoning.")
        
        return session

    def _fetch_mock_news(self, ticker: str) -> str:
        return f"Mock news content for {ticker}: Positive earnings outlook, high PTT sentiment..."
