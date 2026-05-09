# 系統設計 (System Design) - SYS-INFRA

## 1. 概覽 (Overview)

**SYS-INFRA (Communication & Infrastructure System)** 是 TWFinAgents 的基礎設施與通訊核心。它不直接參與金融數據的分析邏輯，而是負責所有 Agent 間的訊息傳遞、執行軌跡的透明化記錄、歷史經驗的持久化管理，以及對抗外部 API 限制與模型配額耗盡的韌性機制。

### 1.1 關聯需求
- **[REQ-002]**: 持久化進化機制 (Evolution & Self-Optimization)。
- **[REQ-003]**: 標準化通訊協議 (Agent Protocol)。
- **[REQ-004]**: 透明化執行追蹤 (Execution Tracing)。
- **[REQ-006]**: Antigravity 技能規範符合性。

---

## 2. 目標與非目標 (Goals & Non-Goals)

### 2.1 目標 (Goals)
- 提供強型別且具備持久化能力的 Agent 間通訊機制。
- 實現受 `trace` 參數控制的精確工具調用記錄與過程報告存儲。
- 管理 Agent 的自我進化生命週期，包括 `Evolution.md` 的更新與歷史會話的回溯。
- 提供自動化的 API 頻率限制避讓與 LLM 模型降級切換。
- 確保所有輸出符合繁體中文與 UTF-8 編碼規範。

### 2.2 非目標 (Non-Goals)
- 本系統不負責具體的金融指標計算邏輯。
- 不負責用戶介面 (UI) 的渲染。
- 不維護外部資料庫（採用本地文件系統作為存儲）。

---

## 3. 背景與上下文 (Background & Context)

在多 Agent 協作環境中，數據的一致性與執行的透明度是決策可靠性的基礎。特別是在金融領域，每一筆判斷的「證據鏈」必須可追溯。此外，由於 MCP 工具與 LLM API 普遍存在頻率限制與配額風險，系統必須在基礎設施層面提供緩衝與故障轉移能力。

---

## 4. 系統架構 (Architecture)

### 4.1 架構圖 (Mermaid)

```mermaid
graph TD
    subgraph "SYS-INFRA (核心基礎設施)"
        Bus[MessageBus]
        EvEng[Evolution Engine]
        Trace[Tracing Logger]
        QGuard[Quota & Rate Guard]
    end

    subgraph "External/Data"
        Memory[(/memory 存儲)]
        TracingDir[(/reports/Tracing 存儲)]
        EvolutionMD[(Evolution.md)]
    end

    Agents[All Agents] -- "AgentMessage" --> Bus
    Bus -- "Persist" --> Memory
    
    Agents -- "Tool Events" --> Trace
    Trace -- "Write Log" --> TracingDir
    
    Agents -- "Fetch/Update" --> EvEng
    EvEng <--> EvolutionMD
    
    Agents -- "Request Tool/LLM" --> QGuard
    QGuard -- "Backoff/Fallback" --> Agents
```

### 4.2 核心組件 (Core Components)

| 組件名稱 | 職責 | 關鍵特性 |
| :--- | :--- | :--- |
| **MessageBus** | Agent 間的訊息路由器。 | 支援同步/非同步通訊，所有訊息持久化至 `memory/`。 |
| **Evolution Engine** | 管理 Agent 的歷史經驗。 | 支援解析 `session_*.json` 並更新 `Evolution.md` 的「優化建議」。 |
| **Tracing Logger** | 記錄工具調用軌跡。 | 當 `trace=true` 時，將 MCP 調用的輸入、輸出與意圖紀錄為 Markdown。 |
| **Quota Guard** | 流量與配額防護。 | 實作「令牌桶 (Token Bucket)」限流與「模型自動降級 (Gemini Pro -> Flash)」。 |

---

## 5. 接口設計 (Interface Design)

