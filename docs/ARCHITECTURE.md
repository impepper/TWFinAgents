# TWFinAgents in Antigravity: 系統架構與決策流程

## 1. 系統架構圖 (System Architecture)

本系統採用 **雙重運行模式 (Dual-Mode Architecture)**，結合三層級對抗性辯論（V1 個股投研）與全市場潛力股掃描聚類（V2 市場掃描），為台股投資提供全面且專業的決策支援。

```mermaid
graph TB
    subgraph Client_Interface ["使用者介面與編排層"]
        User(["👤 使用者指令"])
        Orch["🎮 Orchestrator (Antigravity SKILL)"]
        Router{"🧭 Intent Router\n(V1 vs V2)"}
        TaskMD["📝 task.md (任務追蹤)"]
    end

    subgraph Data_Layer ["數據存取層 (Data Layer)"]
        direction LR
        TWStock[("🗄️ TWStock MCP\n(核心台股數據)")]
        YF[("🌐 Yahoo Finance\n(備援/國際指標)")]
        Search[("🔍 Web Search\n(產業新聞/情緒)")]
        FinMind[("📊 FinMind API\n(備用籌碼/財報/總經)")]
    end

    subgraph V1_Pipeline ["V1 模式：個股深度投研 (3-Tier Pipeline)"]
        subgraph Tier1 ["Tier 1: 專項分析師 (Analysts)"]
            FA["📊 基本面分析"]
            TA["📈 技術面分析"]
            NA["📰 新聞情緒"]
            IR["🌐 產業研究"]
        end

        subgraph Tier2 ["Tier 2: 對抗辯論 (Adversaries)"]
            Bull["🟢 看多研究員"]
            Bear["🔴 看空研究員"]
        end

        subgraph Tier3 ["Tier 3: 決策管理 (Management)"]
            Trader["💼 交易執行員"]
            RM["🛡️ 風險管理員"]
        end
    end

    subgraph V2_Pipeline ["V2 模式：全市場潛力股掃描 (Market Scanner)"]
        V2Script["📜 scripts/v2_scanner.py\n(本地全市場初篩)"]
        SA["🎯 StrategyAnalyst\n(初篩整理 & 2/3淘汰機制)"]
        SecA["🔍 SectorAnalyst\n(板塊聚類 & 產業鏈分析)"]
        RG["處理器: ReportGenerator\n(報告生成與排版)"]
    end

    subgraph Infrastructure ["基礎設施與持久化"]
        Memory[("🧠 V1 Session Memory\n(session_*.json)")]
        SQLite[("🗃️ V2 SQLite Central\n(storage.db)")]
        Evo["📈 Evolution.md\n(自我進化)"]
        Protocol["📜 Shared Protocol\n(shared/protocol.py)"]
        Methodology["📐 TRADING & SCAN METHODOLOGY"]
    end

    subgraph Output_Layer ["報表產出 (隔離原則)"]
        ReportV1["📄 V1 個股研報 (投資策略/產業觀察)"]
        ReportV2["📄 V2 潛力股報告 (潛力股報告/ 子目錄)"]
    end

    %% 連進關係
    User -->|觸發| Orch
    Orch --> TaskMD
    Orch --> Router
    
    %% V1 路由
    Router -->|單股分析| Tier1
    Tier1 -.-> Data_Layer
    Tier1 -->|寫入結果| Memory
    Memory --> Tier2
    Bull <-->|多空對抗辯論| Bear
    Tier2 -->|辯論精華| Trader
    Trader -->|交易提案| RM
    RM -->|4道邊界檢查| Decision{核准?}
    Decision -->|YES| ReportV1
    Decision -->|NO| Trader

    %% V2 路由
    Router -->|市場掃描/潛力股| V2Script
    V2Script --> SA
    SA <-->|交接候選清單與板塊報告| SecA
    SecA -.-> Search
    SA -->|實施 2/3 淘汰機制| RG
    RG -->|寫入 SQLite| SQLite
    RG -->|生成 MD/PDF| ReportV2

    Memory & SQLite -.-> Evo
    Tier1 & Tier2 & Tier3 & SA & SecA -.-> Protocol
    TA & Trader & SA & SecA -.-> Methodology
```

