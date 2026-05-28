# 產品需求文件 (PRD) - TWFinAgents V1.3

## 1. 產品目標與願景 (Product Goals)
TWFinAgents V1.3 版本旨在將現有的 V2 雙軌架構（V1個股深研、V2市場掃描）升級為**具備外部整合能力且支援跨市場分析的自動化投資系統**。核心願景在於：
1. **打破市場邊界**：原生支援美股與台股的混合調用，動態切換底層資料源。
2. **自動化執行**：提供 Webhook API 介面，讓外部服務（如 TradingView 警報、Slack 機器人或排程器）能無縫觸發 V1 深度策略分析。
3. **決策結構化**：將產生的散亂投資建議自動化統整至 Excel 報表中，打造隨開即看的統一投資儀表板。

## 2. 目標受眾 (Target Audience)
- **內部使用者 (Traders)**：需要跨市場的統整性投資策略。
- **外部系統 (Integrations)**：需要透過 API 觸發自動分析，取得回饋。

## 3. 需求清單 (Requirements)

### 3.1 跨市場動態路由
- **[REQ-301] 標的市場識別**：Orchestrator 必須能解析傳入的標的（如 `AAPL`, `2330`），識別所屬市場並記錄於 `SessionMetadata`。
- **[REQ-302] DataGateway 調用鏈重構**：
  - 當市場為 `TW`，循序呼叫 `twstock` -> `finmind` -> `ymcp`。
  - 當市場為 `US`，循序呼叫 `ymcp` -> `finmind`。

### 3.2 Webhook API 觸發機制
- **[REQ-303] 建立 Webhook 伺服器**：系統提供一個輕量級 Webhook API（如透過 FastAPI），接收包含 `ticker` 參數的 POST 請求。
- **[REQ-304] 任務佇列與速率控制**：Webhook 收受請求後，必須推入佇列進行限流（Rate Limiting），防止大量併發請求耗盡外部 API 配額（特別是 FinMind）。
- **[REQ-305] 沙盒隔離執行 (Skill-Driven Execution)**：佇列的消費者必須透過 `subprocess.Popen`（或等效進程）拉起 V1 分析流程，且執行的樣貌會像是直接在 antigravity agent 中輸入 `@tw-fin-agents {ticker}`，由 Agent 以 Skill 模式自動驅動深度策略分析，確保記憶體安全與狀態不互相污染。
- **[REQ-309] Webhook 回應模式**：伺服器成功接收並將任務排入佇列後，即時回傳 `202 Accepted`，目前不需實作 Callback 回呼通知機制。

### 3.3 投資報告 Excel 匯總
- **[REQ-306] 結構化資料提取**：必須由 `SynthesisEngine` 在決策生成時，輸出結構化的關鍵指標（如 TP、SL、投資建議、分析時間）。
- **[REQ-307] Excel 寫入與防呆機制**：引入 `ExcelConsolidator` 組件，將結構化資料寫入 `reports/投資策略報告清點彙整.xlsx`。
- **[REQ-308] 檔案鎖實作**：為防止多個沙盒進程同時寫入 Excel 造成檔案損毀，必須使用 `filelock` 機制。
- **[REQ-311] Excel 寫入更新策略**：若 Excel 中無該股票之分析紀錄，則新增一列。若已有該股紀錄，且其分析報告之「日期」與當次報告為「同一天」，則覆寫該筆舊紀錄；若日期不同則新增一列。

### 3.4 跨市場技術分析指標一致性
- **[REQ-312] 美股技術指標標準**：美股的箱型理論 (Darvas Box) 分析，預設沿用台股之「過去 20 個交易日」計算標準，以維持跨市場評估體系之一致性。

### 3.5 V2 潛力股掃描技術指標進階過濾 (Advanced TA Filtering for V2)
- **[REQ-313] V2 技術指標二次篩選**：V2 市場掃描工作流在 `SectorAnalyst` 挖掘出潛力板塊的候選個股後、報告生成前，必須新增一道技術分析過濾流程。
- **[REQ-314] 技術過濾條件實作**：過濾機制需透過 `DataGateway` 或 `TechnicalAnalyst` 獲取個股的技術指標（如 MA5/MA20 多頭排列、RSI 動能等量價指標），過濾出真正具備動能與量價支撐的個股，僅保留符合篩選條件者進入最終潛力報告清單。

## 4. 驗收標準 (Acceptance Criteria)

- **Scenario A: 觸發台股與美股分析**
  - **Given** Webhook 伺服器已啟動。
  - **When** 外部系統發送 POST 請求分析 `NVDA` 與 `2330`。
  - **Then** Webhook 立即回傳 `202 Accepted`；Orchestrator 正確識別 NVDA 為 US，2330 為 TW，分別路由至不同的資料來源，最終產出兩份 Markdown 報告，且中途無 API 速率限制報錯。

- **Scenario B: 併發 Excel 寫入與覆寫邏輯**
  - **Given** 系統佇列正在平行處理 3 檔股票的分析，且 `reports/投資策略報告清點彙整.xlsx` 中已有當日的 `2330` 歷史紀錄。
  - **When** 分析完成並寫入 Excel 時。
  - **Then** 透過檔案鎖機制，所有資料皆安全寫入。其中當日已存在的 `2330` 欄位被成功覆寫（不重複新增列），其餘不同日期的紀錄或新股票則成功新增一列。

- **Scenario C: V2 潛力股微觀技術過濾**
  - **Given** 執行 V2 全市場掃描任務。
  - **When** `SectorAnalyst` 篩選出 10 檔熱門板塊個股。
  - **Then** 技術分析過濾機制介入，排除不符合 MA5/MA20 多頭排列或 RSI 動能的個股，最終產出的 `發現潛力股_{YYYYMMDD}.md` 報告僅包含經二次篩選後的強勢潛力股。
