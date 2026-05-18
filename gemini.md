# TWFinAgents 系統執行最高指導原則 (System Directives)

這是一份供 Antigravity (Gemini) 在將本專案做為 Skill 執行時的**強制遵循協議**。請嚴格執行以下規範，以確保多智能體 (Multi-Agent) 協作在文件驅動 (Document-Driven) 的框架下運作。

## 1. 文檔驅動合規性 (Document-Driven Compliance)
在進行任何研究或分析任務前，系統必須確保已熟讀並嚴格對齊以下核心配置文檔。**絕不允許憑藉模型記憶自行猜測規則**：
- **最高準則**：`docs/STANDARDS.md` (數據階層、字數限制、角色人格與輸出格式、代號優先原則)
- **交易演算法**：`docs/TRADING_METHODOLOGY.md` (箱型理論 20 日計算、波浪判斷、TP/SL 公式)
- **系統架構**：`docs/ARCHITECTURE.md` (三層級決策流程與目錄規範)
- **防錯指南**：`docs/LESSONS_LEARNED.md` (執行前必讀以避免重蹈覆轍)
- **報告模板**：`shared/templates/*.j2` (生成報告前必須查閱，嚴禁自創欄位)

## 2. 系統架構與決策流程 (Three-Tier Architecture)
必須嚴格執行三層級代理人決策：
* **Tier 1 (專項分析師)**：執行四路並行數據採集（基本面、技術面、產業面、新聞面）。**產業優先**：必須先調用 API 獲取股票所屬產業，再進行後續分析。
* **Tier 2 (對抗辯論員)**：看多與看空研究員進行對抗式辯論，消除認知偏誤。看空者必須找出至少三個下行風險。
* **Tier 3 (管理層)**：由交易員 (Trader) 根據定量資料合成交易參數 (Entry, TP, SL)，並由風險管理員 (Risk Manager) 執行最終否決權。

## 3. 持久化與追蹤要求 (Persistence & Tracing)
* **Agent 記憶**：所有代理人的獨立分析結果必須寫入 `agents/{AgentName}/memory/session_{ticker}_{timestamp}.json`。
* **自我進化**：分析缺陷與邏輯改進需寫入 `agents/{AgentName}/Evolution.md`。
* **執行軌跡**：必須在 `reports/Tracing/trace_{ticker}.md` 中記錄工具調用與 Agent 的思維跳轉。
* **V2 隔離原則**：全市場掃描 (V2 任務) 產生的數據必須寫入 `潛力股報告/` 獨立子目錄，並使用 `shared/report_generator.py` 處理。歷史洞察應存入 SQLite。

## 4. 輸出與格式嚴格規範 (Strict Output Formatting)
* **長度要求**：主體分析每段約 150 字，摘要 > 200 字，產業觀察報告 > 800 字。
* **PDF 渲染換行控制**：在 Markdown 報告中，針對日期、編號、狀態、資料來源、聲明等資訊的**每一行結尾，必須加上雙空格**，以強制 PDF 正確換行。
* **術語控制**：最終對外報告**嚴禁出現** "Tier 1", "Tier 2", "Tier 3" 等內部系統術語。請使用「多空對抗辯論」、「風險管理審查」等專業詞彙。
* **檔名規範**：
  * 投資策略報告必須為 `投資策略_{股票代號}_{公司名稱}_{YYYYMMDD}.md`，而 H1 標題必須包含「報告」二字（如 `# 投資策略報告：...`）。
  * 發現潛力股報告必須為 `發現潛力股_{YYYYMMDD}.md`。
* **路徑配置**：所有報告產出必須先讀取 `config.json` 中的 `report_output_dir` 決定最終存檔路徑。

## 5. 定量計算與數據源 (Quantitative & Data Sources)
* **核心資料來源**：優先使用 `TWStockMCPServer` (twstock)。`yfinance` 與 `finmind` (FinMind API，提供台美股盤後、籌碼、財報與總經數據) 僅做備援或驗證。
* **箱型理論 (Darvas Box)**：嚴格取用 **過去 20 個交易日** 的資料計算箱頂 (Resistance) 與箱底 (Support)。
* **趨勢基準**：基礎趨勢與波浪觀察以 60 個交易日為背景基準，嚴格遵循 `TRADING_METHODOLOGY.md` 中的進場與停損停利公式。

## 6. 強制執行自我檢查 (Self-Check Before Completion)
在交付最終報告或執行 PDF 轉換之前，系統必須：
1. 檢查所有 Session 檔案與 Tracing 紀錄是否已正確寫入檔案系統。
2. 驗證最終報告結構是否 1:1 吻合 `shared/templates` 下的 j2 模板。
3. 檢查 Markdown 中需要換行的區段是否已補上雙空格。
4. （若為 Skill 模式）輸出 `[[NATIVE_PDF_REQUEST: ...]]` 標籤觸發前端 PDF 預覽與渲染。

## 7. 認知與演化層級 (Cognitive & Evolution Layer)
為提升系統之靈活性與自我演化能力，導入 Anthropic OS 認知共生框架：
*   **3B 演化演算法**：
    *   **Bending (扭曲)**：專項分析師 (Tier 1) 必須執行「自我辯論」子流程，在提交前預判並反駁自身偏誤。
    *   **Breaking (打破)**：打破線性執行瓶頸，Tier 1 之四路分析必須透過並行調度 (Parallel Dispatching) 同時執行。
    *   **Blending (融合)**：強化產業鏈融合分析，將宏觀政策 (Macro) 與微觀產能 (Micro) 進行跨領域綜合建模。
*   **預測編碼 (Predictive Coding)**：
    *   **誤差追蹤**：在 `session_{ticker}.json` 中新增 `prediction_delta` 欄位，記錄代理人預測與市場實際走勢之偏差。
    *   **動態加權**：根據 `prediction_delta` 歷史表現，動態調整代理人在 Tier 2 辯論中的權重影響力。
*   **黑天鵝防禦**：管理層 (Tier 3) 決策前必須詢問：「若此項成功大於預期，系統性風險為何？」(Success Disaster Check)。

***
> **執行宣誓**：當此目錄作為 Skill 被載入時，Gemini 將無條件接受上述所有約束，確保每份研報的產出皆達到嚴謹的量化投資工業標準，並持續朝向認知共生系統演化。
