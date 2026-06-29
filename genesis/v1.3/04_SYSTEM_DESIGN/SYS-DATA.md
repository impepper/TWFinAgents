# 系統設計 (System Design) - SYS-DATA (v3.0)

**System ID**: SYS-DATA
**Project**: TWFinAgents V3
**Version**: 3.0
**Status**: Approved
**Author**: Antigravity (System Design Expert)
**Date**: 2026-05-19

---

## 1. 概覽 (Overview)

### 1.1 系統目的 (System Purpose)
`SYS-DATA (Data Supply & Storage)` 是 TWFinAgents 的數據中樞。在 V3 架構中，本系統負責執行跨市場（台股與美股）數據的路由與標準化，將底層多源金融 API（`twstock`、`finmind`、`yfinance`）的欄位差異進行屏蔽。同時，本系統利用集中式 SQLite 資料庫與 WAL（Write-Ahead Logging）機制，實作跨進程的速率限制（Rate Limiting）與 Agent 長期進化記憶。

### 1.2 系統邊界 (System Boundary)
- **輸入 (Input)**：
  - 來自 Orchestrator 或各個專項分析師（Tier 1）的資料查詢請求（包括股票代碼、指標類型與時間範圍）。
  - 各個 Agent 運行過程中產生的分析洞察（Insights）與決策軌跡（Traces）。
- **輸出 (Output)**：
  - 標準化結構的財務面、技術面、情緒面與產業鏈數據（不因市場或 API 來源而改變）。
  - 自適應速率限制的阻斷或延遲回傳。
- **依賴外部 API / MCP**：
  - `twstock` (台股歷史 K 線與報價)
  - `finmind` (台美股基本面、籌碼與總體經濟資料)
  - `yfmcp` / `yfinance` (美股與台股報價、基本面)
- **被依賴系統 (Dependents)**：
  - 被 `SYS-ANALYSIS` (專項分析師)、`SYS-SCAN` (潛力股掃描) 與 `SYS-INFRA` (隊列與排程) 高度依賴。

---

## 2. 目標與非目標 (Goals & Non-Goals)

### 2.1 目標 (Goals)
- **[G1] 跨市場動態路由**：自動識別輸入標的（台股如 `2330`，美股如 `AAPL`），並套用對應的 API 調用鏈與 Fallback 機制 [REQ-301, REQ-302]。
- **[G2] 數據介面標準化**：統一各項分析師所需的資料回傳格式，屏蔽底層不同 API 的欄位名稱與單位差異。
- **[G3] 跨進程速率限制**：在被動 Webhook 觸發多個沙盒分析進程時，透過 SQLite 統一記錄並控管各服務（尤其是 FinMind 的 600 次/小時限制）的調用頻率，避免 API 帳號遭停用 [REQ-304]。
- **[G4] 並發與持久化安全**：透過 SQLite WAL 模式，在多進程並發讀寫下，確保分析軌跡與記憶庫不發生資料損毀或死鎖 [REQ-305]。
- **[G5] 技術過濾支援**：為 V2 潛力股掃描提供高效的技術指標（如 MA5/MA20 多頭排列、RSI 狀態）批量篩選介面 [REQ-313, REQ-314]。

### 2.2 非目標 (Non-Goals)
- **[NG1]** 不支援即時的分點交易明細（Tick-by-Tick）高頻查詢。
- **[NG2]** 不提供需要高成本維護的獨立向量資料庫（Vector DB），定性記憶均以 SQLite 的結構化 Tag 索引實現。

---

## 3. 背景與上下文 (Background & Context)

在 V2 版本中，資料獲取邏輯散落在各個 Agent 與工具腳本中，且未原生支援美股的深度基本面與技術面路由。

到了 V3 版本，系統引入了 Webhook API 被動觸發機制，並預期會有併發的多個分析任務在獨立的子進程（Subprocess）中執行。這帶來了兩個關鍵挑戰：
1. **API 速率上限限制 (Rate Limit)**：特別是 FinMind API，免費或付費帳戶均設有嚴格的每小時/每天調用次數限制。如果併發的子進程各自獨立發送請求，極易在短時間內耗盡額度。
2. **多進程資料寫入衝突**：多個子進程在寫入同一個記憶與追蹤資料庫時，若未開啟 WAL 模式，會頻繁遭遇 `database is locked` 錯誤。

因此，`SYS-DATA` 必須透過統一的 `DataGateway` 進行全域路由與基於 SQLite 的集中式限流監控。

---

## 4. 系統架構 (Architecture)

### 4.1 跨市場動態路由與限流架構圖

