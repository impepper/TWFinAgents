# 任務清單 (Task List) - TWFinAgents v2

## 1. 依賴圖 (Dependency Graph)

`mermaid
graph TD
    T1.1[初始化 SQLite 存儲] --> T1.2[實現 DataGateway 封裝層]
    T1.2 --> T2.1[實現 StrategyAnalyst 篩選機制]
    T1.2 --> T3.1[適配 Tier 1 專家 Agent]
    
    T2.1 --> T2.2[IndustryResearcher 產業鏈分析擴展]
    T2.2 --> T2.3[產出 發現潛力股報告]
    
    T3.1 --> T3.2[Tier 2/3 對抗辯論與合成優化]
    T3.2 --> T4.1[ReportAssembler 與 PDF 標準化]
    T2.3 --> T4.1
`

## 2. 任務拆解 (WBS)

### T1: 數據底層與基礎設施 (SYS-DATA & SYS-INFRA)
- [ ] **T1.1** [REQ-DATA-01]: 初始化 SQLite 存儲模組
  - **描述**: 建立 \storage.db\，定義 \insight_memory\ 與 \nalysis_traces\ 數據表。
  - **輸入**: \SYS-DATA.md\ 模式定義
  - **輸出**: \shared/storage.py\
  - **驗收標準**: 
    - Given 資料庫路徑已配置
    - When 呼叫初始化方法
    - Then 成功建立 \.db\ 檔案且具備正確的 Table Schema
  - **驗證說明**: 使用 \sqlite3\ 指令列工具檢查表結構是否存在；執行插入與讀取測試。
  - **估時**: 2h
- [ ] **T1.2** [REQ-DATA-02]: 實現 DataGateway 統一數據網關
  - **描述**: 封裝 FinMind, twstock, yfmcp，提供標準化財務指標 API。
  - **輸入**: \shared/storage.py\, 各 MCP 工具文檔
  - **輸出**: \shared/data_gateway.py\
  - **驗收標準**: 
    - Given 提供股票代號
    - When 呼叫指標獲取方法
    - Then 返回結構化的財務與技術面 JSON 數據，且能自動緩存至 SQLite
  - **驗證說明**: 呼叫 API 並檢查是否正確合併了不同來源的數據；檢查 SQLite 緩存命中邏輯。
  - **估時**: 6h

### T2: 選股與產業研究模組 (SYS-SCAN & SYS-ANALYSIS)
- [ ] **T2.1** [REQ-SCAN-01]: 實現 StrategyAnalyst 市場篩選器
  - **描述**: 根據定義的選股機制（如：轉機股、成長股）執行廣域掃描。
  - **輸入**: \shared/data_gateway.py\
  - **輸出**: \gents/StrategyAnalyst/\, \strategies/\
  - **驗收標準**: 
    - Given 選股策略已載入
    - When 執行掃描任務
    - Then 產出符合條件的候選名單 (Candidates List)
  - **驗證說明**: 執行掃描並對比手動計算的指標結果；檢查名單是否正確持久化至資料庫。
  - **估時**: 8h
- [ ] **T2.2** [REQ-ANAL-01]: IndustryResearcher 職責擴展 (產業鏈分析)
  - **描述**: 接收 SA 的候選清單，進行板塊挖掘與獲利動能潛力分析。
  - **輸入**: StrategyAnalyst 候選清單
  - **輸出**: 產業潛力數據包 (JSON/MD)
  - **驗收標準**: 
    - Given 收到候選股票
    - When 執行板塊分析邏輯
    - Then 產出包含產業鏈上下游、瓶頸分析與板塊潛力評級的結果
  - **驗證說明**: 檢查輸出內容是否涵蓋了 StrategyAnalyst 清單中股票所屬的產業鏈分析。
  - **估時**: 6h
- [ ] **T2.3** [REQ-REP-01]: 產出「發現潛力股報告」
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
- [ ] **T3.1** [REQ-ANAL-02]: 適配 Tier 1 專家 Agent 至 DataGateway
  - **描述**: 修改 FA, TA, NSA 的數據獲取邏輯，由 DataGateway 統一供應。
  - **輸入**: \shared/data_gateway.py\
  - **輸出**: 更新後的 \gents/\ 下各專家模組
  - **驗收標準**: 
    - Given 專家 Agent 啟動
    - When 執行分析
    - Then 數據來源正確切換為 DataGateway，分析邏輯不受損
  - **驗證說明**: 執行單個 Agent 測試，確認其能從 DataGateway 取得財務/技術數據並產出報告。
  - **估時**: 4h
- [ ] **T3.2** [REQ-SYNT-01]: 對抗辯論與記憶溯源優化
  - **描述**: Bull/Bear 辯論增加 \insight_memory\ 參考邏輯，優化 SynthesisAgent 合成路徑。
  - **輸入**: \shared/storage.py\, \insight_memory\ 數據
  - **輸出**: 更新後的 \SYS-SYNTHESIS\ 組件
  - **驗收標準**: 
    - Given 進入對抗辯論
    - When Bull/Bear 發表見解
    - Then 必須包含對歷史相似案例 (Memory) 的引用或反駁
  - **驗證說明**: 檢查 \nalysis_traces\ 記錄，確認辯論內容中是否包含記憶引用的證據。
  - **估時**: 6h

### T4: 報告系統與標準化 (SYS-REPORT)
- [ ] **T4.1** [REQ-REP-02]: ReportAssembler 與 PDF 生成優化
  - **描述**: 標準化《投資策略》與《產業觀察》報告，統一 CSS 與字體設置。
  - **輸入**: Tier 3 合成結果, \md2pdf-mcp\
  - **輸出**: \ReportAssembler\ 組件, 統一 CSS
  - **驗收標準**: 
    - Given 辯論決策完成
    - When 生成報告
    - Then 產出具備繁體中文適配、專業排版與命名規範的 PDF
  - **驗證說明**: 檢查不同作業系統下的字體渲染；確認免責聲明強制插入邏輯。
  - **估時**: 4h

---
📊 **任務統計**:
- 總任務數: 8
- P0 任務: 3 (T1.1, T1.2, T2.1)
- 總預估工時: 40h

📁 產出: genesis/v2/05_TASKS.md