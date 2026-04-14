import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import ResearchArgument, ResearchDebate, Stance

def generate_bearish_argument(sid: str, reports: Dict[str, Any], round_num: int = 1, history: List[Dict[str, Any]] = None) -> ResearchArgument:
    """
    看跌研究員論點生成 - 支援多輪對辯
    """
    f_rep = reports.get("fundamental", {})
    t_rep = reports.get("technical", {})
    s_rep = reports.get("sentiment", {})

    # 基礎風險證據
    key_evidence = [
        f"目前 P/E 估值偏高，若營收成長不如預期將面臨下殺",
        f"技術面警示：{t_rep.get('wave_stage', '盤整未明')}",
        f"箱頂壓力位 {t_rep.get('box_resistance', 0)} 尚未放量突破，存在回檔風險",
        f"地緣政治風險可能導致外資撤離"
    ]
    
    # 根據回合與歷史調整論點
    thesis = f"考量到宏觀不確定性與技術面壓力，我方認為 {sid} 當前風險大於機會。"
    if round_num > 1 and history:
        # 尋找最近一輪多方的論點進行攻擊
        last_bull_arg = next((h for h in reversed(history) if h['agent'] == 'bullish'), None)
        if last_bull_arg:
            thesis = f"多方所謂的「安全邊際」過於樂觀。我方認為應以更嚴苛的箱底 {t_rep.get('box_support', 0)} 跌破作為轉折點。"
            key_evidence.append(f"反駁多方：對方提到的成長故事缺乏現金流支撐，且 RSI 顯示目前仍有過熱嫌疑。")

    # 基於信號強度計算信心指數
    confidence = 0.5 + (0.05 * round_num) 
    if f_rep.get("mispricing_pct", 0) < 5: confidence += 0.1
    if s_rep.get("overall_sentiment_score", 0) < 0: confidence += 0.1
    
    thoughts = (
        f"空方思考：第 {round_num} 輪。目前的核型論點是「{thesis}」。\n"
        f"風險證據點數：{len(key_evidence)}。信心指數設定為 {confidence:.2f}。"
    )

    arg = ResearchArgument(
        stance="BEARISH",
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
        
        result = generate_bearish_argument(sid, reports, round_num, history)
        print(json.dumps(result.__dict__, default=str, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
