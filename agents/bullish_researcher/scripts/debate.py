import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import ResearchArgument, ResearchDebate, Stance

def generate_bullish_argument(sid: str, reports: Dict[str, Any], round_num: int = 1, history: List[Dict[str, Any]] = None) -> ResearchArgument:
    """
    看漲研究員論點生成 - 支援多輪對辯
    """
    f_rep = reports.get("fundamental", {})
    t_rep = reports.get("technical", {})
    s_rep = reports.get("sentiment", {})

    # 基礎證據
    key_evidence = [
        f"內在價值估計為 {f_rep.get('intrinsic_value_estimate', 0):.2f}，具有安全邊際",
        f"技術面波浪階段：{t_rep.get('wave_stage', '穩定盤整')}",
        f"箱底支撐 {t_rep.get('box_support', 0)} 展現強勁防禦性",
        f"新聞情緒正面 ({s_rep.get('overall_sentiment_score', 0):.2f})"
    ]
    
    # 根據回合與歷史調整論點
    thesis = f"基於基本面定價錯誤與技術面支撐，{sid} 具備顯著的上行潛力。"
    if round_num > 1 and history:
        # 尋找最近一輪空方的論點進行反制
        last_bear_arg = next((h for h in reversed(history) if h['agent'] == 'bearish'), None)
        if last_bear_arg:
            thesis = f"針對空方提到的風險，我方認為數據顯示其已被過度反應，且箱底支撐依然穩固。"
            key_evidence.append(f"反駁空方：即便對方提到 RSI 超買，但波浪位階顯示目前仍在主升段起始點。")

    # 基於信號強度計算信心指數
    confidence = 0.5 + (0.1 * round_num) # 隨著回合數增加，信心度受壓測試後微調
    if f_rep.get("mispricing_pct", 0) > 20: confidence += 0.1
    if s_rep.get("overall_sentiment_score", 0) > 0.3: confidence += 0.1
    
    thoughts = (
        f"多方思考：第 {round_num} 輪。目前的核型論點是「{thesis}」。\n"
        f"證據支持點數：{len(key_evidence)}。信心指數設定為 {confidence:.2f}。"
    )

    arg = ResearchArgument(
        stance="BULLISH",
        thesis=thesis,
        key_evidence=key_evidence,
        confidence=min(0.95, confidence),
        thoughts=thoughts
    )
    
    return arg

if __name__ == "__main__":
    try:
        input_data = json.load(sys.stdin)
        sid = input_data.get("sid", "UNKNOWN")
        reports = input_data.get("reports", {})
        round_num = input_data.get("round", 1)
        history = input_data.get("history", [])
        
        result = generate_bullish_argument(sid, reports, round_num, history)
        print(json.dumps(result.__dict__, default=str, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