---

## 2. 完整決策流程 (Core Process Flow)

系統遵循「產業優先、數據驅動、風控守門、宏觀支撐」的運作邏輯，根據用戶意圖分為 V1 與 V2 兩大核心流程。

### 2.1 V1 模式：個股深度投研決策流程

```mermaid
sequenceDiagram
    autonumber
    participant U as 使用者
    participant O as 總管 (Orchestrator)
    participant T1 as Tier 1 分析師 (並行)
    participant T2 as Tier 2 辯論員
    participant T3 as Tier 3 管理層
    participant DB as Durable Memory / MCP

    U->>O: 輸入股票代碼 (如 2330)
    O->>DB: 初始化工作區與任務清單 (task.md)
    
    rect rgb(240, 248, 255)
    Note over T1, DB: 第一階段：數據採集與專項分析
    par 四路並行
        T1->>DB: 基本面分析 (ROE/毛利/估值)
        T1->>DB: 技術面分析 (箱型/波浪/價量)
        T1->>DB: 新聞情緒 (媒體/社群/利多空)
        T1->>DB: 產業研究員 (產業鏈/護城河)
    end
    T1->>DB: 存入分析結果 (JSON Session)
    end

    rect rgb(232, 255, 232)
    Note over T2, DB: 第二階段：對抗式辯論
    T2->>DB: 讀取 Tier 1 全面數據
    loop 最多 3 輪回合
        T2->>T2: 多空雙方深度對抗 (Bull vs Bear)
    end
    T2->>DB: 記錄辯論焦點與潛在風險
    end

    rect rgb(255, 250, 205)
    Note over T3, DB: 第三階段：策略合成與風控
    T3->>DB: 基於定量數據計算 TP/SL 與位階
    T3->>T3: 風險管理員執行 4 道硬邊界審查
    alt 審核通過 (APPROVED)
        T3->>O: 提交核准指令
    else 審核失敗 (REJECTED)
        T3->>T3: 返回交易員修正或終止任務
    end
    end

    O->>O: 整合各 Agent 輸出產出 MD/PDF
    O->>DB: 更新 Evolution.md (進化紀錄)
    O->>U: 交付最終投資策略與產業報告
```

### 2.2 V2 模式：全市場潛力股掃描決策流程

```mermaid
sequenceDiagram
    autonumber
    participant U as 使用者
    participant O as 總管 (Orchestrator)
    participant SA as 策略分析師 (StrategyAnalyst)
    participant SecA as 板塊分析師 (SectorAnalyst)
    participant RG as 報告生成器 (ReportGenerator)
    participant DB as SQLite / 檔案系統

    U->>O: 輸入掃描指令 (如 scan / 潛力股)
    O->>O: 意圖識別：切換至 V2 流程
    O->>DB: 初始化任務與追蹤 (trace_v2.md)
    
    rect rgb(240, 248, 255)
    Note over SA, DB: 階段 1：全市場初步篩選
    SA->>DB: 透過 run_command 執行 scripts/v2_scanner.py
    DB-->>SA: 回傳初步篩選清單 (JSON 格式)
    SA->>SA: 整理清單屬性與基礎過濾
    SA->>SecA: 交接初步候選清單
    end

    rect rgb(232, 255, 232)
    Note over SecA, DB: 階段 2：板塊聚類與產業鏈分析
    SecA->>DB: 調用 web_search 進行資金流向與政策催化劑探索
    SecA->>SecA: 識別熱點板塊與產業鏈聯動效應
    SecA->>SA: 產出並回傳《熱點板塊與產業鏈分析報告》 (>800字)
    end

    rect rgb(255, 250, 205)
    Note over SA, RG: 階段 3：最終決策與報告生成
    SA->>SA: 交叉比對：實行「擇優保留 2/3 淘汰機制」
    SA->>SA: 淘汰無宏觀催化劑支撐之弱勢標的
    SA->>RG: 提交最終潛力股名單與板塊分析
    RG->>DB: 存儲報告於 潛力股報告/ 子目錄，洞察寫入 storage.db
    RG->>O: 渲染 MD/PDF (套用 <br> 自動換行優化)
    end

    O->>U: 交付最終《發現潛力股報告》
```

