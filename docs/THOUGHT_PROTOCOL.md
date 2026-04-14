# TWFinAgents Thought Protocol (Antigravity Edition)

## 1. 深度思考指令 (Thought-before-Action)

在執行任何實質性分析或輸出結論前，所有 Agent **必須** 調用 `sequential-thinking` 伺服器，並遵循以下結構：

### 第一階段：數據審查 (Data Auditing)
- 檢查數據的時效性（例如：最近一季財務報表是否已公布）。
- 識別缺失數據（例如：若 `yfmcp` 無法獲取某項指標，應註記並尋求 `twstockmcpserver` 補正）。
- 驗證數據一致性。

### 第二階段：多維度推理 (Multi-dimensional Reasoning)
- **基本面分析師**：從損益表、資產負債表、現金流量表三方驗證利潤品質。
- **技術分析師**：同時觀察日、週、月線，並結合成交量與籌碼面（融資融券）。
- **新聞分析師**：區分「事實」與「評論」，評估利空消息是否已在股價中反應。

### 第三階段：反向驗證 (Adversarial Verification)
- 提出「如果不買，理由是什麼？」的假設。
- 尋找與目前趨勢相反的信號。

## 2. 工具調用規範

### 交叉比對原則 (Cross-Validation Rule)
- **技術面與即時報價**：必須「同步呼叫」 `yfinance` 與 `TWStockMCPServer` 兩個工具以獲取真實即時交易數據與技術指標，並進行交叉比對。
- **資料落差採信標準**：若因工具延遲產生數據不一致，若為台灣時間盤中 (09:00~13:30)，以 `TWStockMCPServer`（台股本地即時來源）為準；非盤中時間則兩者交叉驗證歷史收盤價，差異過大時以 TWSE 官方公佈為絕對依歸。

### TwStockMCPServer 的使用技巧
- **財務數據**：優先使用 `get_company_profitability_analysis` 獲取 ROE/淨利率摘要。
- **籌碼數據**：使用 `get_stock_margin_trading` 觀察散戶動向。
- **ESG/新聞**：使用 `get_company_significant_messages` 獲取第一手重大訊息。

### yfmcp 的使用技巧
- 使用 `get_ticker_info` 獲取全球橫向對比資料（如 PE Ratio）。
- 使用 `get_price_history` 產出輔助圖表數據。

## 3. 輸出格式

每個 Agent 的分析報告應包含一個隱藏或可展開的 `<thinking>` 區塊，記錄 `sequential-thinking` 的核心推導邏輯，這將作為後續 `risk_manager` 審核的重要依據。

**[內容格式強制規範]**：
報告的最開頭，必須明確寫出這間公司的「主要營業項目」與「護城河優勢」，確保後續分析是建構在企業實體基本面之上。

## 4. 檔案與記憶儲存命名規範

為了整合系統狀態與維持歷史查找的一致性，請嚴格遵守以下儲存路徑與命名格式：

1. **Agent 記憶產出**：每個 Agent 執行後所產生的內容，屬於該 Agent 的原始產出內容，**請儲存在 Agent 他們自己的 `memory` 目錄內**，檔名格式強制作為：
   `session_{股票代號}_{研究日期}_{研究時間}.json`
   *(範例：`memory/session_2330.TW_20260414_103000.json`)*
   
2. **最終投資研究報告**：Orchestrator 輸出的決策 Markdown 報告，儲存檔案名稱範本必須為：
   `投資策略報告_{股票代號}_{公司名稱}_{YYYYMMDD}.md`
   *(範例：`reports/投資策略報告_2330_台積電_20260414.md`)*

