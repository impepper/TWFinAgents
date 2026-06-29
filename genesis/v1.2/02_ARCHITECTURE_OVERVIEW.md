# 架構總覽 (Architecture Overview) - TWFinAgents v1.2

## 1. 系統架構圖 (Mermaid)

```mermaid
graph TD
    User((用戶)) --> Orchestrator[總管 Orchestrator]
    
    subgraph "市場掃描層 (Market Scanning Layer)"
        Orchestrator --> SA[策略分析師 StrategyAnalyst]
        SA --> Plugins[策略插件 Turnaround/Value/...]
    end

    subgraph "數據調用與存儲層 (Data & Storage Layer)"
        SA & FA & TA & IR --> Gateway[DataGateway]
        Gateway --> DB[(SQLite 記憶池)]
        Gateway --> FM[FinMind Skill]
        Gateway --> TS[twstock Tool]
        Gateway --> YF[yfmcp Tool]
        Gateway --> WS[web_search Tool]
    end
    
    subgraph "個股深度分析 (Tier 1: Research)"
        Orchestrator --> FA[基本面分析師]
        Orchestrator --> TA[技術面分析師]
        Orchestrator --> NSA[新聞情緒分析師]
        Orchestrator --> IR[產業研究員]
    end
    
    subgraph "對抗與合成 (Tier 2 & 3)"
        FA & TA & NSA & IR --> Bull[看多研究員]
        FA & TA & NSA & IR --> Bear[看空研究員]
        Bull <--> Bear
        Bull & Bear --> Trader[交易員]
        Trader --> RM[風險管理員]
    end
    
    RM --> FinalReport[最終投資策略報告]
    SA -.-> IR
    IR -.->|趨勢賦能/加速| SA
```

## 2. 系統拆解

### 2.1 市場掃描系統 (Market Scanning System) - [NEW]
- **ID**: `SYS-SCAN`
- **職責**: 執行廣域量化篩選。由 `StrategyAnalyst` 驅動，可加載多種策略插件。
- **源碼根目錄**: `agents/StrategyAnalyst/`, `strategies/`
- **關鍵交互**: 將候選名單交付給 `IndustryResearcher` 進行趨勢驗證，並接收「趨勢賦能」反饋。

### 2.2 數據供應與存儲系統 (Data & Storage System) - [EVOLVED]
- **ID**: `SYS-DATA`
- **職責**: 
  - **內化 FinMind**: 將原有的外部技能遷移至 `skills/finmind/`。
  - **統一網關與存儲**: `DataGateway` 負責合成指標，並管理 SQLite 記憶池 (`storage.db`)。
  - **流量控制**: 透過數據庫紀錄實作全域 `RateLimiter`。
- **源碼根目錄**: `skills/finmind/`, `shared/data_gateway.py`, `shared/storage.py`

### 2.3 分析系統 (Analysis System - Tier 1)
- **ID**: `SYS-ANALYSIS`
- **職責**: 負責各專業領域的深度分析。
- **變動**: 改由 `DataGateway` 獲取數據，不再直接調用底層工具。
- **源碼根目錄**: `agents/FundamentalAnalyst/`, `agents/TechnicalAnalyst/`, `agents/NewsSentimentAnalyst/`, `agents/IndustryResearcher/`

### 2.4 通訊與基礎設施 (Infra)
- **ID**: `SYS-INFRA`
- **職責**: 訊息匯流排、持久化記憶、執行追蹤。
- **變動**: 從文件存儲轉向 **SQLite 結構化存儲**，增強對大規模掃描任務的追蹤能力。

## 3. 影響範圍與相容性說明 (Compatibility Matrix)

| 組件 | 變更類型 | 影響範圍 | 說明 |
|------|----------|----------|------|
| `shared/models.py` | 增量變更 | 低 | 增加 FCF, ROE 等標準化數據模型，不破壞舊欄位。 |
| `shared/data_gateway.py` | 新增組件 | 中 | 作為舊工具調用的封裝層，Agent 代碼需要微調導入路徑。 |
| `config.json` | 增量變更 | 極低 | 增加 `finmind_token` 配置。 |
| `tier1_engine.py` | 邏輯重構 | 高 | 需適配 `DataGateway`。**此部分需在 Genesis 任務中優先驗證相容性**。 |

## 4. 物理代碼結構 (Project Tree)

```text
TWFinAgents-Skill/
├── agents/                
│   ├── StrategyAnalyst/   # [NEW] 市場掃描 Agent
│   └── ...
├── skills/
│   └── finmind/           # [NEW] 內化的 FinMind 技能
├── strategies/            # [NEW] 掃描策略定義 (MD/Python)
├── shared/
│   ├── data_gateway.py    # [NEW] 統一數據網關
│   ├── rate_limiter.py    # [NEW] 頻率控制器
│   ├── storage.py         # [NEW] SQLite 存儲與記憶管理器
│   └── models.py          # [EVOLVED] 財務模型定義
├── genesis/v1.2/          # [NEW] 本版本開發規格
└── ...
```

---
*由 Antigravity System-architect 生成*
