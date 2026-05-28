# 市場掃描系統 (SYS-SCAN) 系統設計文檔

**System ID**: SYS-SCAN  
**Project**: TWFinAgents V3  
**Version**: 3.0  
**Status**: Draft  
**Author**: System Designer Agent  
**Date**: 2026-05-19  

---

## 1. 概覽 (Overview)

### 1.1 System Purpose (系統目的)
`SYS-SCAN` 是 TWFinAgents V3 的市場發現與篩選核心引擎。它負責從全市場（包含台灣上市櫃約 1,800 支個股與美股主要標的）中，根據預定義的財務與技術指標篩選出具備高投資價值的潛力股候選清單。本系統在 V3 版本中引入了「進階技術指標過濾 (Advanced TA Filtering)」以及基於 SQLite 統一記憶資料庫的「記憶增強評分機制」，以實現結合宏觀板塊資金流向與微觀量價動能的「演化式篩選」。

### 1.2 System Boundary (系統邊界)
`SYS-SCAN` 扮演了從全市場海量數據到精選策略報告的中介編排角色。其邊界定義如下：

- **輸入 (Input)**:
  - 來自 Orchestrator 的掃描指令，指定初篩財務策略（如 `Turnaround`、`Momentum`）與目標市場（`TW` / `US`）[REQ-301]。
  - 來自 `SectorAnalyst` 挖掘分析後的熱門板塊及候選個股列表 [REQ-313]。
  - 來自 `DataGateway` 的跨市場歷史 K 線與即時量價數據 [REQ-302, REQ-312]。
  - 來自 SQLite 統一記憶資料庫 (`shared/storage.db`) 的歷史長期記憶標籤與權重 [ADR-004]。
- **輸出 (Output)**:
  - `FilteredCandidateList`: 經過選股策略初篩、板塊挖掘以及技術指標二次過濾後的精選潛力股名單。
  - `發現潛力股_{YYYYMMDD}.md`: 最終的潛力股掃描報告，儲存於 `潛力股報告/` 獨立子目錄中 [REQ-313]。
- **依賴系統 (Dependencies)**:
  - `DataGateway` (SYS-DATA): 用於獲取跨市場 K 線資料，並提供限流與配額防護。
  - `sqlite3` (`shared/storage.db`): 提供統一的記憶存取與 Tracing 日誌儲存。
  - `StrategyPlugins`: 提供多樣化的財務選股算法。
- **被依賴系統 (Dependents)**:
  - `Orchestrator`: 透過 CLI 或 Webhook API 觸發本系統進行全市場發現流程。

### 1.3 System Responsibilities (系統職責)

**負責**:
- 執行插件化財務選股策略，生成初步候選個股清單 [ADR-003]。
- 與板塊分析師 (`SectorAnalyst`) 協調，對初篩個股進行板塊聚類與宏觀催化劑挖掘。
- 實作進階技術指標過濾器 (`TechnicalFilter`)，對板塊候選個股進行 MA5/MA20 多頭排列、RSI 動能與成交量支撐之二次篩選 [REQ-313, REQ-314]。
- 對接 SQLite 統一記憶儲存，在技術過濾時主動回想歷史標籤，進行條件的動態放寬與加權評分 [ADR-004]。
- 實作「擇優保留 2/3 淘汰機制」，限制單一板塊個股數量，優化報告可讀性。
- 組裝並產出符合排版規範、檔名規範與 PDF 換行控制的 Markdown 潛力股報告。

**不負責**:
- 不負責執行具體的買賣單發送與資金交易管理（由 Tier 3 交易執行端負責）。
- 不提供秒級或分級的即時技術指標監控與警報。
- 不直接提供對外 Webhook 的接收與佇列緩衝（由 `SYS-INFRA` Webhook 伺服器與任務佇列負責）。

---

## 2. 目標與非目標 (Goals & Non-Goals)

