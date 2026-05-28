# 系統設計文檔：合成系統 (SYS-SYNTHESIS) - v2.1

## 1. 概覽 (Overview)
`SYS-SYNTHESIS (Tier 2 & 3: Consensus & Strategy)` 是 TWFinAgents 的決策核心。在 v2 中，該系統透過「對抗式辯論 (Adversarial Debate)」與「記憶溯源 (Memory Provenance)」消除分析偏誤，產出具備風控硬約束的投資報告。

## 2. 目標與非目標 (Goals & Non-Goals)
### 目標
- **消除偏誤**: 透過 Bull/Bear Agent 雙輪對抗，強制挖掘數據背後的風險與機會。
- **記憶連貫性**: 辯論時必須參考 `insight_memory` 中的歷史評價。
- **結構化決策**: 決策過程必須完整記錄於 `analysis_traces` 供後續審計。
- **風控優先**: 最終建議必須經過風控矩陣 (Risk Matrix) 的硬性檢核。

### 非目標
- 不負責原始數據採集（由 `SYS-ANALYSIS` 負責）。
- 不負責低級別的資料格式轉換（由 `DataGateway` 負責）。

## 3. 系統架構 (Architecture)

### 3.1 辯論與合成流程
```mermaid
graph TD
    Data[Tier 1 Results] --> Bull[BullAgent: 多方論證]
    Data --> Bear[BearAgent: 空方質疑]
    
    subgraph "Tier 2: 對抗辯論"
        Bull <-->|反駁/補充| Bear
    end

    subgraph "Tier 3: 戰略合成"
        Bull & Bear --> SA[SynthesisAgent: 最終裁決]
        IM[(insight_memory)] -->|提供歷史經驗| SA
        SA -->|驗證決策| Risk[RiskMatrix]
    end

    SA -->|產出正式報告| Report[Final Report]
    SA -->|紀錄過程與 Insight| Trace[(analysis_traces)]
```

### 3.2 關鍵組件
1. **Bull/Bear Agents**: 實作對抗邏輯。v2 中，空方 Agent 會被賦予更高的權限去查閱 `insight_memory` 中的失敗案例。
2. **SynthesisAgent**: 負責「最終裁決與降噪」。將衝突的專業見解轉化為具體的進場參數。
3. **RiskMatrix (風控矩陣)**: 硬編碼邏輯，如「若停損區間 > 10% 則強制 REJECTED」。

## 4. 接口設計 (Interface Design)

### 4.1 輸入需求 (Request)
- 四大專家 Agent 的輸出內容。
- 近期 5 筆相關 Ticker 的 `insight_memory`。

### 4.2 輸出標準 (Final Output)
- **交易建議**: `LONG`, `SHORT`, 或 `OBSERVE`。
- **目標區間**: 入場、目標一、目標二、停損。
- **辯論摘要**: 多空分歧點與最後裁決理由。

## 5. 數據模型 (Data Model)
### 5.1 辯論追蹤表 (analysis_traces)
| 欄位 | 說明 |
| :--- | :--- |
| `session_id` | 會話 ID |
| `step` | 辯論輪次 (Round 1/2) |
| `agent_role` | Bull/Bear/Synthesis |
| `content` | 原始辯論文字 |
| `key_evidence` | 引用自 DataGateway 的關鍵數據 |

## 6. Trade-offs & Alternatives
- **單輪 vs. 雙輪辯論**
    - *Decision*: 採雙輪對抗。
    - *Reason*: 第一輪通常只有陳述，第二輪才能真正針對對方的數據漏洞進行攻擊，有效減少幻覺。
- **人工介入決策**
    - *Decision*: 機器合成，但提供完整的 Tracing 供人類覆核。
    - *Reason*: 追求全自動化掃描效率。

## 7. 安全性與性能 (Security & Performance)
- **性能**: 合成層對 LLM 的 Token 消耗較大，應使用高上下文窗口的模型（如 Claude 3.5 Sonnet）。
- **安全**: 嚴防 LLM 針對風控規則進行「越獄」解釋，風控指標需有代碼層級的硬性 Check。

## 8. 測試策略 (Testing Strategy)
- **壓力測試**：輸入完全矛盾的數據（如：營收成長 100% 但毛利為負），觀察 SynthesisAgent 是否能正確識別風險。

---
*由 Antigravity System Designer 生成 (v2.1)*
