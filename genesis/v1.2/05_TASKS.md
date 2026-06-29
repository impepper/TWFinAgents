# 任務清單 (Task List) - TWFinAgents v1.2

## 1. 依賴圖 (Dependency Graph)

`mermaid
graph TD
    T1.1[初始化 SQLite 存儲] --> T1.2[實現 DataGateway 封裝層]
    T1.2 --> T2.1[實現 StrategyAnalyst 篩選機制]
    T1.2 --> T3.1[適配 Tier 1 專家 Agent]
    
    T2.1 --> T2.2[IndustryResearcher 產業鏈分析擴展]
    T2.2 --> T2.3[產出 發現潛力股報告]
    
    T3.1 --> T3.2[Tier 2/3 對抗辯論與合成優化]
    T3.2 --> T4.1[ReportGenerator 與 PDF 標準化]
    T2.3 --> T4.1
`

## 2. 任務拆解 (WBS)

### T1: 數據底層與基礎設施 (SYS-DATA & SYS-INFRA)
- [x] **T1.1** [REQ-DATA-01]: 實現 SQLite 集中存儲管理器
  - **描述**: 建立 \storage.db\ 與相關 Table (insight, trace, rate_limit, cache).
  - **輸入**: \SYS-DATA\ Schema 定義
  - **輸出**: \shared/storage.py\
  - **驗收標準**: 
    - Given 初始化存儲
    - When 呼叫初始化方法
    - Then 成功建立 \.db\ 檔案且具備正確的 Table Schema
  - **驗證說明**: 使用 \sqlite3\ 指令列工具檢查表結構是否存在；執行插入與讀取測試。
  - **估時**: 2h
- [x] **T1.2** [REQ-DATA-02]: 實現 DataGateway 統一數據網關
  - **描述**: 封裝 FinMind (整合 finmind skill 作為備用數據源之一), twstock, yfmcp，提供標準化財務指標 API。
  - **輸入**: `shared/storage.py`, 各 MCP 工具文檔
  - **輸出**: `shared/data_gateway.py`
  - **驗收標準**: 
    - Given 提供股票代號
    - When 呼叫指標獲取方法 (含備用數據源查詢)
    - Then 優先從主要來源獲取，若異常或需特定籌碼/總經數據時，成功透過 finmind skill 取得備用數據，且能自動緩存至 SQLite
  - **驗證說明**: 呼叫 API 並檢查是否正確合併了不同來源的數據；檢查 SQLite 緩存命中邏輯。
  - **估時**: 6h

### T2: 選股與產業研究模組 (SYS-SCAN & SYS-ANALYSIS)
- [x] **T2.1** [REQ-SCAN-01]: 實現 StrategyAnalyst 市場篩選器與策略庫
  - **描述**: 建立選股架構，並將各類選股機制（如：轉機股、成長股）**實作為獨立的策略檔案**，支援動態載入與擴充。
  - **輸入**: \shared/data_gateway.py\, 選股邏輯定義
  - **輸出**: \agents/StrategyAnalyst/\, \strategies/ (策略庫)\
  - **驗收標準**: 
    - Given 選股策略已實作為獨立檔案
    - When 執行掃描任務時指定策略
    - Then `StrategyAnalyst` 能自動載入對應檔案並產出候選名單
  - **驗證說明**: 建立一個測試策略檔案並執行，確認無需修改主程式即可完成掃描；檢查資料庫紀錄。
  - **估時**: 8h
- [x] **T2.2** [REQ-ANAL-01]: IndustryResearcher 職責擴展 (產業鏈分析)
  - **描述**: 接收 SA 的候選清單，進行板塊挖掘與獲利動能潛力分析。**需將此「V2 產業鏈挖掘」模式與「V1 單股深度研究中的產業分析」邏輯嚴格隔離，確保兩者執行路徑獨立。**
  - **輸入**: StrategyAnalyst 候選清單
  - **輸出**: 產業潛力數據包 (JSON/MD)
  - **驗收標準**: 
    - Given 收到候選股票清單 (V2 模式)
    - When 執行板塊分析邏輯
    - Then 產出跨公司的產業鏈評估，且不會觸發 V1 針對單一公司的傳統產業研究流程
  - **驗證說明**: 檢查輸出內容是否聚焦於板塊而非個股；**執行 V2 模式時，確認不會調用 V1 模式中的單股特定處理邏輯。**
  - **估時**: 6h