### 2.1 Goals
- **[G1] 插件化策略引擎**: 支援 `Turnaround` (轉記)、`Momentum` (動能) 等多種選股策略的動態加載，並要求選股代碼與 Markdown 規則描述保持 100% 絕對一致 [ADR-003]。
- **[G2] 跨市場技術分析一致性**: 確保美股技術指標（如 Darvas Box 箱體、移動平均線）與台股採用相同的計算基準（如過去 20 個交易日歷史日K）[REQ-312]。
- **[G3] 二次技術過濾**: 在板塊挖掘後，引入技術指標過濾流程，僅保留 MA5 > MA20 多頭排列、RSI_14 > 50 動能偏強且有量能支撐的個股 [REQ-313, REQ-314]。
- **[G4] 記憶增強加權**: 篩選過程中結合 SQLite `insight_memory` 進行歷史洞察檢索，對擁有歷史正面標籤的個股進行加權或小幅放寬技術過濾門檻。
- **[G5] 系統效能與防護**: 通過 `DataGateway` 批次查詢與 SQLite 緩存，將全市場掃描的 API 請求延遲控制在合理範圍，並具備 429 配額防護 Fallback 機制。

### 2.2 Non-Goals
- **[NG1] 交易執行**: 不涉及任何實盤或模擬盤的交易下單操作。
- **[NG2] 高頻交易與即時監控**: 系統設計基於日 K 線與季報數據，不處理 tick 級或分 K 級的即時行情。

---

## 3. 背景與上下文 (Background & Context)

### 3.1 Why This System? (為什麼需要這個系統？)
在 TWFinAgents V2 的實作中，市場掃描流程僅依賴初步的財務策略（如 `TurnaroundStrategy`）篩選出個股，然後交給板塊分析師進行產業鏈聯動分析。這導致最終的潛力股報告中，可能包含財務面優異、但技術面處於空頭排列（如跌破所有均線）或完全沒有量能支持的弱勢股票。  
為了提高潛力股的勝率與時效性，V3 版本在 `SectorAnalyst` 板塊挖掘之後與最終報告生成之前，新增了**技術分析進階過濾流程 (Advanced TA Filtering)** [REQ-313]。該流程能夠剔除不具備量價動能支撐的標的。此外，隨着美股分析需求的引入，本系統必須提供跨市場的技術指標一致性計算 [REQ-312]。

**關聯PRD需求**: [REQ-312], [REQ-313], [REQ-314], [REQ-301], [REQ-302]。

### 3.2 Current State (現狀分析)
目前掃描流程為線性執行：
1. `StrategyAnalyst` 調用 `TurnaroundStrategy.filter()` 取得初步候選人。
2. `SectorAnalyst` 進行板塊分類與產業分析。
3. 直接由 `ReportGenerator` 生成潛力股報告。

此流程缺乏微觀的量價過濾，且財務數據獲取高度依賴 FinMind，容易觸發 429 速率限制，且對美股的相容性不足。

### 3.3 Constraints (約束條件)
- **技術約束**: 必須兼容現有的 Python 3.10+ 環境，且完全使用 `pandas` 與 `numpy` 進行本地技術指標計算，不依賴外部收費指標 API。
- **性能約束**: 全市場掃描的單次 API 請求需受 DataGateway 控制，日K獲取必須批次進行。
- **安全與速率約束**: 必須嚴格遵循 FinMind 每小時 600 次請求的限流配額，且在 API 耗盡時必須能夠優雅降級至 SQLite 快取或 Fallback 備用池。
- **輸出格式約束**: Markdown 報告中，日期、編號、狀態、資料來源等資訊的**每一行結尾必須加上雙空格**，以強制 PDF 正確換行，且**嚴禁出現** "Tier 1/2/3" 等內部系統術語。

---

## 4. 系統架構 (Architecture)

### 4.1 Architecture Diagram (架構圖)

```mermaid
graph TD
    Orch[Orchestrator] -->|1. Run Scan| SA[StrategyAnalyst]
    SA -->|2. Initial Filter| SP[StrategyPlugins / Turnaround]
    SP -->|3. Query Financials| DG[DataGateway]
    DG -->|Cache / API| FM[(FinMind)]
    
    SA -->|4. Mine Sectors| SecA[SectorAnalyst]
    SecA -->|Web Search| WS[WebSearch API]
    
    SA -->|5. Advanced TA Filtering| TF[TechnicalFilter]
    TF -->|6. Query Daily K-Line| DG
    DG -->|US Market / TW Market| YF[(yfinance)]
    DG -->|TW Market| TS[(twstock)]
    
    TF -->|7. Recall History Insights| ME[MemoryRecallEngine]
    ME -->|Query| DB[(sqlite3: storage.db)]
    
    SA -->|8. Assemble Report| RG[ReportGenerator]
    RG -->|Output MD| File[(潛力股報告/發現潛力股_YYYYMMDD.md)]
    
    style TF fill:#fff4e1,stroke:#d4af37,stroke-width:2px
    style DB fill:#e1ffe1,stroke:#2e8b57,stroke-width:1px
    style File fill:#e1f5ff,stroke:#1e90ff,stroke-width:1px
```

