# Scout 偵查與系統風險拆解報告 (Scout Report) - TWFinAgents v1.2  

**分析日期**：2026-05-18  
**版本對應**：Genesis v1.2  
**探測模式**：模式 B (Gap Analysis - 驗證設計與代碼實現的一致性)  

---

## 1. 系統指紋 (System Fingerprint)

TWFinAgents 是一個基於多智能體 (Multi-Agent) 協作與文檔驅動 (Document-Driven) 的量化金融研究系統。本專案嚴格遵循 Antigravity 技能 (Skill) 規範構建，透過三層級決策架構（數據採集、對抗辯論、決策審查）執行專業的證券研究。

當前系統處於 **v2 雙軌架構**，具備完全隔離的兩大核心工作流：
1. **V1 單一股深研工作流 (Single-Stock Deep Research)**：聚焦於單一個股的微觀基本面、技術面、新聞情緒與產業鏈深度探勘，產出《投資建議報告》與《產業觀察報告》。
2. **V2 全市場潛力股掃描工作流 (Market Potential Discovery)**：聚焦於宏觀量化篩選（如轉機股策略）與板塊群聚挖掘，產出《發現潛力股報告》。

---

## 2. 構建與運行時拓撲拆解 (Topology Analysis)

### 2.1 構建系統拓撲 (Build Topology)
- **構建根 (Build Roots)**：專案採用單一 Monolith/Skill 結構管理，依賴於根目錄下的 `config.json`, `skill-rules.json`, `pdf-config.json` 等配置文檔。
- **依賴管理**：系統深度依賴 `twstock`, `yfmcp`, `md2pdf-mcp` 等外部 MCP 伺服器，以及 `sqlite3`, `jinja2` 等 Python 套件。
- **最終產物 (Artifacts)**：
  - `reports/投資建議_{ticker}_{date}.md` 及對應 PDF  
  - `reports/產業觀察_{ticker}_{industry}_{date}.md` 及對應 PDF  
  - `reports/潛力股報告/發現潛力股_{date}.md` 及對應 PDF  
- ⚠️ **構建風險 (Version Skew Risk)**：專案缺乏 `pyproject.toml` 或 `requirements.txt` 進行套件版本鎖定，跨環境部署時容易發生底層套件（如 Jinja2 或 SQLite 驅動）的版本漂移。

### 2.2 運行時通信拓撲 (Runtime Topology)
- **進程根 (Process Roots)**：
  - `main.py`：全域整合入口，透過 CLI 參數 (`sys.argv`) 分流 V1 與 V2。
  - `main_v2.py`：專門執行 V2 發現潛力股流水線的獨立腳本。
- **生成鏈與處理鏈 (Spawning Chains)**：
  - **V1 處理鏈**：`Orchestrator.dispatch()` ➔ `Tier1Engine.run_all()` (FA/TA/NSA/IR 並行採集) ➔ `DebateEngine.run_debate()` (Bull/Bear 辯論) ➔ `SynthesisEngine.run_synthesis()` (Trader ➔ RiskManager) ➔ `ReportGenerator` 組裝。
  - **V2 處理鏈**：`Orchestrator.dispatch(mode='scan')` / `main_v2.py` ➔ `TurnaroundStrategy.filter()` (Layer 0) ➔ `SectorAnalyst.analyze_candidates()` (板塊挖掘) ➔ `ReportGenerator` 組裝。
- **通信通道與契約 (IPC & Contracts)**：
  - 內部通信採用強型別 Python 記憶體物件 (`AnalysisSession`, `Tier1Data`, `AgentMessage`) 進行傳遞，並透過 `shared/bus.py` (MessageBus) 提供非同步事件支持。
  - 外部通信由 `DataGateway` 作為中介，統一發送 HTTP/MCP 請求至各數據源，並利用 SQLite (`storage.db`, `finmind_cache.db`) 執行本地快取與全域速率限制 (`RateLimiter`)。
- **契約狀態 (Contract Status)**：🟢 **強 (Strong)**。所有資料傳遞皆受 `shared/models.py` 的資料結構嚴格約束。

---

## 3. 領域概念建模與 Gap Analysis (Document vs. Code)

透過比對 `genesis/v1.2/concept_model.json` 與實際源碼，發現以下架構與實作上的落差 (Gaps)：

