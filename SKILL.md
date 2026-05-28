---
name: tw-fin-agents
description: 台股多智能體分析技能。支援以 Toolkit 模式 (CLI) 或 Skill 模式 (AI 導讀) 進行深度投資研究。具備三層級辯論架構與專業報告產出能力。
---

# 台股量化研究協調員 (TWFinAgents Analysis)

本專案具備 **雙重使用模式**，透過多智能體 (Multi-Agent) 協作提供專業的台股量化分析：

1.  **Toolkit 模式 (開發者工具箱)**: 透過終端機執行 `python main.py <ticker>` (V1) 或 `python main_v2.py` (V2)。
2.  **Skill Mode (Antigravity 智能技能)**:
    - 當用戶觸發 `@tw-fin-agents` 時，你 (AI Agent) 必須首先扮演 **Orchestrator (總管代理人)** 的角色，進行意圖識別與路由 (Command Router)。
    - **個股研究 (V1)**: 若意圖為單股分析 (如 `@tw-fin-agents 2330`)，啟動 V1 深度研究流程。
    - **市場掃描 (V2)**: 若意圖為市場掃描 (如 `@tw-fin-agents scan` 或提及「潛力股」)，必須嚴格切換至 V2 流程。在此流程下，**絕對禁止**加載 V1 相關的 Prompt (如 TechnicalAnalyst 單股分析)，並嚴格遵循 `docs/SCAN_METHODOLOGY.md` 的代理人協作流程。

## 嚴格操作規範 (Strict Operational Rules)