### 4.2 Core Components (核心組件)

| Component Name | Responsibility | Tech Stack | Notes |
|---------------|----------------|------------|-------|
| `StrategyAnalyst` | 掃描流程的總協調者，負責加載選股策略插件，協調板塊分析與技術過濾，實作 2/3 淘汰機制。 | Python | 編排引擎 |
| `BaseStrategy` | 策略插件基類，定義標準的 `filter` 財務指標篩選接口 [ADR-003]。 | Python | 財務初篩介面 |
| `TurnaroundStrategy` | 轉機股具體策略實現，基於營收、營益率、FCF、ROE 與 EPS 進行量化初篩，內建 API 配額防護與 Fallback 備用池。 | Python + Pandas | 轉機股初篩插件 |
| `SectorAnalyst` | 板塊分析師，分析初篩個股並劃分主要板塊與次板塊，進行產業鏈資金流向挖掘。 | Python + LLM | 產業維度分析 |
| `TechnicalFilter` | **[V3 新增]** 進階技術指標過濾器。負責計算 MA5/MA20 多頭排列、RSI(14) 強弱動能與成交量支撐，實作二次過濾 [REQ-313, REQ-314]。 | Python + Pandas + NumPy | 技術分析二次過濾 |
| `MemoryRecallEngine` | **[V3 新增]** 記憶回想引擎。連線 SQLite，檢索個股的歷史洞察標籤與權重，提供過濾條件放寬的加權係數 [ADR-004]。 | Python + sqlite3 | 記憶整合組件 |

### 4.3 Data Flow (數據流)

```mermaid
sequenceDiagram
    participant Orch as Orchestrator
    participant SA as StrategyAnalyst
    participant SecA as SectorAnalyst
    participant TF as TechnicalFilter
    participant DG as DataGateway
    participant DB as SQLite DB
    participant RG as ReportGenerator

    Orch->>SA: run_scan(strategy="Turnaround", market="TW")
    SA->>DG: 獲取全市場基礎財務數據 (Batching)
    DG-->>SA: 財務矩陣
    SA->>SA: 執行財務策略初篩，生成初步候選個股
    
    SA->>SecA: analyze_candidates(candidates)
    Note over SecA: 挖掘熱門板塊與產業鏈資金流向
    SecA-->>SA: 《熱點板塊與產業鏈分析報告》及板塊候選名單
    
    SA->>TF: filter_candidates(sector_candidates)
    loop 對於每檔板塊候選個股
        TF->>DG: 獲取過去 20 個交易日的日K線 (OHLCV)
        DG-->>TF: 日K數據 DataFrame
        TF->>DB: recall_insights(symbol)
        DB-->>TF: 歷史標籤 (e.g. "先進製程受益", "AI供貨商")
        TF->>TF: 計算 MA5, MA20, RSI(14)
        TF->>TF: 執行過濾條件 (MA5 > MA20 & RSI > 50) ＋ 記憶加權放寬
    end
    TF-->>SA: 二次過濾後的精選潛力股名單 (TA Approved)
    
    SA->>SA: 執行擇優保留 2/3 淘汰機制
    SA->>RG: assemble_potential_report(final_candidates, insights)
    RG-->>SA: 發現潛力股_{YYYYMMDD}.md
    SA-->>Orch: 掃描任務完成，回傳報告路徑
```

---

## 5. 接口設計 (Interface Design)

### 5.1 Python API: Strategy Interface [ADR-003]

```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseStrategy(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """策略名稱，如 'Turnaround', 'Momentum'"""
        pass

    @abstractmethod
    def filter(self, data_gateway: Any) -> List[Dict[str, Any]]:
        """
        輸入：DataGateway 實例
        輸出：符合該策略財務指標的初步候選股票清單
        """
        pass
```

### 5.2 Python API: Technical Filter Interface [REQ-313, REQ-314]

