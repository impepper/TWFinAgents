import os
import sys
import json
import pandas as pd
import numpy as np
import talib
from datetime import datetime
from typing import List, Dict, Any, Optional

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import TechnicalReport, Stance
from shared.protocol import AgentMessage, MessageType

class BoxWaveAnalyzer:
    """
    箱型理論與波浪理論核心計算引擎 - 使用 TA-Lib 增強版
    """
    def __init__(self, df: pd.DataFrame):
        self.df = df
        # 確保價格是數字型別且為 float64 (TA-Lib 要求)
        for col in ['open', 'high', 'low', 'close']:
            self.df[col] = pd.to_numeric(self.df[col], errors='coerce').astype(float)
        
        # 準備 TA-Lib 數據
        self.close = self.df['close'].values
        self.high = self.df['high'].values
        self.low = self.df['low'].values

    def scan_box(self, window: int = 20) -> Dict[str, float]:
        """
        箱型理論 (Darvas Box) 實作
        尋找給定窗口內的最高價與支撐點
        """
        recent_highs = self.high[-window:]
        recent_lows = self.low[-window:]
        
        high_pivot = np.max(recent_highs)
        low_support = np.min(recent_lows)
        
        current_price = self.close[-1]
        is_breakout = current_price > high_pivot * 0.99
        
        return {
            "top": float(high_pivot),
            "bottom": float(low_support),
            "is_breakout": bool(is_breakout)
        }

    def detect_wave_stage(self) -> Dict[str, Any]:
        """
        波浪理論識別 - 使用 TA-Lib 指標
        結合 SMA, ADX 與 RSI 進行綜合判斷
        """
        # 1. 趨勢指標
        ma20 = talib.SMA(self.close, timeperiod=20)
        ma60 = talib.SMA(self.close, timeperiod=60)
        
        # 2. 強度指標
        adx = talib.ADX(self.high, self.low, self.close, timeperiod=14)
        
        # 3. 震盪指標 (輔助)
        rsi = talib.RSI(self.close, timeperiod=14)
        
        curr_ma20 = ma20[-1]
        prev_ma20 = ma20[-5]
        curr_ma60 = ma60[-1]
        curr_adx = adx[-1]
        curr_rsi = rsi[-1]
        
        stage = "盤整修正段 (Wave 2/4)"
        if curr_ma20 > curr_ma60:
            if curr_ma20 > prev_ma20 and curr_adx > 25:
                stage = "主升段 (Wave 3/5)"
            elif curr_ma20 < prev_ma20:
                stage = "上升趨勢轉弱 / Wave 5 末端"
        elif curr_ma20 < curr_ma60:
            if curr_ma20 < prev_ma20 and curr_adx > 25:
                stage = "主跌段 (Wave A/C)"
            else:
                stage = "下跌探底段 / Wave B 修正"
                
        return {
            "stage": stage,
            "adx": float(curr_adx),
            "rsi": float(curr_rsi)
        }

def run_analysis(sid: str, raw_history: List[Dict[str, Any]]) -> TechnicalReport:
    """
    執行技術分析主流程
    """
    df = pd.DataFrame(raw_history)
    analyzer = BoxWaveAnalyzer(df)
    
    box = analyzer.scan_box()
    wave_info = analyzer.detect_wave_stage()
    wave = wave_info['stage']
    
    current_price = float(df.iloc[-1]['close'])
    
    # 計算四個關鍵交易點 (依據 TA-Lib 與理論推導)
    breakout_chase = box['top'] * 1.01
    pullback_support = box['bottom'] * 1.02
    
    box_height = box['top'] - box['bottom']
    take_profit = box['top'] + (box_height * 1.382)
    stop_loss = box['bottom'] * 0.97

    # 判定姿態
    stance = Stance.HOLD
    if box['is_breakout'] and "主升" in wave and wave_info['rsi'] < 75:
        stance = Stance.BUY
    elif current_price < box['bottom'] or wave_info['rsi'] > 85:
        stance = Stance.SELL

    summary = (
        f"TA-Lib 分析報告: 當前 RSI 為 {wave_info['rsi']:.1f}，"
        f"趨勢強度 (ADX) 為 {wave_info['adx']:.1f}。"
        f"波浪階段識別為：{wave}。箱體區間：{box['bottom']} - {box['top']}。"
    )

    thoughts = (
        f"1. 數據比對：{sid} 現價={current_price}。RSI={wave_info['rsi']:.1f} (超買界線 80)。\n"
        f"2. 箱型與波浪：箱頂={box['top']}, 箱底={box['bottom']}。突破狀態={box['is_breakout']}。波浪階段={wave}。\n"
        f"3. 策略推導：根據 RSI 與箱體突破狀態，建議姿態為 {stance.value}。設定停損點 {stop_loss:.2f}，停利點 {take_profit:.2f}。"
    )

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
        summary=summary,
        thoughts=thoughts
    )
    
    return report

if __name__ == "__main__":
    try:
        input_data = json.load(sys.stdin)
        sid = input_data.get("sid", "UNKNOWN")
        history = input_data.get("history", [])
        
        if not history:
            print(json.dumps({"error": "No history data provided"}))
            sys.exit(1)
            
        result = run_analysis(sid, history)
        print(json.dumps(result.__dict__, default=str, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
