import os
from typing import Dict, Any
from shared.models import AnalysisSession
from agents.BullishResearcher.agent import BullishResearcher
from agents.BearishResearcher.agent import BearishResearcher

class DebateEngine:
    """
    辯論引擎 (Debate Engine)
    負責協調多頭與空頭研究員進行兩輪攻防。
    """

    def __init__(self, agents_dir: str = None):
        self.bull = BullishResearcher(agents_dir)
        self.bear = BearishResearcher(agents_dir)

    def run_debate(self, session: AnalysisSession) -> AnalysisSession:
        """
        執行兩輪辯論
        """
        # Round 1: Standpoint
        print("--- [Debate Engine] Round 1: Standpoint ---")
        session = self.bull.run(session)
        session = self.bear.run(session)
        
        # Round 2: Rebuttal
        print("--- [Debate Engine] Round 2: Rebuttal ---")
        session = self.bull.run(session)
        session = self.bear.run(session)
        
        print("[DONE] [Debate Engine] Debate completed.")
        return session

if __name__ == "__main__":
    from shared.models import create_test_session
    test_session = create_test_session("2330")
    engine = DebateEngine()
    updated_session = engine.run_debate(test_session)
    
    print(f"\n[FINAL DEBATE RESULTS]")
    print(f"R1 Bull: {updated_session.tier2_debate.round_1.bull_thesis[:50]}...")
    print(f"R1 Bear: {updated_session.tier2_debate.round_1.bear_antithesis[:50]}...")
    print(f"R2 Bull: {updated_session.tier2_debate.round_2.bull_rebuttal[:50]}...")
    print(f"R2 Bear: {updated_session.tier2_debate.round_2.bear_rebuttal[:50]}...")