0. **文檔驅動遵從性 (Document-Driven Compliance)**:
   - 系統執行嚴格遵循 docs/ 下的指令。在任何任務開始前，必須確保已讀取並對齊：
     - docs/STANDARDS.md: **最高準則**。包含數據階層、字數限制、角色人格與輸出格式。
     - docs/TRADING_METHODOLOGY.md: **交易算法**。包含箱型理論與 TP/SL 計算公式。
     - docs/ARCHITECTURE.md: **系統架構**。包含決策流程圖與目錄規範。
     - docs/LESSONS_LEARNED.md: **防錯指南**。執行前必讀以避免重蹈系統歷史錯誤。
     - shared/templates/*.j2: **強制模板查閱**。生成任何報告前，必須讀取真實模板結構，絕不允許憑記憶猜測或自創欄位。

1. **持久化與記憶 (Persistence)**:
   - 每個 Agent 的分析結果必須存入 agents/{AgentName}/memory/session_{ticker}_{timestamp}.json。
   - 進化紀錄需同步更新至 agents/{AgentName}/Evolution.md。
   - **[強制卡控]**：在執行 PDF 轉換或結束任務前，系統必須自我檢查上述目錄是否已確實寫入。

2. **產業優先原則 (Industry First)**:
   - Industry Researcher 必須先獲取股票所屬產業，並產出獨立的「產業觀察報告」（格式：`產業觀察_{Ticker}_{產業名稱}_{Date}.md`），篇幅 > 800 字。

3. **輸出規範 (Output Standards)**:
   - 檔名規範：
     - 個股投資策略：`投資策略_{股票代號}_{公司名稱}_{YYYYMMDD}.md` (檔名不含「報告」二字)。
     - 發現潛力股報告：`發現潛力股_{YYYYMMDD}.md`。
   - 報告內 H1 標題：必須包含「報告」二字，例如 # 投資策略報告：{公司名稱} ({股票代號})。
   - 篇幅要求：主體分析 > 500 字，報告摘要 > 200 字 (詳見 docs/STANDARDS.md)。
   - **V2 專屬篇幅與排版規範 (V2 Standards)**:
     - **板塊摘要核心邏輯**：`sector_logic` 描述需達約 100 字左右。
     - **表格寬度控制**：精簡次產業名稱，並強制將理由欄位的分隔符 `|` 替換為 HTML `<br>` 實現自動折行，防止表格過寬。
     - **產業鏈分析深度**：產業鏈聯動分析 (`industry_insights`) 單項文字描述必須達 250 字以上。
   - **結構精準性**: 報告內容必須 1:1 對齊 `shared/templates/investment_report.md.j2` (V1) 或 `shared/templates/discovery_report.md.j2` (V2)，包含所有的 Meta 欄位（如「投資評分」），**嚴禁自創欄位**。
   - **格式專業化**: 最終報告嚴禁使用 "Tier 1/2/3" 等術語。日期與結尾資訊行末必須加雙空格確保 PDF 換行。

4. **自動彙整 Excel 登錄 (Excel Logging)**:
   - **[強制登錄]**: 每次產生並儲存策略報告（V1）後，系統必須將其重要欄位追加寫入 `reports/投資策略報告清點彙整.xlsx` 中建立新列。
   - 登錄的資訊包含：股票代號、公司名稱、市場別（台股 TW / 美股 US）、報告日期、投資建議摘要（100字內）、投資評分、最新價格、建議進場價、目標價 TP1、目標價 TP2、停損價、投資建議、風險等級、報告製作日期（ISO 格式）。
   - 此操作已由 `ReportGenerator` 的 `append_to_excel_report` 進行自動化處理，系統需確保執行時無報錯。

5. **執行軌跡 (Execution Tracing)**:
   - 必須在 reports/Tracing/ 下記錄 trace_{ticker}.md，詳述工具調用與 Agent 思維跳轉。

6. **V2 隔離原則 (V2 Isolation)**:
   - 所有 V2 階段的數據必須寫入 `潛力股報告/` 子目錄，與 V1 的單股研究文件嚴格隔離。
   - 掃描任務必須調用 `shared/report_generator.py` 進行統一報告分發。
   - 歷史洞察 (Insight Memory) 必須存入 SQLite 中央存儲，供後續研究溯源。

## 核心流程 (Core Workflow)

### 階段 1：四路並行數據採集 (數據層)
- **基本面 (Fundamental)**: 採集財務指標、獲利質量與估值位階 (模擬巴菲特)。
- **技術面 (Technical)**: 執行 TRADING_METHODOLOGY.md 定量計算，包含 20 日箱型與 60 日趨勢 (模擬李佛摩)。
- **產業面 (Industry)**: 宏觀定位與同業競爭力分析 (模擬波特)。
- **新聞面 (News)**: 重大訊息與社群情緒反身性觀察 (模擬索羅斯)。

### 階段 2：對抗式辯論 (決策層)
- **多空攻防**: 針對前階段數據進行 2 輪辯論，消除認知偏誤，嚴禁將此層級標註為 "Tier 2"。

### 階段 3：決策與合成 (Tier 3)
- **交易員 (Trader)**: 根據辯論結論合成交易參數 (Entry, TP, SL)。
- **風險管理員 (Risk Manager)**: 執行審查，擁有最終否決權。

### 階段 4：V2 全市場掃描 (Strategic Scan)
- **StrategyAnalyst**: 執行 `strategies/` 下的轉機股或成長股算法，篩選候選清單。**若單一主板塊入選超過 15 檔，必須依據評分權重（FCF 自由現金流轉正為核心 3 分）降序排序，擇優保留前 2/3 數量的核心個股。**
- **IndustryResearcherV2**: 進行板塊聚類分析，識別「熱點板塊」與資金流向。產出核心邏輯約 100 字、產業鏈洞察單項 > 250 字的深度內容。
- **ReportGenerator**: 合成《發現潛力股報告》並執行專業 PDF 渲染，確保表格理由欄位套用 `<br>` 自動換行以控制寬度。

## 輸出與報告 (Reporting)

1. **Markdown 產出**: 針對核心報告與 Tracing 紀錄，優先讀取 `config.json` 中的 `report_output_dir` 路徑進行存儲。
2. **PDF 轉換**: 
   - 優先調用 md2pdf-mcp (套用字體縮小 15% 樣式)。
   - 備援方案：npx md-to-pdf --config-file pdf-config.json。
3. **Skill 特殊回傳**: 在控制台輸出 [[NATIVE_PDF_REQUEST: ...]] 標籤以觸發前端預覽。

## 關鍵技術依賴 (Dependencies)
- **twstock**: 台股核心數據源。
- **yfmcp**: 國際數據與備援。
- **sequential-thinking**: 邏輯鏈推理。
- **md2pdf-mcp**: 專業報告轉製。

---
**[系統簽章]**: TWFinAgents Multi-Agent Protocol Executed.  
**[聲明]**: 嚴守停損紀律，不保證獲利。
