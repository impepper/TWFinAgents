import os
from shared.models import AnalysisSession
from agents.Trader.agent import Trader
from agents.RiskManager.agent import RiskManager

class SynthesisEngine:
    """
    合成引擎 (Synthesis Engine)
    負責執行交易決策與風險控管流程。
    """

    def __init__(self, agents_dir: str = None):
        self.trader = Trader(agents_dir)
        self.risk_manager = RiskManager(agents_dir)

    def run_synthesis(self, session: AnalysisSession) -> AnalysisSession:
        """
        執行 Tier 3 合成流程
        """
        print("--- [Synthesis Engine] Step 1: Trading Decision ---")
        session = self.trader.run(session)
        
        print("--- [Synthesis Engine] Step 2: Risk Audit ---")
        session = self.risk_manager.run(session)
        
        print("[DONE] [Synthesis Engine] Synthesis completed.")
        return session

if __name__ == "__main__":
    from shared.models import create_test_session
    test_session = create_test_session("2330")
    engine = SynthesisEngine()
    session = engine.run_synthesis(test_session)
    print(f"Final Status: {session.tier3_synthesis.risk_manager.status}")