```mermaid
graph TD
    Analyst[Tier 1 Analysts] -->|1. 查詢請求 (symbol, dataset)| DG[DataGateway]
    
    subgraph "SYS-DATA (數據供應與存儲)"
        DG -->|2. 解析市場| Router{Market Router}
        
        Router -->|台股 (數字如 2330)| TW_Chain[台股 Fallback 鏈]
        Router -->|美股 (字母如 AAPL)| US_Chain[美股 Fallback 鏈]
        
        TW_Chain -->|優先| TW_S1[twstock API / MCP]
        TW_Chain -->|備用| TW_S2[FinMind API]
        TW_Chain -->|末端備援| TW_S3[yfinance API]
        
        US_Chain -->|優先| US_S1[yfinance API]
        US_Chain -->|備用| US_S2[FinMind API]
        
        DG -->|3. 執行前限流檢查| RL[Rate Limiter]
        RL -->|4. 查詢與記錄日誌| T_RL[rate_limit_logs]
        
        DG -->|5. 緩存快照查詢| Cache{Metrics Cache}
        Cache -->|命中| Return[返回數據]
        Cache -->|未命中| Fetch[發送 API 請求]
        
        Fetch -->|6. 寫入快照| T_CACHE[metrics_cache]
        
        subgraph "SQLite Storage (storage.db WAL Mode)"
            T_RL
            T_CACHE
            T_MEM[insight_memory]
            T_TRC[analysis_traces]
        end
    end
```

### 4.2 API 調用路由鏈與備用規則 (Fallback Chains)

| 市場類型 | 優先級 1 | 優先級 2 | 優先級 3 | 決策依據 |
| :--- | :--- | :--- | :--- | :--- |
| **台股 (TW)** | `twstock` | `finmind` | `yfinance` | 優先使用本地 twstock 以獲取最精確的台股量價，財務與籌碼使用 finmind 補足，yfinance 作為最後防線。 |
| **美股 (US)** | `yfinance` | `finmind` | 無 | 優先使用 yfinance 以獲取最齊全的美股財務報表與 K 線，finmind 作為美股財務與籌碼的備用源。 |

---

## 5. 接口設計 (Interface Design)

### 5.1 MarketRouter 路由判定規則
- **規則**：
  - 輸入符號經過去除空白與大寫轉換。
  - 正則表達式匹配：若符號為純數字（例如 `2330`、`0050`），則市場判定為 `"TW"`。
  - 若符號為純字母或字母開頭（例如 `AAPL`、`NVDA`），則市場判定為 `"US"`。
  - 支援特殊符號后置處理（例如 `2330.TW` 自動截取為 `2330` 並標記 `"TW"`）。

### 5.2 DataGateway 核心類別設計
```python
class DataGateway:
    def __init__(self):
        self.storage = storage # SQLite 統一存儲池
        
    def resolve_market(self, symbol: str) -> str:
        """
        [REQ-301] 解析標的市場
        """
        pass
        
    def get_financial_data(self, symbol: str) -> Dict[str, Any]:
        """
        [REQ-302] 獲取基本面財務數據。
        回傳標準化 Schema：
        {
            "symbol": str,
            "market": "TW" | "US",
            "eps_ttm": float,
            "pe_ratio": float,
            "pb_ratio": float,
            "dividend_yield": float,
            "revenue_growth_yoy": float
        }
        """
        pass

    def get_technical_data(self, symbol: str) -> Dict[str, Any]:
        """
        [REQ-302, REQ-312] 獲取技術面指標（包含箱型理論 Darvas Box 計算所需的 20 日價格）。
        回傳標準化 Schema：
        {
            "symbol": str,
            "current_price": float,
            "ma5": float,
            "ma20": float,
            "rsi": float,
            "box_top": float,    # 20日箱頂
            "box_bottom": float, # 20日箱底
            "volume_ma5": float
        }
        """
        pass
```

### 5.3 RateLimiter (限流器) 介面與機制
```python
class SQLiteRateLimiter:
    def __init__(self, limit_per_hour: int = 600, limit_per_min: int = 10):
        self.limit_per_hour = limit_per_hour
        self.limit_per_min = limit_per_min

    def acquire(self, service: str):
        """
        [REQ-304] 申請調用權限。若超過限制則進行 time.sleep() 阻塞等待，直到符合配額。
        """
        pass
```

---

## 6. 資料模型 (Data Model)

### 6.1 SQLite 資料庫結構 (storage.db)

#### 6.1.1 速率限制日誌表 (`rate_limit_logs`)
儲存跨進程的 API 調用軌跡。
```sql
CREATE TABLE IF NOT EXISTS rate_limit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service VARCHAR(20) NOT NULL,        -- 'twstock', 'finmind', 'yfinance'
    endpoint VARCHAR(50) NOT NULL,       -- 調用的 API 節點
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_rate_limit_time ON rate_limit_logs(service, timestamp);
```