```python
class TechnicalFilter:
    def __init__(self, data_gateway: Any, db_path: str = "shared/storage.db"):
        self.data_gateway = data_gateway
        self.db_path = db_path

    def recall_insights(self, symbol: str) -> List[Dict[str, Any]]:
        """從 SQLite 資料庫讀取個股歷史標籤與權重"""
        pass

    def calculate_indicators(self, df_ohlcv: pd.DataFrame) -> pd.DataFrame:
        """
        計算 MA5, MA20 與 RSI(14)。
        針對美股與台股，皆取用過去 20 個交易日數據作為計算基準。
        """
        pass

    def evaluate_stock_ta(self, symbol: str, df_ohlcv: pd.DataFrame, insights: List[dict]) -> bool:
        """
        評估個股是否通過技術指標二次過濾：
        - 基礎規則：MA5 > MA20 且 RSI(14) > 50 且最新日成交量 > 5日均量。
        - 記憶放寬：若 insights 包含正面標籤且權重高，RSI 門檻降低至 45，或容許 MA5 低於 MA20 於 1% 以內。
        """
        pass

    def filter_candidates(self, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """對板塊推薦個股執行二次技術篩選，返回過濾後的精選清單"""
        pass
```

### 5.3 JSON Schema: 最終潛力股輸出格式 (Report Payload)

```json
{
  "scan_date": "2026-05-19",
  "strategy": "Turnaround",
  "market": "TW",
  "final_candidates": [
    {
      "symbol": "2330",
      "name": "台積電",
      "sector": "半導體 / 先進製程代工龍頭",
      "current_price": 800.0,
      "financial_triggers": ["FCF 轉正", "營益率上升"],
      "ta_indicators": {
        "ma5": 802.5,
        "ma20": 795.0,
        "rsi_14": 55.4,
        "volume_ratio": 1.25
      },
      "memory_tag_applied": "先進製程受益者 (權重 0.9)",
      "action": "TA_APPROVED_DEEP_RESEARCH_RECOMMENDED"
    }
  ]
}
```

---

## 6. 數據模型 (Data Model)

### 6.1 Database Schema (SQLite: `shared/storage.db`) [ADR-004]

#### 6.1.1 `insight_memory` (Agent 長期記憶表)
用於記錄個股與產業的歷史定性洞察，由 `MemoryRecallEngine` 調用，提供技術過濾的加權放寬。

```sql
CREATE TABLE IF NOT EXISTS insight_memory (
    symbol VARCHAR(20) NOT NULL,
    company_name VARCHAR(100) NOT NULL,
    tag VARCHAR(50) NOT NULL,            -- 例如 "AI供貨商", "先進製程受益", "政策利多"
    sentiment_score REAL DEFAULT 0.0,    -- 情感傾向 (-1.0 至 1.0)
    weight REAL DEFAULT 1.0,             -- 標籤置信度與權重 (0.0 至 1.0)
    source_report VARCHAR(255),          -- 記憶來源報告檔名
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (symbol, tag)
);

-- 索引優化
CREATE INDEX idx_insights_symbol ON insight_memory(symbol);
```

#### 6.1.2 `v2_scan_history` (V2/V3 掃描紀錄表)
用於持久化每次掃描的執行日誌與最終推薦名單，便於追蹤誤差與回測。

```sql
CREATE TABLE IF NOT EXISTS v2_scan_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_date DATE NOT NULL,
    strategy VARCHAR(50) NOT NULL,
    market VARCHAR(10) NOT NULL,
    candidates_count INTEGER NOT NULL,
    approved_list TEXT NOT NULL,          -- 儲存最終通過技術過濾的 JSON 字串
    execution_time_seconds REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_scan_history_date ON v2_scan_history(scan_date);
```

### 6.2 Data Flow Direction (數據流向)
1. 財務初篩數據 ➔ 從 `DataGateway` 到 `TurnaroundStrategy` 記憶體計算。
2. 候選個股 ➔ 寫入臨時 Session 變數，傳遞至 `SectorAnalyst`。
3. 板塊個股 ➔ 傳入 `TechnicalFilter`，從 `shared/storage.db` 讀取歷史標籤，並透過 `DataGateway` 讀取歷史日 K 線。
4. 二次過濾精選個股 ➔ 寫入 `v2_scan_history` 資料庫，並格式化為 Markdown 寫入 `reports/潛力股報告/發現潛力股_YYYYMMDD.md`。

---

## 7. 技術選型 (Technology Stack)

### 7.1 Core Technologies (核心技術)