| 領域概念 (Domain Concept) | 文檔定義 (Document Definition) | 代碼實作現況 (Code Implementation) | 落差分析與風險 (Gap & Risk) |
| :--- | :--- | :--- | :--- |
| **StrategyAnalyst** | 執行量化策略篩選的專職 Agent，負責 Layer 0 過濾。 | `agents/StrategyAnalyst/` 目錄存在，但 V2 主流程 (`main_v2.py` 與 `Orchestrator`) 實際直接實例化 `TurnaroundStrategy` 進行過濾。 | 🟡 **架構略有脫鉤**：StrategyAnalyst 未被作為標準 Agent 調度，缺乏 Agent 層級的記憶與反思機制。 |
| **IndustryMomentum** | 由 IndustryResearcher 產出的產業趨勢賦能報告，用於加速獲利預期。 | 實際由 `SectorAnalyst` 直接執行 `analyze_candidates` 並返回板塊字典，再交由 `ReportGenerator` 渲染。 | 🟡 **職責轉移**：V2 模式下產業鏈挖掘職責已轉移至 SectorAnalyst，文檔未及時更新此項變更。 |
| **DataGateway** | 多源數據整合網關，負責從不同 Skill 合成標準化財務指標。 | `shared/data_gateway.py` 已實作速率限制與快取，但指標獲取方法多為靜態 Mock 或硬編碼單一來源。 | 🔴 **美股擴充瓶頸**：目前缺乏動態根據市場別 (TW/US) 進行 fallback 鏈路及多工具調用順序切換的底層機制。 |

---

## 4. 各 Agent 工作定義與 V1/V2 隔離性審查

### 4.1 各 Agent 職責定義 (Agent Roles)
- **Orchestrator (總管)**：系統的唯一路由中樞，負責解析用戶意圖並分流至 V1 或 V2 工作流。
- **Tier 1 專項分析師**：
  - `FundamentalAnalyst` (基本面)：分析營收成長、EPS、PE 等財務結構。
  - `TechnicalAnalyst` (技術面)：分析均線 (MA5/MA20)、RSI 等量價指標。
  - `NewsSentimentAnalyst` (新聞情緒)：提取近期重大新聞並計算市場情緒分數。
  - `IndustryResearcher` (產業研究)：執行單一股的上下游供應鏈與競爭對手分析。
- **Tier 2 對抗辯論員**：
  - `BullishResearcher` / `BearishResearcher`：基於 Tier 1 數據進行多空對抗辯論，消除單向認知偏誤；看空者強制要求提出至少 3 個下行風險。
- **Tier 3 管理層**：
  - `Trader` (交易員)：根據多空辯論結果合成定量交易參數 (Entry, TP, SL, RR Ratio)。
  - `RiskManager` (風險管理員)：審查流動性與波動風險，行使最終否決權 (Veto Power)。
- **V2 專屬 Agent**：
  - `SectorAnalyst`：專職於 V2 掃描後的板塊群聚挖掘與產業鏈邏輯生成。

### 4.2 V1 與 V2 工作流隔離性驗證 (Isolation Audit)
系統在運行時透過 Orchestrator 與實體目錄實現了優異的隔離性：
- **執行路徑隔離**：V1 嚴格走 `_run_v1` 觸發三層級引擎；V2 嚴格走 `run_v2` 觸發策略篩選與板塊挖掘，兩者執行鏈路互不干涉。
- **數據與狀態隔離**：V1 的追蹤與記憶寫入 `analysis_traces` 與 `insight_memory`；V2 的分析報告獨立輸出至 `reports/潛力股報告/` 子目錄。
- **結論**：🟢 **隔離性優良 (High Isolation)**。V2 掃描完全不會觸發 V1 的單股傳統產業研究流程。

---

## 5. 系統熱點與風險矩陣 (Risk Matrix)

基於 Git 歷史取證 (`git-forensics`) 與架構拆解，定位出以下系統熱點與潛在風險：

| 風險模塊 / 熱點 (Hotspot) | 複雜度 (Complexity) | 變更頻率 (Churn) | 風險描述與暗坑 (Risk Description & Landmines) | 嚴重程度 (Severity) |
| :--- | :---: | :---: | :--- | :---: |
| `shared/report_generator.py` | 高 | 高 | 集中了所有 Jinja2 模板渲染、字串替換 (`<br>`) 與 PDF 轉換委派標籤邏輯。若模板結構或傳入資料字典略有變動，極易引發渲染崩潰。 | 🔴 高 |
| `shared/data_gateway.py` | 中 | 高 | 封裝了外部 API 與速率限制。目前內部多為寫死的 Mock 結構，且缺乏針對不同市場 (台股 vs. 美股) 的動態路由與錯誤備援切換能力。 | 🔴 高 |
| `agents/Orchestrator/agent.py`| 中 | 中 | 控制全域分流。目前僅透過簡單的字串比對 (`scan` vs. 代號) 進行分流，缺乏對複雜自然語言意圖（如指定分析美股標的）的語意解析能力。 | 🟡 中 |
| `shared/models.py` | 高 | 低 | 系統資料結構的核心基石。任何欄位的非相容性修改，將直接導致整個 IPC 傳遞鏈條解體。 | 🟡 中 |

---

