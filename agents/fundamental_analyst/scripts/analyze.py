import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import FundamentalReport, Stance

def analyze_fundamentals(sid: str, company_data: Dict[str, Any]) -> FundamentalReport:
    """
    基本面指標解析
    評估 ROE, EPS, 營收年增率等核心指標
    """
    # --- Thinking Phase ---
    # In Antigravity context, this thinking process is guided by Sequential Thinking MCP.
    # Below we simulate the output indicators.
    eps_ttm = company_data.get("eps_ttm", company_data.get("trailingEps", 0.0))
    # Standardize types
    try:
        eps_ttm = float(eps_ttm)
    except (ValueError, TypeError):
        eps_ttm = 0.0
        
    growth_rate = company_data.get("growth_rate", company_data.get("earningsGrowth", 0.0))
    try:
        growth_rate = float(growth_rate) * 100 if float(growth_rate) < 1 else float(growth_rate)
    except (ValueError, TypeError):
        growth_rate = 0.0
        
    current_price = company_data.get("current_price", company_data.get("currentPrice", 0.0))
    try:
        current_price = float(current_price)
    except (ValueError, TypeError):
        current_price = 0.0
    
    # 葛拉漢公式計算
    # V = EPS * (8.5 + 2g)
    intrinsic_value = eps_ttm * (8.5 + 2 * growth_rate)
    
    # 防禦型調整
    mispricing_pct = 0.0
    if intrinsic_value > 0:
        mispricing_pct = ((intrinsic_value - current_price) / current_price) * 100

    # 判定姿態
    stance = Stance.HOLD
    key_positives = []
    key_risks = []
    
    roe = company_data.get("roe", 0.0)
    rev_growth = company_data.get("revenue_growth", company_data.get("revenueGrowth", 0.0))
    try:
        rev_growth = float(rev_growth) * 100 if float(rev_growth) < 1 else float(rev_growth)
    except (ValueError, TypeError):
        rev_growth = 0.0
    
    if roe > 15:
        key_positives.append(f"獲利能力優異 (ROE: {roe}%)")
    if rev_growth > 15:
        key_positives.append(f"營收動能強勁 (YOY: {rev_growth}%)")
    
    # 安全邊際判定 (Margin of Safety)
    if mispricing_pct > 30:
        stance = Stance.STRONG_BUY
        key_positives.append(f"具有高度安全邊際 ({mispricing_pct:.1f}%)")
    elif mispricing_pct > 15:
        stance = Stance.BUY
        key_positives.append(f"具有一定安全邊際 ({mispricing_pct:.1f}%)")
    elif mispricing_pct < -20:
        stance = Stance.SELL
        key_risks.append(f"股價顯著高估，溢價 {abs(mispricing_pct):.1f}%")

    thoughts = (
        f"1. 數據審查：股票代碼={sid}, EPS(TTM)={eps_ttm}, 預估成長率={growth_rate}%, 當前市價={current_price}。\n"
        f"2. 內在價值演算：基於 Graham 公式 V = EPS * (8.5 + 2g)，計算出 {sid} 的內在價值約為 {intrinsic_value:.2f}。\n"
        f"3. 估值判斷：現價與內在價值之比顯示安全邊際為 {mispricing_pct:.1f}%。根據規範，{stance.value} 姿態已確認。"
    )

    report = FundamentalReport(
        sid=sid,
        company_name=company_data.get("name", sid),
        analysis_date=datetime.now().isoformat(),
        roe=roe,
        eps_ttm=eps_ttm,
        revenue_yoy_growth=rev_growth,
        intrinsic_value_estimate=float(intrinsic_value),
        current_price=float(current_price),
        mispricing_pct=float(mispricing_pct),
        stance=stance,
        key_positives=key_positives,
        key_risks=key_risks,
        summary=f"基本面評估：{sid} 的 Graham 內在價值為 {intrinsic_value:.2f}。現價 {current_price}，安全邊際為 {mispricing_pct:.1f}%。建議姿態為 {stance.value}。",
        thoughts=thoughts
    )
    
    return report

if __name__ == "__main__":
    try:
        input_data = json.load(sys.stdin)
        sid = input_data.get("sid", "UNKNOWN")
        data = input_data.get("data", {})
        
        if not data:
            print(json.dumps({"error": "No fundamental data provided"}))
            sys.exit(1)
            
        result = analyze_fundamentals(sid, data)
        print(json.dumps(result.__dict__, default=str, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
