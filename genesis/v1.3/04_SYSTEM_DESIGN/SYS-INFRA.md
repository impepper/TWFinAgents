# 系統設計 (System Design) - SYS-INFRA (v3.0)

**System ID**: SYS-INFRA
**Project**: TWFinAgents V3
**Version**: 3.0
**Status**: Approved
**Author**: Antigravity (System Design Expert)
**Date**: 2026-05-19

---

## 1. 概覽 (Overview)

### 1.1 系統目的 (System Purpose)
`SYS-INFRA (Communication & Infrastructure System)` 是 TWFinAgents 的基礎設施、通訊與執行調度核心。在 V3 中，本系統除原有的 MessageBus、經驗進化引擎與 Tracing Logger 外，進一步擴展為**「API 接收、任務排程佇列與沙盒隔離啟動器」**，負責安全地接收外部請求，並在防止外部 API 配額耗盡的前題下，非同步拉起 V1 個股深度分析流程。

### 1.2 系統邊界 (System Boundary)
- **輸入 (Input)**：
  - 外部系統（如 TradingView、Slack 機器人）發送的 HTTP POST 請求（包含 `ticker` 參數）。
  - 各 Agent 運行期間產生的工具調用與思考事件（Tool/Thought Events）。
  - 各 Agent 產生的分析結論與歷史教訓（Evolution Insights）。
- **輸出 (Output)**：
  - 立即響應外部請求的 `202 Accepted` 狀態碼。
  - 使用 `subprocess` 於沙盒隔離環境中拉起的獨立 V1 個股分析進程。
  - 持久化記錄的 Execution Tracing Logs、SQLite 數據庫條目與 `Evolution.md`。
- **依賴系統 (Dependencies)**：
  - 依賴 Python 標準庫的進程管理（`subprocess`）、多線程（`threading`）與執行佇列（`queue`）。
  - 依賴 `SYS-DATA` 提供之 `storage.db` 記錄 API 調用以執行流控。
- **被依賴系統 (Dependents)**：
  - 全系統所有運行的 Agent 均依賴本系統的 MessageBus 與 Tracing 機制。
  - Webhook API 伺服器作為全系統的被動調用入口。

### 1.3 系統職責 (System Responsibilities)
**負責**：
- 接收與解析外部 Webhook 請求，校驗股票代號（Ticker）安全性。
- 提供記憶體內任務佇列（Task Queue），實現非同步與限制併發數的任務調度。
- 通過 `subprocess.Popen` 安全拉起獨立的 `main.py` CLI 個股分析流程（模擬 Skill 模式）。
- 管理 Agent 間的標準化訊息傳遞（MessageBus）並持久化至 SQLite。
- 管理 Tracing Logger，將各 Agent 運行的思維與工具呼叫過程寫入 `reports/Tracing/trace_{ticker}.md`。
- 管理 Evolution Engine，持久化 Agent 學習規則與產出 `Evolution.md`。

**不負責**：
- 不負責選股邏輯（由 `SYS-SCAN` 負責）。
- 不負責具體的財務指標與技術分析計算（由 `SYS-ANALYSIS` 負責）。
- 不負責 Excel 匯總文件的寫入與鎖控制（由 `SYS-REPORT` 負責）。

---

## 2. 目標與非目標 (Goals & Non-Goals)

### 2.1 目標 (Goals)
- **[G1] 異步即時響應**：Webhook API 在接收分析任務並推入佇列後，必須在 100ms 內回傳 `202 Accepted`。
- **[G2] 進程層級安全隔離**：使用 Subprocess 隔離執行 V1 任務，避免多個分析任務在同一進程內共享記憶體導致狀態污染。
- **[G3] 併發控制與防禦**：將 V1 Subprocess 併發執行數限制為 1（序列化執行），從物理上杜絕因併發過大導致外部 API（特別是 FinMind）被封鎖。
- **[G4] 防注入安全校驗**：嚴格校驗輸入之 `ticker`，阻斷惡意 Shell 注入攻擊。
- **[G5] 編碼與字元一致性**：所有日誌、報告與資料庫記錄均使用 UTF-8 編碼與繁體中文。

### 2.2 非目標 (Non-Goals)
- **[NG1]** 不使用 Redis、Celery 等外部隊列依賴，保持單機、文件型部署之輕量性。
- **[NG2]** 不提供 Webhook 的異步回呼（Callback）或 Webhook 輪詢 API，本次迭代不予考慮。

