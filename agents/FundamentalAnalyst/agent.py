import os
from typing import Dict, Any
from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, AnalystOutput
from shared.data_gateway import gateway

class FundamentalAnalyst(BaseAgent):
    """
    基本面分析師 (Fundamental Analyst)
    負責抓取財務數據並進行估值分析。
    """

    def __init__(self, agents_dir: str = None):
        super().__init__("FundamentalAnalyst", agents_dir)

    def run(self, session: AnalysisSession) -> AnalysisSession:
        self.log_step(session, "Initialization", f"Starting fundamental analysis for {session.metadata.ticker}")
        
        # 1. 檢索歷史經驗與事實 (結合 DataGateway 獲取最新數據)
        history = self.memory_mgr.get_stock_history(self.agent_name, session.metadata.ticker)
        facts = gateway.get_financial_data(session.metadata.ticker)
        # 加上記憶中的事實作為補充
        mem_facts = self.memory_mgr.get_stock_facts(self.agent_name, session.metadata.ticker)
        facts.update({"historical_context": mem_facts})
        
        # 2. 合成 Prompt (結合人格與 SOP)
        prompt_template = self._load_md("Prompt.md")
        standards = self._load_global_doc("STANDARDS.md")
        
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### 系統標準協定 (System Standards):
        {standards}
        
        ### 當前任務數據:
        Ticker: {session.metadata.ticker}
        Facts: {facts}
        History context: {history}
        
        ### 具體執行 SOP:
        {prompt_template}
        
        ### 輸出格式特別要求:
        請務必在產出的最後，增加一個標籤區段 `[[SUMMARY]]`，並在其中包含一段超過 200 字的精簡總結（供最終報告摘要使用）。
        分析報告主體內容（不含摘要）必須超過 500 字。
        """
        
        self.log_step(session, "LLM Reasoning", "Requesting analysis from LLM Provider...")
        
        # 3. 獲取真實推理結果
        report_text = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的台股基本面分析師，請產出結構化、具備深度的投資分析報告。"
        )

        # 4. 解析輸出 (分離全文與精簡總結)
        if "[[SUMMARY]]" in report_text:
            full_report, summary = report_text.split("[[SUMMARY]]")
            full_report = full_report.strip()
            summary = summary.strip()
        else:
            full_report = report_text
            summary = "Summary generation failed. See full report."

        # 5. 封裝結果
        output = AnalystOutput(
            data={
                "profitability": "See detailed report",
                "valuation": "See detailed report"
            },
            report=full_report,
            summary=summary,
            source="Gemini-AI" if self.llm.mode == "api" else "Antigravity-Native"
        )
        
        # 更新 session (Tier 1 數據)
        session.tier1_data.fundamental = output
        
        self.log_step(session, "Completion", "Fundamental analysis completed using real LLM reasoning.")
        return session

if __name__ == "__main__":
    # 測試運行
    from shared.models import create_test_session
    test_session = create_test_session("1815")
    analyst = FundamentalAnalyst()
    updated_session = analyst.run(test_session)
    print(f"Fundamental Report: {updated_session.tier1_data.fundamental.report}")