| Domain | Choice | Rationale |
|--------|--------|-----------|
| Data Processing | Pandas | 高效的數據對齊與時間序列運算，適合計算日K線移動平均 (MA) 與 RSI。 |
| Numerical Math | NumPy | 向量化過濾運算，提升多檔股票併發評分時的效率。 |
| Database | SQLite | 原生 Python 支援、無伺服器配置、單文件特性，防範併發寫入損毀，滿足輕量持久化 [ADR-004]。 |
| Communication | asyncio | 異步非阻塞式批次獲取 K 線與財務指標，顯著降低掃描延遲。 |

### 7.2 Key Libraries/Dependencies (關鍵依賴)
- `pandas ^2.0`: 移動平均線與 RSI 矩陣運算。
- `sqlite3`: 持久化存儲與歷史回想。
- `yfinance` (備援): 美股 K 線數據來源 [REQ-302]。
- `twstock` (主用): 台股實時盤後數據獲取。
- `jinja2`: 動態渲染 Markdown 報告。

---

## 8. Trade-offs & Alternatives (權衡與備選方案)

### 8.1 Decision 1: 技術指標過濾的執行位置

**Option A: 板塊挖掘後進行過濾 (✅ Selected)**
- ✅ **優點**: 資源消耗極小。由於 `StrategyAnalyst` 財務初篩與 `SectorAnalyst` 板塊分類已將股票池從 1,800 檔壓縮至 ~10 檔，僅對此 ~10 檔進行日 K 線查詢，API 請求量降低 99%，大幅防範 429 速率限制。
- ❌ **缺點**: 若板塊分析選出的股票全部未通過技術過濾，則該板塊在最終報告中可能無推薦個股。

**Option B: 財務初篩前同時進行技術過濾**
- ✅ **優點**: 能確保進入板塊分析的個股在技術面上皆為強勢股。
- ❌ **缺點**: 全市場 1,800 檔個股均需拉取 20 天日 K 線並計算 MA/RSI，API 消耗極大，必定觸發 429 限制，且耗時極長。

**Decision**: 選擇 **Option A**。基於「資源防範」與「速率控制」[REQ-304]，在板塊分類後進行過濾是唯一在生產環境下可行的低消耗方案。針對無標的通過的板塊，系統將自動回退放寬記憶加權條件。

---

### 8.2 Decision 2: 技術指標的計算來源

**Option A: 本地 Pandas 計算 (✅ Selected)**
- ✅ **優點**: 計算邏輯完全自主受控。可確保美股與台股均採用相同的「過去 20 個交易日」標準 [REQ-312]。資料來源只需提供最基礎的 OHLCV 價格，不依賴特定 API 的指標功能，跨市場相容性高。
- ❌ **缺點**: 需要編寫並維護 RSI 與 MA 的 Python 計算代碼，需防範 pandas 邊界與空值錯誤。

**Option B: 依賴外部 API 內建技術指標**
- ✅ **優點**: 開發簡單，不需自己寫計算公式。
- ❌ **缺點**: 不同資料源（yfinance, twstock, finmind）提供的指標並不統一，且部分源不提供 RSI 等動能指標，無法保證跨市場分析的一致性。

**Decision**: 選擇 **Option A**。本地計算是保證跨市場技術指標一致性 [REQ-312] 的唯一方法，符合文件驅動的量化投資工業標準。

---

## 9. 安全性考慮 (Security Considerations)

- **API 憑證與 Key 保護**: 所有與 `yfinance` 或 `finmind` 互動的憑證 (如 `FINMIND_TOKEN`) 均儲存於 `config.json` 中，並透過環境變數傳遞，嚴禁寫入代碼或 Git 倉庫。
- **資料庫注入防護**: `MemoryRecallEngine` 對 SQLite 的所有查詢均使用參數化 SQL (e.g. `?` 佔位符)，嚴禁使用字串拼接，防止 SQL 注入攻擊。
- **速率控制與配額防禦 (Rate Limiting)**: 批次獲取 K 線時，TechnicalFilter 必須通過 `DataGateway` 進行速率節流，每兩次查詢之間加入至少 100ms 暫停，並在捕獲 HTTP 429 時自動切換為本地 SQLite 歷史快取或 Fallback 清單。

---

## 10. 性能考慮 (Performance Considerations)

