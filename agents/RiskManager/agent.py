import os
from typing import Dict, Any
from shared.base_agent import BaseAgent
from shared.models import AnalysisSession, RiskManagerDecision, RiskAuditDetails

class RiskManager(BaseAgent):
    """
    風險控管長 (RiskManager)
    負責最終交易審核與 4 階段風險評估。
    """

    def __init__(self, agents_dir: str = None):
        super().__init__("RiskManager", agents_dir)

    def run(self, session: AnalysisSession) -> AnalysisSession:
        self.log_step(session, "Risk Audit", "Executing 4-stage risk audit framework using LLM...")
        
        trader_decision = session.tier3_synthesis.trader
        
        # 合成 Prompt
        prompt_template = self._load_md("Prompt.md")
        standards = self._load_global_doc("STANDARDS.md")
        architecture = self._load_global_doc("ARCHITECTURE.md")
        
        full_prompt = f"""
        {self.soul}
        {self.identity}
        
        ### 系統標準協定 (System Standards):
        {standards}
        
        ### 系統架構定義 (Architecture Specs):
        {architecture}
        
        ### 擬議交易決策 (Proposed Trade):
        {trader_decision.to_json() if hasattr(trader_decision, 'to_json') else str(trader_decision)}
        
        ### 之前的分析數據:
        {session.to_json() if hasattr(session, 'to_json') else "Session data here"}
        
        ### 任務要求:
        {prompt_template}
        
        ### 輸出格式特別要求:
        請務必在產出的最後，增加一個標籤區段 `[[RISK_PARAMS]]`，並以 JSON 格式提供以下數值（僅提供 JSON 內容）：
        {{
            "status": "APPROVED/REJECTED/CONDITIONALLY_APPROVED",
            "risk_level": "LOW/MEDIUM/HIGH/EXTREME",
            "veto_reasons": ["原因1", "原因2"],
            "mitigation_advice_summary": "簡短的一句話對沖建議"
        }}
        """
        
        # 獲取真實推理結果
        raw_response = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的首席風險官 (CRO)，負責對所有交易進行最嚴苛的壓力測試與風險審核。"
        )

        # 解析參數
        import json
        import re
        
        params = {
            "status": "REJECTED",
            "risk_level": "HIGH",
            "veto_reasons": ["Parsing failed"],
            "mitigation_advice_summary": "N/A"
        }
        
        try:
            json_match = re.search(r"\[\[RISK_PARAMS\]\]\s*(\{.*?\})", raw_response, re.DOTALL)
            if json_match:
                extracted_params = json.loads(json_match.group(1))
                params.update(extracted_params)
        except Exception as e:
            self.log_event("Error", f"Failed to parse risk params: {e}")

        # 模擬 4 階段審核細節
        audit_details = RiskAuditDetails(
            liquidity_check="詳見全文審核內容",
            volatility_check="詳見全文審核內容",
            event_risk="詳見全文審核內容"
        )
        
        # 移除標籤區段以獲得純文字總述
        mitigation_advice = raw_response.split("[[RISK_PARAMS]]")[0].strip()

        decision = RiskManagerDecision(
            status=params["status"],
            risk_level=params["risk_level"],
            audit_details=audit_details,
            veto_reasons=params["veto_reasons"],
            mitigation_advice=mitigation_advice
        )

        session.tier3_synthesis.risk_manager = decision
        
        self.log_step(session, "Audit Complete", f"Status: {decision.status}, Risk: {decision.risk_level} (using real LLM)")
        return session

if __name__ == "__main__":
    from shared.models import create_test_session, TraderDecision
    test_session = create_test_session("2330")
    test_session.tier3_synthesis.trader = TraderDecision(rr_ratio=5.75)
    
    agent = RiskManager()
    test_session = agent.run(test_session)
    print(f"Audit Status: {test_session.tier3_synthesis.risk_manager.status}")