### 5.1 通訊協議 (AgentMessage)
```python
class AgentMessage:
    session_id: str
    sender: str        # e.g., "FundamentalAnalyst"
    receiver: str      # e.g., "BullishResearcher"
    msg_type: str      # "DATA", "DEBATE", "VERDICT"
    content: dict      # 實際數據內容
    timestamp: str
```

### 5.2 基礎設施 API (Infrastructure API)
- `infra.bus.send(msg: AgentMessage)`: 發送並紀錄訊息。
- `infra.evolution.load_context(ticker: str)`: 獲取該個股的歷史優化規則。
- `infra.tracing.log_event(agent: str, tool: str, action: str, result: str)`: 記錄工具操作。
- `infra.guard.execute(task: Callable, model_priority: List[str])`: 帶有配額保護的任務執行。

---

## 6. 數據模型 (Data Model)

### 6.1 進化經驗庫 (Evolution.md)
每個 Agent 擁有獨立的 Markdown 經驗庫，專注於「自我優化」與「規則沉澱」。

```markdown
# Evolution - [Agent Name]

## 歷史教訓 (Historical Lessons)
- [YYYY-MM-DD] [2330] 發現毛利率與庫存水位存在高度負相關，未來應優先交叉檢查。
- [YYYY-MM-DD] [1815] 技術面分析忽略了週線級別的背離，需強化長週期視角。

## 推薦規則 (Applied Rules)
- IF sector == "Semiconductor" THEN weight(GrossMargin) += 20%
```

### 6.2 實體記憶庫 (Memory.md)
每個 Agent 擁有獨立的 Markdown 記憶庫，專注於「持久化狀態」與「特定個股事實」。

```markdown
# Memory - [Agent Name]

## 追蹤個股 (Tracked Entities)
- **2330**: 目前處於 3 奈米產能擴張期，預計 Q4 貢獻營收。
- **2317**: 注意與 NVIDIA 的 GB200 供應鏈排程。

## 待辦事項 (Ongoing Tasks)
- [ ] 追蹤聯發科 (2454) 的旗艦晶片發表會日期。
```

---

## 7. 技術選型 (Technology Stack)

| 領域 | 選擇 | 理由 |
| :--- | :--- | :--- |
| **編碼** | UTF-8 | 跨平台相容性（Windows/Linux）。 |
| **通訊** | Python Dataclasses | 強型別檢查，易於轉換為 JSON。 |
| **限流** | Tenacity | 成熟的指數退避 (Exponential Backoff) 與重試機制。 |
| **存儲** | File-based (JSON/MD) | 符合 Antigravity 部署規範，無外部 DB 依賴。 |

---

## 8. Trade-offs & Alternatives (權衡與備選方案)

### 8.1 為什麼選擇文件系統而不是 SQLite/Redis？
- **優點**：極致的便攜性。Antigravity Skill 需要能夠在用戶環境下「解壓即用」，不需要安裝與配置數據庫服務器。
- **權衡**：併發寫入時可能存在競爭 (Race Condition)，但在 TWFinAgents 的單個 Session 流程中，Agent 執行多為循序或受限併發，文件鎖 (File Locking) 已足以應付。

### 8.2 為什麼在 Infra 層處理模型降級？
- 若將模型切換邏輯寫在每個 Agent 內部，代碼將變得極難維護。統一由 `QuotaGuard` 處理，可以確保全系統在配額耗盡時保持一致的降級策略。

---

## 9. 安全性考慮 (Security Considerations)

- **日誌去敏感化**：Tracing Log 必須過濾掉 API Keys 與授權 Token。
- **目錄權限**：確保 `reports/` 與 `memory/` 目錄在執行環境下具備寫入權限。

---

## 10. 性能考慮 (Performance Considerations)

- **I/O 優化**：對於頻繁的 Tracing 記錄，應考慮使用內存緩衝 (Buffer)，在分析結束或達到閾值時一次性寫入磁碟，避免頻繁觸發 SSD/HDD 寫入。
- **文件清理**：提供自動清理過期 Tracing Log 的機制，防止磁碟空間被過程檔案佔滿。