#### 6.1.2 統一指標快照緩存表 (`metrics_cache`)
降低對外部 API 的重複存取，緩存有效效期設為 1 天（24 小時）。
```sql
CREATE TABLE IF NOT EXISTS metrics_cache (
    symbol VARCHAR(10) PRIMARY KEY,
    data TEXT NOT NULL,                  -- 標準化 JSON 數據
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### 6.1.3 長期定性記憶表 (`insight_memory`)
供 Agent 進行演化式回想。
```sql
CREATE TABLE IF NOT EXISTS insight_memory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol VARCHAR(10) NOT NULL,
    content TEXT NOT NULL,
    tags TEXT,                           -- JSON List: e.g., '["AI", "轉機股"]'
    weight FLOAT DEFAULT 1.0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_insight_symbol ON insight_memory(symbol);
```

---

## 7. 技術選型 (Technology Stack)

| 領域 | 選擇 | 理由 |
| :--- | :--- | :--- |
| **資料庫引擎** | **SQLite** | 單機進程級輕量資料庫，無須部署額外 daemon，開啟 WAL 模式後性能與併發能力極高。 |
| **ORM & 連線** | **原生 sqlite3 + WAL** | 保持極簡，避免引進複雜的 ORM（如 SQLAlchemy），以求最高的執行效率與低記憶體佔用。 |
| **資料校驗** | **dataclasses** | 內建標準型別安全校驗，防範無效欄位進入分析層。 |

---

## 8. Trade-offs & Alternatives (權衡與備選方案)

### 8.1 跨進程限流：Redis vs. SQLite
- **方案 A: Redis**
  - ❌ **缺點**：專案部署將需要安裝 Redis Server，增加了系統架構的複雜度，對於作為 Skill 模式運行的 CLI 工具非常不友善。
- **方案 B: SQLite (✅ 採用)**
  - ✅ **優點**：`storage.db` 檔案天然存在於 workspace。透過在 `rate_limit_logs` 資料表中建立索引，查詢過去一小時與一分鐘的請求數僅需數毫秒。在資料庫鎖的保護下，足以支持數十個併發沙盒進程的限流協同。

### 8.2 技術分析過濾是在資料庫做，還是在記憶體中做？
- **方案 A: 資料庫 SQL 篩選**
  - ❌ **缺點**：技術指標（如 RSI, 箱型頂底）是動態計算的，無法直接用簡單的 SQL 靜態儲存進行篩選。
- **方案 B: 記憶體批量過濾 (✅ 採用)**
  - ✅ **優點**：由 `DataGateway` 將過濾列表中的股票進行並行/快照讀取，在 Python 記憶體中完成 MA 多頭排列與 RSI 的數學判定，兼具開發靈活性與計算速度。

---

## 9. 安全性考慮 (Security Considerations)

### 9.1 SQL 注入防範
- 所有對 `storage.db` 的操作，必須嚴格使用參數化查詢（`?` 預留字元），絕不允許使用字串格式化（如 `f"SELECT ... WHERE symbol='{symbol}'"`）拼接 SQL，防範標的代碼輸入被注入惡意 SQL 指令。

### 9.2 Token 與憑證隔離
- `FINMIND_TOKEN` 必須在執行期透過讀取 `config.json` 或環境變數注入，禁止將任何真實的 Token 寫死於原始碼或資料庫中。

---

## 10. 性能考慮 (Performance Considerations)

### 10.1 強制 WAL 模式與解鎖機制
- 資料庫連線初始化時，必須執行 `PRAGMA journal_mode=WAL;`。
- 連線時設定合理的忙碌等待超時（`timeout=30.0`），當遭遇進程競爭鎖時自動等待，避免直接噴出 `Database is locked` 錯誤。

### 10.2 快照過期策略 (TTL)
- 快照表 `metrics_cache` 在寫入時記錄 `updated_at`。讀取時，若當前時間與 `updated_at` 相差超過 24 小時（或跨過下一個交易日收盤時間），則判定為過期，重新發起 API 查詢。

---

## 11. 測試策略 (Testing Strategy)

### 11.1 限流觸發測試 (Rate Limit Test)
- 撰寫測試腳本，短時間內發起 20 次 Mock 的 FinMind 數據請求。
- 驗證第 11 次起的請求會進入阻斷睡眠（Sleep），且速率限制日誌確實記錄在資料表中。

### 11.2 市場識別與 Fallback 鏈測試
- 輸入 `AAPL` ➔ 驗證路由首選為 `yfinance`。
- 輸入 `2330` ➔ 驗證路由首選為 `twstock`。
- 模擬 `twstock` 連線超時 ➔ 驗證系統能平滑降級至 `finmind` 並正確獲取股價。

### 11.3 WAL 併發壓力測試
- 使用 `multiprocessing` 開啟 5 個獨立進程同時調用 `storage.record_trace` 與 `storage.record_insight`。
- 驗證在 1000 次寫入中，無任何一筆資料遺失且無發生資料庫崩潰。
