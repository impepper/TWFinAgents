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
    # 提取指標 (這部分假設 MCP Server 返回的格式)
    # 實際上 twstock 可能只提供股價，財務指標可能需要從 yfinance 或其他 API 獲取
    # 這裡實作邏輯架構
    
    roe = company_data.get("roe", 0.0)
    eps_ttm = company_data.get("eps_ttm", 0.0)
    rev_yoy = company_data.get("revenue_yoy", 0.0)
    current_price = company_data.get("current_price", 0.0)
    
    # 簡單的內在價值估算：EPS * (8.5 + 2 * 預期成長率) -> Graham Formula 簡化版
    growth_rate = max(0, rev_yoy / 100)
    intrinsic_value = eps_ttm * (8.5 + 2 * (growth_rate * 100))
    
    mispricing = 0.0
    if intrinsic_value > 0:
        mispricing = ((intrinsic_value - current_price) / intrinsic_value) * 100

    # 判定姿態
    stance = Stance.HOLD
    key_positives = []
    key_risks = []
    
    if roe > 15:
        key_positives.append(f"高 ROE ({roe}%) 展現優異獲利能力")
    if rev_yoy > 20:
        key_positives.append(f"強勁營收成長 ({rev_yoy}%)")
    
    if mispricing > 20:
        stance = Stance.STRONG_BUY
    elif mispricing > 5:
        stance = Stance.BUY
    elif mispricing < -10:
        stance = Stance.SELL
        key_risks.append("目前股價似乎已高於估計內在價值")

    report = FundamentalReport(
        sid=sid,
        company_name=company_data.get("name", sid),
        analysis_date=datetime.now().isoformat(),
        roe=roe,
        eps_ttm=eps_ttm,
        revenue_yoy_growth=rev_yoy,
        intrinsic_value_estimate=float(intrinsic_value),
        current_price=float(current_price),
        mispricing_pct=float(mispricing),
        stance=stance,
        key_positives=key_positives,
        key_risks=key_risks,
        summary=f"基本面評估：{sid} 的估計價值為 {intrinsic_value:.2f}，相較現價 {current_price} 呈現 {mispricing:.1f}% 的偏差。"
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
