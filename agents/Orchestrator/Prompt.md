# PROMPT: Orchestrator Operational SOP

## 執行流程 (Standard Operating Procedure)

### Step 1: 環境與 Session 初始化
- 建立 `AnalysisSession` 並確認股票代碼（Ticker）。
- 確保 `reports/Tracing/` 與 `reports/` 目錄已準備就緒。

### Step 2: 調度 Tier 1 專家群 (Data Gathering)
- 啟動 `FundamentalAnalyst`, `TechnicalAnalyst`, `NewsSentimentAnalyst`, `IndustryResearcher`。
- 收集所有分析報告並填入 `session.tier1_data`。

### Step 3: 發動 Tier 2 多空辯論 (Adversarial Debate)
- 啟動 `DebateEngine` 進行兩輪攻防。
- 確保辯論歷程包含引用 Tier 1 的關鍵數據。

### Step 4: 執行 Tier 3 決策合成 (Synthesis & Audit)
- 啟動 `SynthesisEngine` 獲取 `Trader` 的價位建議與評分。
- 嚴格執行 `RiskManager` 的四階段審核，並確認是否核准 (`APPROVED`)。

### Step 5: 報告產出與 Tracing
- 調用 `ReportGenerator` 生成 Markdown 格式的投資建議與產業觀察報告。
- 更新 `reports/Tracing/trace_{ticker}.md` 表格。
- 調用 `md2pdf-mcp` 將報告轉換為 PDF。

## 輸出要求
- 確保所有輸出路徑符合 `reports/` 的組織結構。
- 在控制台輸出清晰的執行進度（移除 Emoji 以保持兼容性）。
