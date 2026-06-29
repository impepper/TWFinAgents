# TWFinAgents Trading Methodology

本文件記錄了 TWFinAgents 系統中使用的核心定量計算公式與交易邏輯，供 AI Agent 在執行技術分析時遵循。

## 1. 箱型理論 (Box Theory - Darvas Box)

Agent 應選取過去 20 個交易日 (Window=20) 的數據進行計算：

- **箱頂 (Box Resistance)** = `max(High[t-20:t])`
- **箱底 (Box Support)** = `min(Low[t-20:t])`
- **箱體高度 (Box Height)** = `Box Resistance - Box Support`
- **突破定義** = `Current Price > Box Resistance * 0.99` (關鍵觀察點)

## 2. 波浪階段識別 (Wave Analysis)

結合 TA-Lib 數據進行判斷：

- **主升段 (Wave 3/5)**:
    - `MA20 > MA60` 且 `MA20[t] > MA20[t-5]` (MA20 持續上揚)
    - `ADX > 25` (趨勢強度充足)
- **盤整修正 (Wave 2/4)**:
    - `MA20` 與 `MA60` 纏繞，或 `ADX < 20`。
- **超買/超賣警戒**:
    - `RSI > 80`: 超買警戒，不宜追高。
    - `RSI < 20`: 極度超賣，尋求止跌跡象。

## 3. 目標價與風險控制 (TP/SL)

根據箱體比例計算：

- **進場區間**: `Box Resistance * 1.01` (突破回測點)
- **目標利潤 (Take Profit)**: 
    - 第一目標 = `Box Resistance + (Box Height * 0.618)`
    - 第二目標 = `Box Resistance + (Box Height * 1.382)` (強勢突破目標)
- **停損規則 (Stop Loss)**: 
    - `Box Support * 0.97` (箱體跌破緩衝)

## 4. 數據採集與驗證規範
- **核心來源 (Primary Source)**: 必須優先使用 `TWStockMCPServer` (twstock) 獲取台股即時價格、成交量與籌碼數據。
- **備援與驗證 (Backup & Validation)**: `yfinance` (yf) 僅作為數據中斷時的獲利數據備援或全球指標 (RS, PE) 的驗證來源。
- **時間維度說明**: 
    - 基礎數據獲取應以 **60 個交易日** 為基準，以分析中期趨勢與背景。
    - **箱型理論計算** 則嚴格依照其理論定義，取用 **20 個交易日** 的滾動窗口數據進行箱頂/箱底演算。

## 5. 策略進化歷程 (Evolution History)
作為具身智能系統，本文件的計算公式會隨各 Agent 的 `EVOLUTION.md` 紀錄定期更新。

| 修正日期 | 修正項目 | 修正內容摘要 | 來源 |
| :--- | :--- | :--- | :--- |
| 2026-04-17 | 初始版本 | 從舊版 `technical_scripts` 遷移並格式化為 AI 指令 | 初始化 |
