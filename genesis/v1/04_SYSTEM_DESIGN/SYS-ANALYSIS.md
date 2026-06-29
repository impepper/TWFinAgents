# 系統設計 (System Design) - SYS-ANALYSIS

## 1. 概覽 (Overview)

**SYS-ANALYSIS (Analysis System - Tier 1)** 是 TWFinAgents 的數據採集與領域專業分析層。它由四個獨立的專家 Agent 組成，分別負責基本面、技術面、新聞情緒與產業研究。該系統旨在將雜亂的原始數據轉化為結構化的專業見解，為第二層級的對抗辯論提供紮實的論據支撐。

### 1.1 關聯需求
- **[REQ-001]**: 三層級多 Agent 協作架構 (Tier 1 平行採集)。
- **[REQ-002]**: 持久化進化機制 (載入個股分析經驗)。
- **[REQ-004]**: 透明化執行追蹤 (記錄採集意圖)。
- **[REQ-005]**: 產業觀察報告撰寫 (由產業研究員執行)。

---

## 2. 目標與非目標 (Goals & Non-Goals)

### 2.1 目標 (Goals)
- 實作四個領域專家的平行採集與分析邏輯。
- 確保數據獲取具備「MCP 優先，Web 補足」的韌性。
- 在輸出中嚴格區分「客觀數據 (JSON)」與「專業評論 (Markdown)」。
- 根據 `Evolution.md` 動態調整分析維度（如：電子股關注毛利，金融股關注呆帳）。

### 2.2 非目標 (Non-Goals)
- 本系統不負責最終的買賣決策合成（由 SYS-SYNTHESIS 負責）。
- 不負責全域的工作流調度（由 SYS-ORCH 負責）。

---

## 3. 核心組件 (Core Components)

### 3.1 Tier 1 分析師矩陣

| Agent ID | 專業領域 | 關鍵工具鏈 (MCP/Web) | 核心產出 |
| :--- | :--- | :--- | :--- |
| **FundamentalAnalyst** | 財務健康度、估值、成長性。 | `twstock`, `yfmcp` | 財務摘要表、估值位階分析。 |
| **TechnicalAnalyst** | 趨勢判斷、價量關係、指標。 | `yfmcp`, `twstock` | K 線型態解讀、支撐壓力位。 |
| **NewsSentimentAnalyst** | 媒體導向、重大訊息、社群脈動。 | `twstock`, `ddg-search` | 情緒評分、關鍵事件清單。 |
| **IndustryResearcher** | 產業地位、供應鏈、競爭對手。 | `yfmcp`, `ddg-search` | 產業地圖、競爭力矩陣。 |

---

## 4. 系統架構 (Architecture)

### 4.1 執行流程 (Parallel Execution)

```mermaid
sequenceDiagram
    participant Orch as Orchestrator
    participant Infra as SYS-INFRA
    participant Agents as Tier 1 Agents
    participant Tools as MCP/Web Tools

    Orchestrator->>Infra: 請求進化上下文 (Ticker)
    Infra-->>Orchestrator: 返回 Evolution.md 規則
    Orchestrator->>Agents: 並行啟動分析 (帶入規則)
    
    par 分析過程
        Agents->>Tools: 調用數據工具
        Tools-->>Agents: 返回原始數據
        Agents->>Agents: 執行數據校驗與 fallback
    end

    Agents->>Orchestrator: 返回 AnalysisReport (MD + JSON)
    Agents->>Infra: 紀錄 Trace 軌跡
```

---

## 5. 接口設計 (Interface Design)

### 5.1 輸出數據格式 (AnalysisReport)
每個 Tier 1 Agent 必須輸出統一封裝的結果，以便後續系統處理：

```json
{
  "agent_id": "FundamentalAnalyst",
  "ticker": "2330",
  "summary_md": "### 財務分析報告...", 
  "structured_data": {
    "key_metrics": {
      "pe_ratio": 25.4,
      "roe": 30.2,
      "revenue_yoy": 15.5
    },
    "data_source": "MCP:twstock",
    "data_quality": "HIGH"
  }
}
```

---

## 6. 詳細設計 (Detailed Design)

### 6.1 採集韌性策略 (Data Resilience)
1.  **第一優先級 (MCP)**：調用 `twstock` 或 `yfmcp` 獲取標準化金融數據。
2.  **異常處理**：若發生 Timeout 或 Rate Limit，調用 `SYS-INFRA.QuotaGuard` 執行指數退避重試。
3.  **第二優先級 (Web)**：若 MCP 數據缺失，啟動 `web_search` 抓取 Yahoo 財經、經濟日報等即時資訊，並由 LLM 進行清洗。

### 6.2 進化驅動的分析 (Evolution-Driven)
Agent 在啟動前必須閱讀 `Evolution.md`。
- **範例**：若 `Evolution.md` 紀錄「該股過去對營收月增率極度敏感」，則 `FundamentalAnalyst` 應在報告中強化營收動能的論述，而非僅列出財報數據。

---

## 7. 技術選型 (Technology Stack)

| 領域 | 選擇 | 理由 |
| :--- | :--- | :--- |
| **LLM 提示詞** | 結構化 XML + CoT | 提高工具調用的準確度與邏輯透明度。 |
| **併發處理** | Python Asyncio | 提升四大分析師並行工作的效率。 |
| **數據校驗** | Pydantic (選配) | 確保輸出 JSON 符合 `AnalysisReport` 結構。 |

---

## 8. Trade-offs & Alternatives (權衡與備選方案)

### 8.1 為什麼將產業研究員獨立出來？
- **背景**：原本考慮併入基本面分析。
- **戰略理由**：
  - **產業環境決定論**：一個具備前景的產業會為其中的公司創造巨大的「產業紅利」，增加其取得市場優勢與高獲利的機會。
  - **效益分析專精化**：獨立後的研究員能更專注於分析「產業環境帶來的具體效益」，而不僅僅是抓取數據。這有助於評估公司是否正處於強勁的產業風口。
- **技術權衡**：產業研究涉及大量非結構化 Web 數據與供應鏈映射，其處理邏輯與財務報表分析顯著不同，獨立後可確保產出質量的深度。

### 8.2 為什麼不使用單一強大的 Agent 完成所有事？
- **理由**：模型上下文窗口 (Context Window) 限制。將任務拆解給專家 Agent 可以減少雜訊干擾，提高數據採集的精確度，並支持不同層級的模型降級策略。

---

## 9. 安全性與性能 (Security & Performance)

- **隱私保護**：所有分析過程僅使用公開市場數據，不涉及用戶私密資訊。
- **性能優化**：Tier 1 的採集時間應控制在 60 秒內，透過非同步 IO 最小化等待。
