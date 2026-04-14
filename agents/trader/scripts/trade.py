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
    交易決策邏輯 - 整合箱型理論與波浪理論目標
    """
    consensus = debate_res.get("final_consensus", "HOLD")
    bull_score = debate_res.get("bullish_score", 0.0)
    bear_score = debate_res.get("bearish_score", 0.0)
    
    # 從技術報告獲取箱型與波浪目標
    t_rep = debate_res.get("technical_report", {}) # 假設這是在 debate_res 中傳入的
    if not t_rep and "technical_summary" in debate_res:
         # 如果沒有完整報告，嘗試從彙整結果找 (這裡為了魯棒性，通常 orchestrator 會傳完整 reports)
         pass

    cash = portfolio_state.get("available_cash", 0.0)
    current_price = portfolio_state.get("current_prices", {}).get(sid, 100.0)
    
    action = "HOLD"
    quantity = 0
    allocation_pct = 0.0
    risk_level = RiskLevel.MEDIUM
    
    # 設置箱型理論目標
    stop_loss = t_rep.get("stop_loss") or (current_price * 0.93)
    take_profit = t_rep.get("take_profit") or (current_price * 1.15)
    
    if consensus == "BUY" or (bull_score > 8 and bull_score > bear_score + 2):
        action = "BUY"
        # 根據得分決定配比 (5% - 20%)
        allocation_pct = min(20.0, max(5.0, (bull_score - 5) * 4))
        
        # 台股以 1000 股為單位
        proposed_spend = cash * (allocation_pct / 100)
        quantity = int(proposed_spend / (current_price * 1.001425)) # 含手續費
        quantity = (quantity // 1000) * 1000 # 湊整張
        
        if quantity == 0 and proposed_spend > current_price * 1000:
            quantity = 1000 
            
    elif consensus == "SELL" or bear_score > 8:
        current_holding = portfolio_state.get("holdings", {}).get(sid, 0)
        if current_holding > 0:
            action = "SELL"
            quantity = current_holding
            allocation_pct = 0.0

    thoughts = (
        f"1. 決策依據：辯論共識={consensus}, 多方得分={bullish_score:.1f}, 空方得分={bearish_score:.1f}。\n"
        f"2. 資金計算：可用資金={cash}, 預計分配={allocation_pct}%, 計算得出股數={quantity}。\n"
        f"3. 防禦設定：根據箱體支撐位設定停損於 {stop_loss}。"
    )

    proposal = TradeProposal(
        sid=sid,
        proposal_date=datetime.now().isoformat(),
        action=action,
        quantity=quantity,
        proposed_price=current_price,
        capital_allocation_pct=allocation_pct,
        risk_level=risk_level,
        stop_loss_price=stop_loss,
        take_profit_price=take_profit,
        rationale=f"整合辯論共識({consensus})與技術面 Box/Wave 目標。停損位設於 {stop_loss}，停利位設於 {take_profit}。",
        thoughts=thoughts
    )
    
    return proposal

if __name__ == "__main__":
    try:
        input_data = json.load(sys.stdin)
        sid = input_data.get("sid", "UNKNOWN")
        debate = input_data.get("debate", {})
        portfolio = input_data.get("portfolio", {"available_cash": 1000000, "holdings": {}, "current_prices": {}})
        
        # 確保當前價格存在
        if sid not in portfolio.get("current_prices", {}):
            portfolio["current_prices"][sid] = debate.get("technical_report", {}).get("current_price", 100.0)

        result = generate_proposal(sid, debate, portfolio)
        
        # 轉為字典輸出
        res_dict = result.__dict__
        # enum 轉 string
        if isinstance(res_dict.get("risk_level"), RiskLevel):
            res_dict["risk_level"] = res_dict["risk_level"].value
            
        print(json.dumps(res_dict, default=str, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
