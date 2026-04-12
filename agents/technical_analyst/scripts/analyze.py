import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import TechnicalReport, Stance
from shared.protocol import AgentMessage, MessageType

class BoxWaveAnalyzer:
    """
    箱型理論與波浪理論核心計算引擎
    """
    def __init__(self, df: pd.DataFrame):
        self.df = df
        # 確保價格是數字型別
        for col in ['open', 'high', 'low', 'close']:
            self.df[col] = pd.to_numeric(self.df[col])

    def scan_box(self, window: int = 20) -> Dict[str, float]:
        """
        箱型理論 (Darvas Box) 實作
        尋找給定窗口內的最高價與支撐點
        """
        recent_data = self.df.tail(window)
        high_pivot = recent_data['high'].max()
        low_support = recent_data['low'].min()
        
        # 判斷當前是否突破箱頂
        current_price = self.df.iloc[-1]['close']
        is_breakout = current_price > high_pivot * 0.99 # 接近或突破
        
        return {
            "top": float(high_pivot),
            "bottom": float(low_support),
            "is_breakout": bool(is_breakout)
        }

    def detect_wave_stage(self) -> str:
        """
        波浪理論初步識別
        使用移動平均線斜率與近期高低點切換來推估
        """
        # 簡單邏輯：使用 MA20 與 MA60 的關係
        ma20 = self.df['close'].rolling(20).mean()
        ma60 = self.df['close'].rolling(60).mean()
        
        curr_ma20 = ma20.iloc[-1]
        prev_ma20 = ma20.iloc[-5]
        curr_ma60 = ma60.iloc[-1]
        
        if curr_ma20 > curr_ma60 and curr_ma20 > prev_ma20:
            return "主升段 (Wave 3/5)"
        elif curr_ma20 < curr_ma60 and curr_ma20 < prev_ma20:
            return "主跌段 (Wave A/C)"
        else:
            return "盤整修正段 (Wave 2/4)"

def run_analysis(sid: str, raw_history: List[Dict[str, Any]]) -> TechnicalReport:
    """
    執行技術分析主流程
    """
    df = pd.DataFrame(raw_history)
    analyzer = BoxWaveAnalyzer(df)
    
    box = analyzer.scan_box()
    wave = analyzer.detect_wave_stage()
    
    current_price = float(df.iloc[-1]['close'])
    
    # 計算四個關鍵交易點
    # 1. 突破箱頂追價點 (Breakout Chase)
    breakout_chase = box['top'] * 1.01
    
    # 2. 拉回測試支撐點 (Pullback Support)
    pullback_support = box['bottom'] * 1.02
    
    # 3. 停利觀察價 (Take Profit)
    # 假設以箱體高度的 1.618 倍作為首個目標 (波浪常見比例)
    box_height = box['top'] - box['bottom']
    take_profit = box['top'] + (box_height * 1.382)
    
    # 4. 停損防守價 (Stop Loss)
    # 跌破箱底 3%
    stop_loss = box['bottom'] * 0.97

    # 判定姿態
    stance = Stance.HOLD
    if box['is_breakout'] and wave.startswith("主升"):
        stance = Stance.BUY
    elif current_price < box['bottom']:
        stance = Stance.SELL

    report = TechnicalReport(
        sid=sid,
        analysis_date=datetime.now().isoformat(),
        current_price=current_price,
        box_resistance=box['top'],
        box_support=box['bottom'],
        wave_stage=wave,
        take_profit=float(take_profit),
        stop_loss=float(stop_loss),
        stance=stance,
        summary=f"基於箱型理論，當前箱頂為 {box['top']}。波浪階段處於 {wave}。建議關注關鍵位階。"
    )
    
    return report

if __name__ == "__main__":
    # 此腳本設計為由 OpenClaw 的 code_interpreter 或外部 Orchestrator 呼叫
    # 接收 stdin 的 JSON 數據
    try:
        input_data = json.load(sys.stdin)
        sid = input_data.get("sid", "UNKNOWN")
        history = input_data.get("history", [])
        
        if not history:
            print(json.dumps({"error": "No history data provided"}))
            sys.exit(1)
            
        result = run_analysis(sid, history)
        # 輸出結構化 JSON 給 OpenClaw
        print(json.dumps(result.__dict__, default=str, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
