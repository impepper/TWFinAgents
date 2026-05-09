# TWFinAgents in Antigravity: 系統架構與決策流程

## 1. 系統架構圖 (System Architecture)

本系統採用 **三層級代理人 (Multi-Agent) 協作模型**，結合定量分析與對抗性辯論，為台股投資提供專業級的決策支援。

```mermaid
graph TB
    subgraph Client_Interface ["使用者介面與編排層"]
        User(["👤 使用者指令"])
        Orch["🎮 Orchestrator (Antigravity SKILL)"]
        TaskMD["📝 task.md (任務追蹤)"]
    end

    subgraph Data_Layer ["數據存取層 (Data Layer)"]
        direction LR
        TWStock[("🗄️ TWStock MCP\n(核心台股數據)")]
        YF[("🌐 Yahoo Finance\n(備援/國際指標)")]
        Search[("🔍 Web Search\n(產業新聞/情緒)")]
    end

    subgraph Agent_Core ["AI 代理人核心 (Agent Core)"]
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

    subgraph Infrastructure ["基礎設施與持久化"]
        Memory[("🧠 Durable Memory\n(session_*.json)")]
        Evo["📈 Evolution.md\n(自我進化)"]
        Protocol["📜 Shared Protocol\n(shared/protocol.py)"]
        Methodology["📐 TRADING_METHODOLOGY"]
    end

    subgraph Output_Layer ["報表產出"]
        ReportMD["📄 Markdown 報告"]
        ReportPDF["📕 PDF 專業報告"]
    end

    %% 連進關係
    User -->|觸發| Orch
    Orch --> TaskMD
    Orch --> Tier1
    
    Tier1 -.-> Data_Layer
    Tier1 -->|寫入結果| Memory
    
    Memory --> Tier2
    Bull <-->|多空對抗辯論| Bear
    
    Tier2 -->|辯論精華| Trader
    Trader -->|交易提案| RM
    RM -->|4道邊界檢查| Decision{核准?}
    
    Decision -->|YES| Output_Layer
    Decision -->|NO| Trader
    
    Memory -.-> Evo
    Tier1 & Tier2 & Tier3 -.-> Protocol
    TA & Trader -.-> Methodology
```

---

## 2. 完整決策流程 (Core Process Flow)

系統遵循「產業優先、數據驅動、風控守門」的邏輯。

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

---

## 3. 核心組件說明 (Core Components)

| 層級 | 組件 | 核心職責 |
| :--- | :--- | :--- |
| **Orchestration** | Antigravity SKILL | 系統總指揮，負責任務排程與跨 Agent 通訊。 |
| **Data Layer** | twstock MCP | 系統動力來源，提供台灣市場最深層的即時與歷史財報數據。 |
| **Tier 1** | 專業分析師 | 將原始數據轉化為結構化見解（Fundamental, Technical, News, Industry）。 |
| **Tier 2** | 對抗性研究員 | 模仿市場多空角力，消除單一 Agent 的認知偏差。 |
| **Tier 3** | 管理與風控 | 執行最後的生存檢查，確保每筆交易均符合資金與法令紅線。 |
| **Persistence** | Durable Memory | 確保所有思考過程、數據快照與進化路徑均有跡可循。 |

---

## 4. 基礎設施與思考協定

### 4.1 通訊層 (Hybrid Orchestration Layer)
- **Shared Python Core (shared/)**: 提供跨服務的通訊協定 (`protocol.py`) 與數據模型 (`data_models.py`)，確保 AI 在不同 MCP Server 間傳遞數據時的結構一致性。
- **TRADING_METHODOLOGY.md**: 定義了箱型理論、波浪理論等定量指標的計算公式。

### 4.2 持久化層
- ** Evolution.md**: 記錄每次分析的邏輯缺陷，實現閉環學習。
- **Session Memory**: 每個 Agent 的分析結果必須存入專屬的 memory 資料夾中，確保上下文可追溯。

## 5. 專案目錄結構

```text
/c:/My/CodeRepo/TWFinAgents/TWFinAgents-Skill/
├── agents/              # 各個 AI Agent 的性格、記憶與進化數據
├── docs/                # 技術規範、思考協議與交易策略公式 (TRADING_METHODOLOGY.md)
├── reports/             # 報表儲存路徑 (預設目錄，實際位置遵循 config.json 之 report_output_dir)
├── shared/              # 共享通訊協定與範例數據模型
├── twstock/             # 提供台股核心數據與分析工具的本地伺服器 (MCP)
└── SKILL.md             # 系統總綱與操作指南
```

---
> [!TIP]
> **系統特色**：
> 1. **數據導向**：所有建議均需附帶具體數值 (如 ROE, 箱頂價)。
> 2. **自我進化**：透過 `Evolution.md` 實現持續學習。
> 3. **美學整合**：自動生成優雅的專業報表，支援 PDF 一鍵轉換。
