import os
from typing import Dict, Any
from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, TraderDecision

class Trader(BaseAgent):
    """
    交易員 (Trader)
    負責將多空辯論結果轉化為具體的交易參數。
    """

    def __init__(self, agents_dir: str = None):
        super().__init__("Trader", agents_dir)

    def run(self, session: AnalysisSession) -> AnalysisSession:
        self.log_step(session, "Decision Making", "Synthesizing debate results into trading strategy using LLM...")
        
        ticker = session.metadata.ticker
        
        # 合成 Prompt
        prompt_template = self._load_md("Prompt.md")
        standards = self._load_global_doc("STANDARDS.md")
        methodology = self._load_global_doc("TRADING_METHODOLOGY.md")
        
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### 系統標準協定 (System Standards):
        {standards}
        
        ### 全局交易準則 (Prescriptive Methodology):
        {methodology}
        
        ### 待決策標的: {ticker}
        
        ### 之前的分析數據 (Tier 1 & Tier 2):
        {session.to_json() if hasattr(session, 'to_json') else "Session data here"}
        
        ### 任務要求:
        {prompt_template}
        
        ### 輸出格式特別要求:
        請務必在產出的最後，增加一個標籤區段 `[[TRADING_PARAMS]]`，並以 JSON 格式提供以下數值（僅提供 JSON 內容）：
        {{
            "recommendation": "BUY/SELL/HOLD",
            "entry_price": 數字,
            "target_price": 數字,
            "stop_loss": 數字,
            "investment_score": 0-100 數字,
            "holding_period": "建議天數/週數"
        }}
        """
        
        # 獲取真實推理結果
        raw_response = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的首席交易官，負責制定最終的投資策略與交易參數。"
        )

        # 解析參數
        import json
        import re
        
        # 提取 JSON 部分
        params = {
            "recommendation": "HOLD",
            "entry_price": 0.0,
            "target_price": 0.0,
            "stop_loss": 0.0,
            "investment_score": 50,
            "holding_period": "N/A"
        }
        
        try:
            json_match = re.search(r"\[\[TRADING_PARAMS\]\]\s*(\{.*?\})", raw_response, re.DOTALL)
            if json_match:
                extracted_params = json.loads(json_match.group(1))
                params.update(extracted_params)
        except Exception as e:
            self.log_event("Error", f"Failed to parse trading params: {e}")

        # 移除標籤區段以獲得純文字總述
        logic_summary = raw_response.split("[[TRADING_PARAMS]]")[0].strip()

        decision = TraderDecision(
            recommendation=params["recommendation"],
            entry_price=float(params["entry_price"]),
            target_price=float(params["target_price"]),
            stop_loss=float(params["stop_loss"]),
            rr_ratio=0.0, # 可後續計算
            investment_score=int(params["investment_score"]),
            holding_period=params["holding_period"],
            position_size="Standard",
            logic_summary=logic_summary
        )

        session.tier3_synthesis.trader = decision
        
        self.log_step(session, "Decision Complete", f"Recommendation: {decision.recommendation} at {decision.entry_price} (using real LLM)")
        return session

if __name__ == "__main__":
    from shared.models import create_test_session
    test_session = create_test_session("2330")
    agent = Trader()
    test_session = agent.run(test_session)
    print(f"Final Recommendation: {test_session.tier3_synthesis.trader.recommendation}")