---

## 3. 背景與上下文 (Background & Context)

### 3.1 為什麼需要此系統？ (Why This System?)
在 V3 迭代中，外部觸發（如 TradingView 警報）需要能夠全自動拉起 TWFinAgents 的深度分析。由於 V1 分析流程會消耗大量 API 額度並產生顯著的系統記憶體佔用，如果直接在 FastAPI 的 Web 線程中同步導入與運行 Agent 工作流，將會面臨：
1. **API 超限崩潰**：多個請求同時觸發時，並行請求外部數據會直接打穿 API Limit（FinMind 600次/小時）。
2. **狀態污染與記憶體洩漏**：多個 Agent 實例在同一個 Python 虛擬機內並行運行，其全域變量與對話 Session 可能互相混淆。
3. **HTTP 逾時**：V1 深度策略分析通常需要數分鐘，同步等待會造成 HTTP 連線斷開。

因此，需要在 `SYS-INFRA` 引入輕量級 Web 服務、任務隊列與 Subprocess 沙盒啟動器。

**關聯PRD需求**：`[REQ-303]` (FastAPI), `[REQ-304]` (Task Queue), `[REQ-305]` (Sandbox Launcher), `[REQ-309]` (202 Response)。

### 3.2 限制條件 (Constraints)
- **環境約束**：必須能在 Windows/Linux 環境下無縫執行，特別是 Windows 環境下的 Python 子進程拉起。
- **依賴限制**：不能增加外部系統依賴（如 Redis/RabbitMQ/Docker），限使用 `fastapi` 與 `uvicorn` 作為 web 依賴。
- **安全性約束**：子進程執行時，必須確保 `ticker` 參數無法夾帶 shell 控制字元。

---

## 4. 系統架構 (Architecture)

### 4.1 系統架構圖 (Mermaid)

```mermaid
graph TD
    User[外部系統/TradingView] -->|POST /webhook/analyze| API[FastAPI Server: server.py]
    
    subgraph "SYS-INFRA (API & 佇列調度)"
        API -->|1. 參數驗證| Checker{Regex Checker}
        Checker -->|2. 通過| Queue[(InMemory TaskQueue)]
        API -.->|3. 立即返回 202 Accepted| User
        
        QueueWorker[Worker Thread] -->|4. 輪詢獲取任務| Queue
        QueueWorker -->|5. 啟動隔離沙盒| Launcher[Sandbox Launcher]
    end

    subgraph "Sandbox (進程隔離隔離區)"
        Launcher -->|6. subprocess.Popen| CLI[Python main.py {ticker}]
    end

    subgraph "SYS-DATA & Reports"
        CLI -->|7. 載入數據| DataGateway[Data Gateway]
        CLI -->|8. 生成報告| RepGen[Report Generator]
        CLI -->|9. 寫入總表| Consolidator[Excel Consolidator]
    end

    style API fill:#e1f5ff
    style Queue fill:#fff4e1
    style CLI fill:#e1ffe1
```

### 4.2 核心組件 (Core Components)

| 組件名稱 | 職責 | 技術棧 | 備註 |
| :--- | :--- | :--- | :--- |
| **FastAPI Web Server** | 作為 HTTP Webhook 接口入口，提供任務接收路由。 | FastAPI, Uvicorn | 運行於主進程，常駐背景服務。 |
| **Task Queue** | 用於任務排序與緩衝，實現 Rate Limiting。 | `queue.Queue` | Python 標準庫， thread-safe 佇列。 |
| **Queue Worker** | 背景單線程，依次取出隊列任務並監控執行。 | `threading.Thread` | 併發數限制為 1，保證順序執行與限流。 |
| **Sandbox Launcher** | 封裝 `subprocess.Popen`，以隔離進程執行 `main.py`。 | `subprocess` | 使用與當前伺服器一致的 `sys.executable` 執行。 |
| **MessageBus** | 各 Agent 間訊息傳遞的中介。 | SQLite (`storage.db`) | 提供 Agent 間狀態的持久化記錄。 |
| **Tracing Logger** | 將運行期間的所有工具呼叫與思維鏈路寫入 markdown。 | File-system | 輸出至 `reports/Tracing/trace_{ticker}.md`。 |

### 4.3 數據流 (Data Flow)