---

## 3. 核心組件說明 (Core Components)

| 層級 | 組件 | 核心職責 |
| :--- | :--- | :--- |
| **Orchestration** | Antigravity SKILL | 系統總指揮，負責任務排程、意圖路由與跨 Agent 通訊。 |
| **Data Layer** | twstock MCP / Web / FinMind | 提供台股核心數據、即時宏觀產業新聞情緒，以及 FinMind 備用籌碼/財報/總經數據。 |
| **V1 Tier 1** | 專項分析師 | 將個股原始數據轉化為結構化見解（Fundamental, Technical, News, Industry）。 |
| **V1 Tier 2** | 對抗性研究員 | 模仿市場多空角力進行辯論，消除單一 Agent 的認知偏差。 |
| **V1 Tier 3** | 管理與風控 | 執行最後生存檢查與風控守門，確保每筆交易符合資金與法令紅線。 |
| **V2 Scanner** | Strategy & Sector Analyst | 執行全市場掃描初篩、板塊聚類、產業鏈分析與 2/3 淘汰機制。 |
| **Persistence** | Memory & SQLite | V1 個股採用 JSON Session，V2 洞察寫入 SQLite (`storage.db`) 確保完全隔離與可追溯。 |

---

## 4. 基礎設施與思考協定

### 4.1 通訊層 (Hybrid Orchestration Layer)
- **Shared Python Core (`shared/`)**: 提供跨服務的通訊協定 (`protocol.py`) 與數據模型 (`models.py`)，確保 AI 在不同 MCP Server 及運行模式間傳遞數據時的結構一致性。
- **METHODOLOGY (`docs/`)**: `TRADING_METHODOLOGY.md` 定義箱型理論與波浪趨勢等定量指標；`SCAN_METHODOLOGY.md` 定義 V2 掃描初篩與板塊聚類淘汰機制。

### 4.2 持久化層與隔離原則 (Persistence & Isolation)
- **Evolution.md**: 記錄各 Agent 的邏輯缺陷與優化原則，實現閉環學習。
- **V1 Session Memory**: 每個 Agent 的單股分析結果存入專屬的 memory 資料夾。
- **V2 獨立存儲**: 全市場掃描產生之報告統一存入 `潛力股報告/` 子目錄，板塊洞察寫入 SQLite，避免污染 V1 個股記憶。

---

## 5. 專案目錄結構

```text
/c:/My/CodeRepo/TWFinAgents/TWFinAgents-Skill/
├── agents/              # 各個 AI Agent (V1/V2) 的性格、記憶與進化數據
├── docs/                # 技術規範、思考協議與交易/掃描策略公式
├── reports/             # 報表儲存路徑 (V1 存根目錄，V2 存 潛力股報告/ 子目錄)
├── scripts/             # V2 全市場掃描封裝腳本 (v2_scanner.py)
├── shared/              # 共享通訊協定、數據模型與報告生成器 (report_generator.py)
├── twstock/             # 提供台股核心數據與分析工具的本地伺服器 (MCP)
├── storage.db           # V2 歷史板塊洞察與資金流向 SQLite 資料庫
└── SKILL.md             # 系統總綱與操作指南
```

---
> [!TIP]
> **系統特色**：
> 1. **雙模並行**：兼具單股微觀深潛 (V1) 與全市場宏觀掃描 (V2)。
> 2. **數據導向**：所有建議均需附帶具體數值 (如 ROE, 箱頂價, FCF 轉正評分)。
> 3. **自我進化**：透過 `Evolution.md` 與預測編碼實現持續學習與動態加權。
> 4. **美學整合**：自動生成優雅的專業報表，支援 PDF 一鍵轉換與自動換行排版。
