# 系統設計文檔：分析系統 (SYS-ANALYSIS) - v2.1

## 1. 概覽 (Overview)
`SYS-ANALYSIS (Tier 1: Research)` 是 TWFinAgents 的專業智庫層。在 v2 中，該系統從「自力更生型數據採集」進化為「記憶增強型深度研究」。它由四個領域專家 Agent 組成，負責將 `DataGateway` 提供的標準化數據轉化為具備歷史連續性的專業見解。

## 2. 目標與非目標 (Goals & Non-Goals)
### 目標
- **數據解耦**: 所有的 Agent 統一透過 `SYS-DATA` 的 `DataGateway` 獲取數據 [ADR-001]。
- **記憶增強分析**: 在分析前自動回想 `insight_memory`，確保研究具備歷史背景與演化能力 [ADR-004]。
- **專業化分工**: 實作基本面、技術面、情緒面與產業面的並行深度分析。
- **證據鏈回饋**: 每次分析的關鍵推導過程需寫入 `analysis_traces`。

### 非目標
- 不負責 API 頻率控管（由 `SYS-DATA` 負責）。
- 不負責全市場初篩（由 `SYS-SCAN` 負責）。

## 3. 背景與上下文 (Background & Context)
在 v1 中，Agent 容易出現「每次分析都像第一次認識這支股票」的問題。v2 透過與 SQLite 存儲的整合，讓 `FundamentalAnalyst` 能繼承過去的教訓，提升分析的針對性。

## 4. 系統架構 (Architecture)

### 4.1 Tier 1 協作架構
```mermaid
graph TD
    User -->|Ticker| Orchestrator
    Scan[SYS-SCAN] -->|Shortlist| Orchestrator
    
    subgraph "SYS-ANALYSIS (Tier 1)"
        SA[StrategyAnalyst: 獨立選股篩選]
        IR[IndustryResearcher: 產業鏈與板塊分析]
        FA[FundamentalAnalyst]
        TA[TechnicalAnalyst]
        NSA[NewsSentimentAnalyst]
    end

    SA -->|輸出選股清單| IR
    IR -->|產業鏈分析| SA
    SA -->|整合產出| FinalOutput[發現潛力股報告]

    subgraph "SYS-DATA (Support)"
        DG[DataGateway]
        IM[(insight_memory)]
    end

    Orchestrator --> SA
    SA -->|發布研究任務| FA & TA & NSA & IR
    SA & FA & TA & NSA & IR -->|Request Data| DG
    SA & FA & TA & NSA & IR -->|Recall Context| IM
```

### 4.2 核心組件 (v2 升級版)

#### 4.2.1 StrategyAnalyst (策略分析師) - **獨立選股層**
- **職責**: 專注於執行「選股篩選機制」，目前獨立於 Tier 1/2/3 深度研究工作流之外。
- **篩選核心**: 從量化因子（轉機股、成長股）出發，產出具備初步潛力的個股名單。

#### 4.2.2 IndustryResearcher (產業研究員) - **板塊潛力挖掘**
- **新增職責**: 接收來自 `StrategyAnalyst` 的選股清單，進行二次產業維度過濾與挖掘。
- **產業分析流程**:
    1.  **產業聚合**: 將篩選出的個股按產業分類（如：半導體、AI 伺服器）。
    2.  **鏈路分析**: 分析該板塊的上下游關係，識別哪些子板塊 (Sub-sectors) 正集體處於轉機點。
    3.  **動能評估**: 從中找出最具獲利成長潛力的「產業板塊/產業鏈」，而不僅僅是單一個股。
    4.  **Top-Down 映射**: 標定個股在該潛力鏈中的關鍵位置。

#### 4.2.3 專家矩陣 (FA, TA, NSA)
- **職責**: 執行具體個股的垂直鑽研。
- **數據對比**: 透過 `DataGateway` 獲取同業對比數據。

### 4.3 篩選與分析工作流 (Workflow)

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant SA as StrategyAnalyst
    participant SCAN as SYS-SCAN
    participant EX as Experts (FA/TA/NSA/IR)

    O->>SA: 啟動策略 (轉機股/成長股)
    SA->>SCAN: 執行量化篩選 (Tier 0)
    SCAN-->>SA: 候選清單 (Candidates)
    SA->>SA: 記憶過濾 (Recall insight_memory)
    SA->>IR: 輸出選股清單 (Candidates)
    IR->>IR: 板塊潛力挖掘與鏈路分析
    IR-->>SA: 提交產業潛力數據
    SA->>SA: 合成「發現潛力股」完整報告
    SA->>O: 產出報告 (發現潛力股_YYYYMMDD.pdf)
```
1. **FundamentalAnalyst**: 重點在於利用 FinMind 原生指標進行轉機股評估（如：現金流週轉速度）。
2. **TechnicalAnalyst**: 適配 `yfmcp` 與 `twstock` 的標準化收盤數據。
3. **IndustryResearcher**: 作為掃描與分析的橋樑，負責「趨勢標籤」的生成。

## 5. 接口設計 (Interface Design)

### 5.1 分析指令載荷 (Input Payload)
```json
{
  "ticker": "2330",
  "historical_insights": [
    {"tag": "庫存預警", "content": "上次法說會提到庫存去化緩慢"}
  ],
  "focus_metrics": ["GrossMargin", "InventoryTurnover"]
}
```

### 5.2 研究產出標準 (Output Format)
- **Data (JSON)**: 關鍵指標矩陣。
- **Verdict (Markdown)**: 專業定性評論。
- **Evolution Suggestion**: 建議更新至 `insight_memory` 的新觀察。

## 6. 技術選型 (Technology Stack)
- **Agent Framework**: 繼承 PascalCase 命名規範的 Agent 類。
- **Data Handling**: `Pydantic` 用於驗證來自 `DataGateway` 的模型。
- **Prompt Engineering**: 強化「回想 (Recall)」與「驗證 (Verify)」的提示詞模板。

## 7. Trade-offs & Alternatives
- **數據緩存 vs. 即時獲取**
    - *Decision*: 優先從 `DataGateway` 緩存讀取。
    - *Reason*: Tier 1 分析通常在掃描之後，掃描時已快取數據，可大幅降低 API 負擔。
- **單一報告 vs. 分散報告**
    - *Decision*: 各專家輸出獨立 JSON，由下一層 Tier 2 合成。
    - *Reason*: 保持模組化，方便單獨調試某個分析師。

## 8. 安全性與性能 (Security & Performance)
- **性能**: 四個 Agent 應異步平行啟動。
- **安全性**: 所有 Agent 的 Thought Process 必須紀錄，以防 LLM 幻覺。

## 9. 測試策略 (Testing Strategy)
- **穩定性測試**：當 `DataGateway` 回傳空數據時，Agent 應能基於 `insight_memory` 進行「歷史回顧」分析。

---
*由 Antigravity System Designer 生成 (v2.1)*