## 6. V3 功能落地指南 (Feature Landing Guide for V3)

針對用戶即將推動的「**新增美股分析功能與台美股調用工具順序重構**」、「**Webhook API 觸發機制**」及「**Excel 報告自動匯總**」等需求，Scout 提供以下架構落地指引，供即將啟動的 `/genesis v3` 參考：

### 1. Orchestrator 意圖識別層升級
- **現狀瓶頸**：目前 Orchestrator 無法區分傳入的標的是台股還是美股（例如傳入 `AAPL` 或 `2330`）。
- **重構指引**：需在 Orchestrator 引入「標的與市場別識別」邏輯（可透過正則表達式或調用 `mcp_aktools_stock_info` 進行預判），並將識別結果 (`market: 'TW' | 'US'`) 寫入 `SessionMetadata` 中。

### 2. DataGateway 調用鏈路重構 (The Fallback Chains)
- **現狀瓶頸**：DataGateway 內部缺乏動態工具調用鏈路。
- **重構指引**：必須在 DataGateway 實作基於市場別的動態策略模式 (Strategy Pattern) 或責任鏈模式 (Chain of Responsibility)：
  - **台股股價/財務調用鏈**：`twstock` ➔ `finmind` ➔ `ymcp` (yfinance) ➔ `websearch`。
  - **美股股價/財務調用鏈**：`ymcp` (yfinance) ➔ `finmind` ➔ `websearch`。

### 3. Tier 1 專家 Agent 聯集蒐集機制 (Union Data Collection)
- **現狀瓶頸**：現有 Tier 1 模組（特別是 NSA 與 IR）僅單一調用特定工具。
- **重構指引**：針對新聞情緒 (`NewsSentimentAnalyst`) 與產業資訊 (`IndustryResearcher`)，需在 DataGateway 提供多源聯集並行查詢接口：
  - **台股新聞/產業聯集**：並行觸發 `twstock` + `ymcp` + `finmind` + `websearch` 並進行資料去重與合併。
  - **美股新聞/產業聯集**：並行觸發 `ymcp` + `finmind` + `websearch` 並進行資料去重與合併。

### 4. V2 潛力股掃描工作流技術指標進階過濾機制 (Advanced TA Filtering)
- **現狀瓶頸**：目前 V2 掃描在 `SectorAnalyst` 找出熱門產業板塊的潛力股後，直接由 `ReportGenerator` 組裝報告，缺乏個股微觀技術面的二次篩選。
- **重構指引**：需在 V2 工作流（`main_v2.py` / `Orchestrator`）中，於板塊潛力挖掘後、報告生成前，新增一道技術指標過濾流程。透過 `DataGateway` 或 `TechnicalAnalyst` 獲取候選個股的技術面指標（如均線排列 MA5/MA20、RSI 等量價指標），過濾出真正具備動能與量價支撐的最終潛力清單，再交付報告組裝。

### 5. 零回歸保證與測試策略
- 任何對 `DataGateway` 與 `models.py` 的擴充，必須確保現有 V1 台股分析 (`python main.py 2330`) 與 V2 市場掃描 (`python main.py scan`) 的執行結果完全一致且零報錯。

### 6. Webhook API 觸發點設計與進程隔離 (Runtime Isolation)
- **現狀瓶頸**：系統原生設計為短生命週期的 CLI 工具 (`main.py`)，若引入 Webhook 作為常駐伺服器 (Long-running server)，直接在進程內呼叫將有記憶體洩漏與 Agent 狀態污染之風險。
- **重構指引**：建議 Webhook 收到指令後，採用沙盒化執行模式（例如 `subprocess.Popen` 獨立進程）來拉起 V1 分析工作流，確保每次執行環境乾淨。同時強烈建議引入非同步任務隊列 (Task Queue)，以避免高並發請求打穿外部 API (如 FinMind 的速率限制)。

### 7. 投資報告 Excel 匯總自動化 (Report Consolidation)
- **現狀瓶頸**：目前僅有零散的 Markdown 與 PDF 產出，缺乏集中的結構化數據清冊；且引入 Excel 寫入將增加重量級外部套件依賴。
- **重構指引**：應新增獨立的 `ExcelConsolidator` 組件，強制從 `SynthesisEngine` 或 `Trader` 提取最終的結構化決策參數 (如 TP, SL, 投資建議) 寫入 `reports/投資策略報告清點彙整.xlsx`，切勿嘗試從最終的 Markdown 文本反向正則解析。此外，因應潛在的並發寫入，必須實作檔案鎖 (`filelock`) 機制防止 Excel 鎖死崩潰，並建立正規的 `requirements.txt` 以鎖定 `openpyxl` / `pandas` 版本，防止套件漂移風險。

---
*報告由 Antigravity Scout 2.0 結構拆解專家生成*
