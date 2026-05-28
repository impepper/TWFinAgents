import os
import asyncio
import logging
from typing import Tuple, List, Dict, Any
from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, create_test_session
from shared.tier1_engine import Tier1Engine
from shared.debate_engine import DebateEngine
from shared.synthesis_engine import SynthesisEngine
from shared.report_generator import generator

logger = logging.getLogger(__name__)

class Orchestrator(BaseAgent):
    """
    總管代理人 (Orchestrator Agent) - V2 統一調度版
    負責 V1 (個股深研) 與 V2 (市場掃描) 的判斷與分流。
    """

    def __init__(self, agents_dir: str = None):
        super().__init__("Orchestrator", agents_dir)
        self.tier1_engine = Tier1Engine()
        self.debate_engine = DebateEngine()
        self.synthesis_engine = SynthesisEngine()

    def run(self, session: AnalysisSession) -> AnalysisSession:
        if session.metadata.ticker and session.metadata.ticker.lower() != "scan":
            return self._run_v1(session)
        return session

    def _run_v1(self, session: AnalysisSession) -> AnalysisSession:
        ticker = session.metadata.ticker
        self.log_step(session, "V1 Workflow", f"Starting standardized research for {ticker}")
        
        # 1. Tier 1 - 專家數據採集
        session = self.tier1_engine.run_all(session)
        
        # 2. Tier 2 - 對抗式辯論
        session = self.debate_engine.run_debate(session)
        
        # 3. Tier 3 - 決策合成
        session = self.synthesis_engine.run_synthesis(session)
        
        # 4. 統一報告組裝 (V2 流程導入)
        # 生成投資建議報告
        tag_inv = generator.assemble_investment_report(session)
        print(tag_inv) # 輸出 PDF 標籤
        
        # 生成產業觀察報告
        ind_content = session.tier1_data.industry.report
        industry_map = {
            "COHR": "科學與技術儀器",
            "NVDA": "半導體與AI加速器",
            "VST": "獨立電力與再生能源生產商"
        }
        industry_name = industry_map.get(ticker.upper(), "相關產業")
        
        tag_ind = generator.assemble_industry_observation(
            ticker=ticker,
            industry_name=industry_name,
            content=ind_content
        )
        print(tag_ind) # 輸出 PDF 標籤
        
        return session

    def run_v2(self, strategy_name: str = "turnaround") -> str:
        from strategies.turnaround_strategy import TurnaroundStrategy
        from agents.SectorAnalyst.researcher import SectorAnalyst
        
        print(f"\n[Orchestrator] Starting V2 Market Scan (Strategy: {strategy_name})")
        
        ts = TurnaroundStrategy()
        candidates = ts.filter(None)
        
        ir = SectorAnalyst()
        sectors = ir.analyze_candidates(candidates)
        
        tag = generator.assemble_potential_report(candidates, sectors)
        return tag

    async def dispatch(self, ticker: str = None, mode: str = "auto"):
        if ticker and mode != "scan":
            print(f"[Orchestrator] Dispatching to V1: Standardized Deep Research for {ticker}")
            session = create_test_session(ticker)
            self.run(session)
        else:
            print(f"[Orchestrator] Dispatching to V2: Market Strategic Scan")
            tag = self.run_v2()
            print(tag)

if __name__ == "__main__":
    import sys
    async def main():
        orc = Orchestrator()
        arg = sys.argv[1] if len(sys.argv) > 1 else None
        
        if arg and (arg.isdigit() or (len(arg) >= 4 and arg[:4].isdigit())):
            await orc.dispatch(ticker=arg)
        else:
            await orc.dispatch(mode="scan")
    
    asyncio.run(main())