```mermaid
sequenceDiagram
    participant Ext as 外部系統
    participant API as FastAPI Server
    participant Queue as Task Queue
    participant Worker as Worker Thread
    participant Sub as Subprocess (main.py)
    
    Ext->>API: POST /webhook/analyze {"ticker": "2330"}
    API->>API: 驗證 ticker 是否為安全字元 (e.g. ^[A-Za-z0-9\.]+$)
    alt 驗證成功
        API->>Queue: 放入任務 (ticker)
        API-->>Ext: HTTP 202 Accepted {"status": "queued", "ticker": "2330"}
    else 驗證失敗
        API-->>Ext: HTTP 422 Unprocessable Entity
    end
    
    loop 任務輪詢
        Worker->>Queue: 獲取任務
        Queue-->>Worker: 返回 "2330"
        Worker->>Worker: 建立日誌文件 (logs/2330_timestamp.log)
        Worker->>Sub: subprocess.Popen(["python", "main.py", "2330"])
        Note over Sub: 獨立進程執行 V1 分析流，寫入 Excel 與產出報告
        Sub-->>Worker: 進程結束 (exit code)
        Worker->>Worker: 記錄執行狀態並關閉日誌
    end
```

---

## 5. 接口設計 (Interface Design)

### 5.1 Webhook API 接口

#### 5.1.1 POST /webhook/analyze `[REQ-303]` `[REQ-309]`
**用途**：外部請求觸發個股深度分析

**Request Payload**：
```json
{
  "ticker": "2330"
}
```
*註：`ticker` 必須為英數字加點號的組合（如：`2330`, `AAPL`, `2330.TW`），防注入過濾正則：`^[A-Za-z0-9\.]+$`。*

**Response (成功排入佇列 - 202 Accepted)**：
```json
{
  "status": "queued",
  "ticker": "2330",
  "message": "Task has been successfully queued for background execution."
}
```

**Response (參數格式不合規 - 422 Unprocessable Entity)**：
```json
{
  "detail": [
    {
      "loc": ["body", "ticker"],
      "msg": "string does not match regex pattern ^[A-Za-z0-9\\.]+$",
      "type": "value_error.str.regex"
    }
  ]
}
```

#### 5.1.2 GET /webhook/status
**用途**：查詢背景任務執行狀態與佇列長度

**Response (200 OK)**：
```json
{
  "queue_size": 2,
  "current_task": "2330",
  "uptime_seconds": 3600
}
```

---

## 6. 資料模型 (Data Model)

### 6.1 記憶體內佇列任務結構
```python
@dataclass
class AnalyzeTask:
    ticker: str
    timestamp: float
    request_id: str  # UUID v4
```

### 6.2 SQLite 執行軌跡表 (Trace Log Schema)
於 `storage.db` 中定義 `execution_traces` 以供 API 與 Agent 調用回溯：
```sql
CREATE TABLE IF NOT EXISTS execution_traces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id VARCHAR(36) NOT NULL,
    ticker VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL, -- 'QUEUED', 'RUNNING', 'SUCCESS', 'FAILED'
    start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    end_time DATETIME,
    exit_code INTEGER,
    log_path TEXT
);
```

---

## 7. 技術選型 (Technology Stack)

| 領域 | 選擇 | 理由 |
| :--- | :--- | :--- |
| **Web 框架** | **FastAPI** | 高性能、非同步異步支持、內建 Pydantic 資料驗證，能快速自動生成 Swagger/OpenAPI 文件。 |
| **Web 伺服器** | **Uvicorn** | FastAPI 官方推薦的高效能 ASGI 伺服器。 |
| **佇列管理** | **`queue.Queue`** | 執行環境僅需單機，Python 標準庫自帶的 Queue 能在多線程環境下保證 thread-safe，免除 Redis/RabbitMQ 等重度組件。 |
| **沙盒進程** | **`subprocess.Popen`** | 確保分析任務與 Web API 服務的進程與記憶體邊界徹底隔離，提供可靠的沙盒機制。 |

---

## 8. Trade-offs & Alternatives (權衡與備選方案)

### 8.1 為什麼選擇 Subprocess 隔離執行，而不是直接在 FastAPI 進程中呼叫代碼？
- **方案 A: 進程內調用 (Import & Run)**
  - ❌ **缺點**：
    - Python 的全域解釋器鎖（GIL）與 Agent 內部的同步 Blocking I/O 會卡死 Web 線程。
    - 各個 Agent 使用的全域變量與 Session 狀態在併發時極易互相污染。
    - 記憶體消耗無法在分析完成後被釋放，易造成內存洩漏。
