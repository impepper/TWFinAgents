# 系統設計文檔：數據供應與存儲系統 (SYS-DATA) - v2.1

## 1. 概覽 (Overview)
`SYS-DATA` 是 TWFinAgent v2 的核心中樞。它整合了數據網關 (Gateway) 與 統一存儲池 (Unified Storage Pool)。本系統不僅負責獲取多源金融數據，還承載了 Agent 的全域記憶與全域限流狀態，是實現「演化式研究」的技術基石。

## 2. 目標與非目標 (Goals & Non-Goals)
### 目標
- **全域記憶持久化**: 透過 SQLite 實現 Agent 長期記憶 (Evolution Memory) 的結構化存儲 [ADR-004]。
- **跨進程限流**: 利用資料庫鎖實現精確的 FinMind API 頻率控管 [REQ-202, ADR-002]。
- **指標標準化**: 提供 DataGateway 統一計算邏輯，屏蔽 FinMind/twstock/yfmcp 的源差異。
- **追蹤與回想**: 允許 Agent 根據代碼或標籤「回想」過去的分析決策。

### 非目標
- 本系統不充當通用的大型向量數據庫（僅保留 SQLite 擴展的可能性）。
- 不負責處理原始非結構化文件（如 PDF 原件）的存儲。

## 3. 系統架構 (Architecture)

### 4.1 存儲層級設計
```mermaid
graph TD
    subgraph "SYS-DATA"
        DG[DataGateway]
        MM[MemoryManager]
        RL[RateLimiter]
        
        subgraph "SQLite Storage (storage.db)"
            T_RL[rate_limit_logs]
            T_MEM[insight_memory]
            T_TRC[analysis_traces]
            T_CACHE[metrics_cache]
        end
    end

    DG -->|Cache Lookup| T_CACHE
    DG -->|Quota Check| T_RL
    MM -->|Store/Query| T_MEM
    MM -->|Trace Logs| T_TRC
```

### 4.2 核心數據表設計 (Schema)
1. **`insight_memory`**: 儲存 Agent 對產業或個股的定性洞察。
   - `id`: INTEGER PRIMARY KEY
   - `symbol`: VARCHAR(10) - 個股或板塊代碼
   - `content`: TEXT - 記憶內容
   - `tags`: TEXT - JSON 格式標籤 (e.g., ["轉機", "AI鏈"])
   - `weight`: FLOAT - 信心權重
   - `timestamp`: DATETIME
2. **`analysis_traces`**: 儲存分析過程中的關鍵決策鏈。
   - `task_id`: UUID
   - `agent_role`: VARCHAR(30)
   - `process`: TEXT - 思考路徑
   - `result`: TEXT - 該階段結論

## 5. 接口設計 (Interface Design)

### 5.1 MemoryManager 接口
```python
class MemoryManager:
    def record_insight(self, symbol: str, content: str, tags: List[str]):
        """將分析洞察存入長期記憶"""
        pass

    def recall(self, symbol: str = None, tags: List[str] = None) -> List[dict]:
        """根據代碼或標籤進行相關記憶回想"""
        pass
```

### 5.2 DataGateway 擴展
```python
class DataGateway:
    # 增加對緩存與記憶的集成
    def get_standardized_metrics(self, symbol: str) -> dict:
        """嘗試從 Cache 讀取，否則從 API 獲取並寫入 Cache"""
        pass

    def get_finmind_data(self, dataset: str, data_id: str, start_date: Optional[str] = None) -> dict:
        """調用內置 finmind skill 獲取台美股盤後、籌碼、財報與總經數據作為備用與補充數據源"""
        pass
```

## 6. 技術選型 (Technology Stack)
- **Database**: SQLite (啟用 WAL 模式以支援並發讀寫)。
- **ORM/Access**: 原生 `sqlite3` 或 `SQLAlchemy` (核心追求簡潔與效能)。
- **Model**: `Pydantic` 用於數據邊界驗證。

## 7. Trade-offs & Alternatives
- **記憶存儲：SQLite vs. Vector DB**
    - *Decision*: 優先使用 SQLite。
    - *Reason*: 專案規模尚不需要維護獨立的向量資料庫。SQLite 的結構化標籤查詢已能滿足目前 90% 的回想需求。
- **限流方式：SQLite vs. Memory-mapped File**
    - *Decision*: 選擇 SQLite。
    - *Reason*: 雖然 `mmap` 更快，但 SQLite 提供的查詢能力（如：統計一小時內請求分佈）對後續優化更有價值。

## 8. 安全性與性能 (Security & Performance)
- **並發處理**: 強制開啟 `PRAGMA journal_mode=WAL`，防止多個 Agent 同時掃描時導致資料庫鎖死。
- **敏感數據**: 數據庫不存儲 API Token 或使用者個人資料，僅儲存脫敏後的財務數據與分析結論。

---
*由 Antigravity System Designer 生成 (v2.1)*
