import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import TradeProposal, Stance, RiskLevel

def generate_proposal(sid: str, debate_res: Dict[str, Any], portfolio_state: Dict[str, Any]) -> TradeProposal:
    """
    交易決策邏輯
    """
    consensus = debate_res.get("final_consensus", "HOLD")
    bull_score = debate_res.get("bullish_score", 0.0)
    bear_score = debate_res.get("bearish_score", 0.0)
    
    cash = portfolio_state.get("available_cash", 0.0)
    
    action = "HOLD"
    quantity = 0
    allocation_pct = 0.0
    risk_level = RiskLevel.MEDIUM
    
    if consensus == "BUY" or (bull_score > 8 and bull_score > bear_score + 2):
        action = "BUY"
        # 簡單邏輯：根據得分決定配比 (5% - 20%)
        allocation_pct = min(20.0, max(5.0, (bull_score - 5) * 4))
        # 假設價格 (實際應從技術報告獲取)
        price = portfolio_state.get("current_prices", {}).get(sid, 100.0)
        # 台股以 1000 股為單位
        proposed_spend = cash * (allocation_pct / 100)
        quantity = int(proposed_spend / (price * 1.001425)) # 含手續費
        quantity = (quantity // 1000) * 1000 # 湊整張
        
        if quantity == 0 and proposed_spend > price:
            quantity = 1000 # 至少買一張
            
    elif consensus == "SELL" or bear_score > 8:
        current_holding = portfolio_state.get("holdings", {}).get(sid, 0)
        if current_holding > 0:
            action = "SELL"
            quantity = current_holding
            allocation_pct = 0.0

    proposal = TradeProposal(
        sid=sid,
        proposal_date=datetime.now().isoformat(),
        action=action,
        quantity=quantity,
        capital_allocation_pct=allocation_pct,
        risk_level=risk_level,
        rationale=f"基於辯論共識 {consensus} 與得分 (Bull:{bull_score}/Bear:{bear_score})。分配比例 {allocation_pct}%。"
    )
    
    return proposal

if __name__ == "__main__":
    try:
        input_data = json.load(sys.stdin)
        sid = input_data.get("sid", "UNKNOWN")
        debate = input_data.get("debate", {})
        portfolio = input_data.get("portfolio", {"available_cash": 1000000, "holdings": {}})
        
        result = generate_proposal(sid, debate, portfolio)
        print(json.dumps(result.__dict__, default=str, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