- **方案 B: 子進程隔離 (Subprocess.Popen) (✅ 採用)**
  - ✅ **優點**：
    - **完全隔離**：操作系統層級的進程隔離，分析進程結束後，所有內存垃圾自動被 OS 回收，不污染伺服器。
    - **一致性**：執行命令為 `python main.py {ticker}`，與開發/手動測試時的 `@tw-fin-agents` CLI 入口行為 100% 一致。
    - **非阻塞**：藉由背景線程調度 `Popen`，不佔用 FastAPI 的異步協程 event loop。

### 8.2 為什麼使用 stdlib `queue` + `threading`，而不是 Celery/Redis？
- **方案 A: Celery + Redis**
  - ❌ **缺點**：Windows 環境對 Celery 支援極差；且在使用者機器上需要額外啟動 Redis 服務，大幅增加安裝與部署門檻，違背了 Skill 的「無狀態、解壓即用」原則。
- **方案 B: `queue.Queue` + `threading.Thread` (✅ 採用)**
  - ✅ **優點**：
    - **零配置**：純 Python 標準庫實作，不需要安裝任何外部服務，無縫支持 Windows 與 Linux。
    - **極簡流控**：透過將背景 Worker 線程數限制為 1，自動實現「串行佇列」，自然完成 FinMind API 每分鐘與每小時的速率控管。

---

## 9. 安全性考慮 (Security Considerations)

### 9.1 防範命令注入 (Command Injection)
由於我們使用 `subprocess` 執行 CLI，必須防止惡意傳參（例如：傳入 `2330 & del /f /q *` 等惡意代碼）。
- **緩解措施**：
  1. `ticker` 參數必須嚴格匹配 Pydantic 的正則表達式：`^[A-Za-z0-9\.]+$`，不允許出現空格、分號、管道符（`|`）或背景執行符（`&`）。
  2. 調用 `subprocess.Popen` 時，**將 `shell` 參數設為 `False`**（在傳遞 List 參數時），避免呼叫系統 Shell 進行二次解析，從根本上免疫命令注入。

### 9.2 API 密鑰防洩漏
日誌記錄與 Tracing 必須屏蔽任何環境變量中的敏感金鑰（如 `FINMIND_TOKEN` 等）。

---

## 10. 性能考慮 (Performance Considerations)

### 10.1 佇列節流 (Throttling) 與資源控制
由於 V1 分析需要較高的 CPU 與記憶體，將背景 Worker 併發限制為 1：
- 避免因多檔股票並行分析導致 CPU 佔用率達到 100%。
- 順序執行能與 SQLite 快取機制（`finmind_cache.db`）配合得最好。

### 10.2 子進程日誌重定向
子進程的 `stdout` 與 `stderr` 必須重定向至獨立的日誌文件（如 `reports/logs/{ticker}_{timestamp}.log`），防止緩衝區（Buffer）溢出導致子進程卡死。

---

## 11. 測試策略 (Testing Strategy)

### 11.1 單元測試 (Unit Testing)
- **測試工具**：`pytest`
- **測試重點**：
  - 驗證 Webhook 輸入 `ticker` 的正則驗證器，確保不安全字元被拒絕（422 錯誤）。
  - 驗證 `queue.Queue` 在併發寫入時的線程安全。

### 11.2 集成測試 (Integration Testing)
- **測試工具**：`pytest` + FastAPI `TestClient`
- **測試場景**：
  - 模擬 POST 請求發送安全 Ticker，檢查是否立即收到 202 狀態碼並排入隊列。
  - Mock `subprocess.Popen` 以避免在測試時真的啟動完整 Agent 流，確認 Worker Thread 能正確讀取隊列並拉起 Popen。

### 11.3 系統端到端測試 (E2E Testing)
- 啟動 `server.py`，使用 `curl` 或 `Postman` 發送台股與美股分析請求，檢查 `reports/` 下是否確實生成了對應的 markdown 報告，且 Excel 彙整表中新增了該數據。
- 連續併發發送 5 檔個股分析，確認伺服器沒有崩潰，且 5 個任務在背景以序列化方式（一檔接著一檔）執行完成。
