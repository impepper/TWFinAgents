import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import ResearchArgument, ResearchDebate, Stance

def conduct_debate(sid: str, reports: Dict[str, Any]) -> ResearchDebate:
    """
    研究員辯論邏輯 (模擬對抗性思考)
    """
    f_rep = reports.get("fundamental", {})
    t_rep = reports.get("technical", {})
    s_rep = reports.get("sentiment", {})

    # 看漲研究員論點
    bull_arg = ResearchArgument(
        stance="BULLISH",
        thesis=f"基於基本面估值偏低 ({f_rep.get('mispricing_pct', 0):.1f}%) 與技術面突破預期。",
        key_evidence=[
            f"內在價值估計為 {f_rep.get('intrinsic_value_estimate', 0):.2f}",
            f"技術面波浪處於 {t_rep.get('wave_stage', '未知')}",
            f"新聞情緒偏暖 ({s_rep.get('overall_sentiment_score', 0):.2f})"
        ],
        confidence=0.7
    )

    # 看跌研究員論點
    bear_arg = ResearchArgument(
        stance="BEARISH",
        thesis=f"雖然估值有空間，但需警惕技術面支撐失效與市場潛在風險。",
        key_evidence=[
            f"箱底支撐位於 {t_rep.get('box_support', 0)}，若跌破則結構破壞",
            "需注意 T+2 交割資金壓力",
            f"新聞中提到的風險關鍵字: {', '.join(s_rep.get('bearish_factors', []))}"
        ],
        confidence=0.4
    )

    # 計算共識
    bull_score = 5 + (f_rep.get("mispricing_pct", 0) / 10) + (s_rep.get("overall_sentiment_score", 0) * 2)
    bear_score = 5 - (s_rep.get("overall_sentiment_score", 0) * 1)
    
    consensus = Stance.HOLD
    if bull_score > 7 and bull_score > bear_score + 2:
        consensus = Stance.BUY
    elif bear_score > 7:
        consensus = Stance.SELL

    debate = ResearchDebate(
        sid=sid,
        debate_date=datetime.now().isoformat(),
        bullish_arguments=[bull_arg],
        bearish_arguments=[bear_arg],
        final_consensus=consensus,
        bullish_score=float(bull_score),
        bearish_score=float(bear_score),
        fundamental_summary=f_rep.get("summary", ""),
        technical_summary=t_rep.get("summary", ""),
        sentiment_summary=s_rep.get("summary", "")
    )
    
    return debate

if __name__ == "__main__":
    try:
        input_data = json.load(sys.stdin)
        sid = input_data.get("sid", "UNKNOWN")
        reports = input_data.get("reports", {})
        
        result = conduct_debate(sid, reports)
        print(json.dumps(result.__dict__, default=lambda o: o.__dict__ if hasattr(o, '__dict__') else str(o), ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
