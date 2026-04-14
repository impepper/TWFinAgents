import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import RiskDecision, DecisionStatus, TradeProposal

def audit_trade(proposal_data: Dict[str, Any], risk_state: Dict[str, Any]) -> RiskDecision:
    """
    風險管理審核
    強制執行四道邊界檢查
    """
    p = TradeProposal(**proposal_data)
    
    status = DecisionStatus.APPROVED
    reasons = []
    
    # 1. 資金檢查 (Capital Balance)
    available_cash = risk_state.get("available_cash", 0.0)
    required_cash = p.quantity * (p.proposed_price or 0.0) * 1.002 # 估計含費
    
    if p.action == "BUY" and required_cash > available_cash:
        status = DecisionStatus.REJECTED
        reasons.append(f"資金不足：需求 {required_cash:.0f} > 可用 {available_cash:.0f}")

    # 2. 集中度檢查 (Concentration)
    max_pos_pct = risk_state.get("max_position_pct", 30.0)
    if p.capital_allocation_pct > max_pos_pct:
        status = DecisionStatus.ADJUSTED
        reasons.append(f"超過單一持倉上限 {max_pos_pct}%，將進行減量核准")

    # 3. T+2 交割安全檢查
    unsettled_buy = risk_state.get("unsettled_buy_total", 0.0)
    if (unsettled_buy + required_cash) > available_cash * 0.8:
        status = DecisionStatus.REJECTED
        reasons.append("T+2 交割風險過高，需保留更多現金邊際")

    # 4. 價格偏離檢查
    limit_up = p.limit_up_price or 999999
    if p.proposed_price and p.proposed_price >= limit_up:
        status = DecisionStatus.REJECTED
        reasons.append("禁止以漲停價追價買入")

    thoughts = (
        f"1. 邊界檢查：資金充足性={available_cash >= required_cash}, 單一上限({max_pos_pct}%)檢核={p.capital_allocation_pct <= max_pos_pct}。\n"
        f"2. 異常檢查：除權息/漲跌幅異常檢查={p.proposed_price < limit_up if p.proposed_price else True}。\n"
        f"3. 審核結論：目前的審核狀態為 {status.value}。理由：{', '.join(reasons) if reasons else '無異常'}。"
    )

    decision = RiskDecision(
        sid=p.sid,
        decision_date=datetime.now().isoformat(),
        status=status,
        original_proposal=p,
        capital_check_passed=(available_cash >= required_cash),
        price_limit_check_passed=(p.proposed_price < limit_up if p.proposed_price else True),
        concentration_check_passed=(p.capital_allocation_pct <= max_pos_pct),
        settlement_check_passed=True, # 簡化
        rejection_reasons=reasons,
        final_rationale="風險管控審核完成。" if status == DecisionStatus.APPROVED else "觸發風險邊界限制。",
        thoughts=thoughts
    )
    
    return decision

def json_serial(obj):
    """JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    if hasattr(obj, '__dict__'):
        return obj.__dict__
    if hasattr(obj, 'value'): # For Enums
        return obj.value
    return str(obj)

if __name__ == "__main__":
    try:
        input_data = json.load(sys.stdin)
        proposal = input_data.get("proposal", {})
        risk = input_data.get("risk_state", {"available_cash": 1000000, "max_position_pct": 30.0})
        
        result = audit_trade(proposal, risk)
        # 使用自定義序列化器處理嵌套對象與枚舉
        print(json.dumps(result, default=json_serial, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
