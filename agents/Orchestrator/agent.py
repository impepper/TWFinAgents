import os
import asyncio
from typing import Tuple
from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, create_test_session
from shared.tier1_engine import Tier1Engine
from shared.debate_engine import DebateEngine
from shared.synthesis_engine import SynthesisEngine
from shared.report_generator import ReportGenerator

class Orchestrator(BaseAgent):
    """
    總管代理人 (Orchestrator Agent)
    負責完整工作流的編排與執行。
    """

    def __init__(self, agents_dir: str = None):
        super().__init__("Orchestrator", agents_dir)
        self.tier1_engine = Tier1Engine()
        self.debate_engine = DebateEngine()
        self.synthesis_engine = SynthesisEngine()
        self.report_generator = ReportGenerator()

    def run(self, session: AnalysisSession, output_dir: str = "reports") -> AnalysisSession:
        """
        執行完整的三層分析流程
        """
        self.log_step(session, "Workflow Start", f"Starting full pipeline for {session.metadata.ticker}")
        
        # 1. Tier 1
        print("[Orchestrator] Step 1: Gathering Expert Data...")
        session = self.tier1_engine.run_all(session)
        
        # 2. Tier 2
        print("[Orchestrator] Step 2: Initiating Adversarial Debate...")
        session = self.debate_engine.run_debate(session)
        
        # 3. Tier 3
        print("[Orchestrator] Step 3: Synthesis and Risk Audit...")
        session = self.synthesis_engine.run_synthesis(session)
        
        # 4. Reports
        print("[Orchestrator] Step 4: Generating Formal Reports...")
        md_path = self.report_generator.save_report(session, output_dir=output_dir)
        
        # 生成產業觀察報告
        industry_name = "相關產業" # 預設值
        # 注意：IndustryOutput 結構目前沒有 .data 屬性，我們從 summary 或 report 中提取，或者未來擴展模型
        # 目前暫時維持為相關產業，直到數據採集層能正確解析產業別
        ind_report_content = session.tier1_data.industry.report
        ind_path = self.report_generator.save_industry_report(
            ticker=session.metadata.ticker,
            industry_name=industry_name,
            report_content=ind_report_content,
            output_dir=output_dir
        )
        
        # 5. 觸發 PDF 轉換
        print("[Orchestrator] Step 5: Converting to PDF...")
        self.report_generator.convert_to_pdf(md_path)
        self.report_generator.convert_to_pdf(ind_path)
        
        self.log_step(session, "Workflow End", f"Analysis completed. Reports saved to {output_dir}")
        return session

    async def run_from_ticker(self, ticker: str, output_dir: str = "reports") -> Tuple[str, str]:
        """
        CLI 專用進入點
        """
        session = create_test_session(ticker)
        session = self.run(session, output_dir=output_dir)
        
        # 取得儲存路徑
        date_str = session.metadata.timestamp.split('T')[0].replace("-", "")
        md_path = os.path.join(output_dir, f"投資建議_{ticker}_{date_str}.md")
        
        # 產業觀察報告的名稱
        industry_name = "相關產業"
        ind_path = os.path.join(output_dir, f"產業觀察_{ticker}_{industry_name}_{date_str}.md")
        
        return md_path, ind_path

    def log_event(self, event_type: str, message: str):
        """
        紀錄執行事件 (不使用 Emoji 以保持兼容)
        """
        print(f"[{event_type}] {message}")

if __name__ == "__main__":
    import sys
    async def main():
        ticker = sys.argv[1] if len(sys.argv) > 1 else "2330"
        orc = Orchestrator()
        print(f"[Orchestrator] Starting analysis for ticker: {ticker}")
        await orc.run_from_ticker(ticker)
    
    asyncio.run(main())