- **批次與異步獲取 (Batching & Async)**: 對於通過初篩的個股，TechnicalFilter 應使用 `asyncio.gather` 併發拉取 K 線，減少 I/O 阻塞。
- **Pandas 向量化計算**: 技術指標計算不使用迴圈，而是利用 Pandas 的 `.rolling().mean()` 與向量化運算，將單檔股票的指標計算時間壓縮在 5ms 以內。
- **記憶體快取 (Metrics Cache)**: 當日拉取的 K 線數據會自動緩存至 `finmind_cache.db`，同一天內若重複掃描相同股票，直接讀取快取，免去重複的網路請求。

---

## 11. 測試策略 (Testing Strategy)

### 11.1 Unit Testing (單元測試)
- **計算準確性測試**: 使用一組預定義的收盤價歷史數據，驗證本地計算的 MA5, MA20 與 RSI(14) 數值是否與標準量化軟體 (如 TradingView 或 TA-Lib) 100% 一致。
- **記憶加權邊界測試**: 模擬不同的 `insight_memory` 標籤與權重，驗證過濾器是否能正確執行「放寬規則」（如 RSI 為 46 時，有強正面標籤則通過，無標籤則剔除）。

### 11.2 Integration Testing (集成測試)
- **跨市場 K 線路由測試**: 傳入台股 `2330` 與美股 `AAPL`，驗證 `TechnicalFilter` 是否能正確透過 `DataGateway` 路由到對應的 API（台股用 twstock，美股用 yfinance），並皆成功獲取 20 日 K 線。
- **SQLite 併發安全性測試**: 模擬 3 個併發的掃描消費者同時向 `storage.db` 讀寫歷史日誌，驗證 SQLite 是否會發生鎖死或數據損毀。

---

## 12. 部署與運維 (Deployment & Operations)

### 12.1 執行與輸出日誌 (Logging)
- **結構化日誌**: 掃描引擎應輸出結構化的 JSON 日誌，紀錄初篩數量、二次過濾剔除檔數與最終入選個股，日誌級別設定為 `INFO`。
- **檔案生成追蹤**: 每次執行掃描後，系統必須在 `reports/Tracing/trace_{ticker}.md` 中寫入詳細的工具調用軌跡，並在控制台列印最終報告的存檔路徑。

### 12.2 PDF 渲染與排版防呆
- **雙空格換行控制**: 在生成的潛力股報告中，凡是屬於「日期、編號、狀態、資料來源、免責聲明」等中繼資訊，在寫入 Markdown 檔案時，**每一行末尾必須強制加上兩個半形空格**，以確保 `md2pdf-mcp` 模組在渲染 PDF 時能正確執行硬換行。
- **術語檢查**: 在輸出報告前，進行正則檢查，確保無 "Tier 1/2/3" 等內部術語，若有則自動替換為「專業維度分析」、「多空對抗辯論」等。

---

## 13. 未來考慮 (Future Considerations)

- **語意向量記憶整合**: 未來可引入 `sqlite-vec` 擴充，將 Agent 產出的非結構化報告段落轉化為向量嵌入 (Embeddings) 儲存於 SQLite，使 `MemoryRecallEngine` 支持基於語意的模糊「歷史回想」。
- **動能突破策略 (Momentum Strategy) 插件**: 未來計劃新增 `MomentumStrategy` 插件，依據股價突破 20 日箱頂 (Darvas Box) 且成交量翻倍作為初篩條件。

---

## 14. 附錄 (Appendix)

### 14.1 術語表
- **Darvas Box (箱型理論)**: 一種結合量價的突破選股法，以特定區間最高/最低價建立壓力與支撐箱體。
- **RSI (相對強弱指標)**: 用於評估價格變動速度與幅度的動能指標，大於 50 代表多方佔優，小於 50 代表空方佔優。
- **Advanced TA Filtering (進階技術過濾)**: 在基本面初篩後，利用短期移動平均線與動能指標進行的二次量價過濾機制。

### 14.2 參考資料
- [TWFinAgents V3 PRD](../01_PRD.md)
- [TWFinAgents V3 Architecture Overview](../02_ARCHITECTURE_OVERVIEW.md)
- [ADR-003: 策略插件實作方式](../03_ADR/ADR_003_STRATEGY_PLUGINS.md)
- [ADR-004: 採用 SQLite 作為全域記憶與持久化存儲](../03_ADR/ADR_004_UNIFIED_MEMORY_STORAGE.md)

---
*由 Antigravity System Designer 生成 (v3.0)*