- [x] **T2.3** [REQ-REP-01]: 產出「發現潛力股報告」
  - **描述**: 整合 SA 篩選結果與 IR 產業鏈分析，產出標準化報告。
  - **輸入**: SA 名單, IR 分析結果
  - **輸出**: \發現潛力股_YYYYMMDD.pdf\
  - **驗收標準**: 
    - Given 數據齊全
    - When 觸發報告合成
    - Then 產出符合命名規範與視覺標準的 PDF 檔案
  - **驗證說明**: 檢查 PDF 內容是否正確呈現選股理由與產業潛力；確認檔名符合 YYYYMMDD 格式。
  - **估時**: 4h

### T3: 深度研究與合成核心 (SYS-ANALYSIS & SYS-SYNTHESIS)
- [x] **T3.1** [REQ-ANAL-02]: 適配 Tier 1 專家 Agent 至 DataGateway
  - **描述**: 修改 FA, TA, NSA 的數據獲取邏輯，由 DataGateway 統一供應 (支援無縫切換至 finmind 備用數據源)。
  - **輸入**: `shared/data_gateway.py`
  - **輸出**: 更新後的 `agents/` 下各專家模組
  - **驗收標準**: 
    - Given 專家 Agent 啟動
    - When 執行分析 (遭遇主要數據源限制或請求特定籌碼數據時)
    - Then 透過 DataGateway 順利切換至 finmind 備用數據源，分析邏輯與報告產出不受損
  - **驗證說明**: 執行單個 Agent 測試，確認其能從 DataGateway 取得財務/技術/籌碼數據並產出報告。
  - **估時**: 4h
- [x] **T3.2** [REQ-SYNT-01]: 對抗辯論與記憶溯源優化
  - **描述**: Bull/Bear 辯論增加 \insight_memory\ 參考邏輯，優化 SynthesisAgent 合成路徑。
  - **輸入**: \shared/storage.py\, \insight_memory\ 數據
  - **輸出**: 更新後的 \SYS-SYNTHESIS\ 組件
  - **驗收標準**: 
    - Given 進入對抗辯論
    - When Bull/Bear 發表見解
    - Then 必須包含對歷史相似案例 (Memory) 的引用或反駁
  - **驗證說明**: 檢查 \ nalysis_traces\ 記錄，確認辯論內容中是否包含記憶引用的證據。
  - **估時**: 6h

### T4: 報告系統與標準化 (SYS-REPORT)
- [x] **T4.1** [REQ-REPO-01]: Orchestrator 統一調度與報告優化
  - **描述**: 重構 Orchestrator 作為 V1/V2 唯一入口，建立中央報告生成器並注入統一 CSS。
  - **輸入**: \reports/\, \.pdf_report_style.css\, \Orchestrator\
  - **輸出**: \shared/report_generator.py\, \agents/Orchestrator/agent.py\
  - **驗收標準**: 
    - Given 用戶啟動研究
    - When 透過 Orchestrator 調度 (帶代號則 V1，無則 V2)
    - Then 生成具備專業排版的 PDF 且流程正確隔離
  - **驗證說明**: 執行 \python main.py\ 與 \python main.py 2330\，確認兩者皆由 Orchestrator 正確分流。
  - **估時**: 4h
- [x] **T4.2** [REQ-AGENT-02]: StrategyAnalyst Agent 化與提示詞建立
  - **描述**: 為策略分析師建立 Identity/Soul/Prompt，使其在 Native 模式下具備推理能力。
  - **輸入**: \strategies/turnaround_strategy.py\
  - **輸出**: \agents/StrategyAnalyst/\ 全套組件
  - **驗收標準**: 
    - Given 進入 V2 流程
    - When StrategyAnalyst 執行
    - Then 除選股清單外，必須產出具備邏輯深度的「策略洞察」
  - **估時**: 4h


---
📊 **任務統計**:
- 總任務數: 8
- 已完成任務: 8 (T1.1 - T4.1 全數完成)
- 剩餘 P0 任務: 0
- 總預估工時: 40h (最終執行 40h)
- 專案狀態: **COMPLETED** (Genesis V1.2)

📁 產出: genesis/v1.2/05_TASKS.md