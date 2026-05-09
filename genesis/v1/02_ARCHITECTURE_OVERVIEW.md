# 架構總覽 (Architecture Overview) - TWFinAgents

## 1. 系統架構圖 (Mermaid)

```mermaid
graph TD
    User((用戶)) --> Orchestrator[總管 Orchestrator]
    
    subgraph "Tier 1: 數據採集 (Data Gathering)"
        Orchestrator --> FA[基本面分析師]
        Orchestrator --> TA[技術面分析師]
        Orchestrator --> NSA[新聞情緒分析師]
        Orchestrator --> IR[產業研究員]
    end
    
    subgraph "Tier 2: 對抗式辯論 (Adversarial Debate)"
        FA & TA & NSA & IR --> Bull[看多研究員]
        FA & TA & NSA & IR --> Bear[看空研究員]
        Bull <--> Bear
    end
    
    subgraph "Tier 3: 決策與合成 (Decision & Synthesis)"
        Bull & Bear --> Trader[交易員]
        Trader --> RM[風險管理員]
    end
    
    RM --> FinalReport[最終投資策略報告]
    
    subgraph "橫切關注點: 基礎設施 (Infra)"
        Protocol[通訊協議 / MessageBus]
        Memory[(進化記憶 Evolution)]
        Tracing[執行追蹤 Tracing]
    end
    
    FA & TA & NSA & IR & Bull & Bear & Trader & RM -.-> Protocol
    FA & TA & NSA & IR & Bull & Bear & Trader & RM -.-> Memory
    FA & TA & NSA & IR & Bull & Bear & Trader & RM -.-> Tracing
```

## 2. 系統拆解

### 2.1 協調系統 (Orchestration System - Antigravity Skill Core)
- **ID**: `SYS-ORCH`
- **職責**: 接收用戶輸入、啟動任務、管理整個工作流的生命週期。此組件完全遵循 Antigravity Skill 規範，透過 `SKILL.md` 暴露功能。
- **源碼根目錄**: `SKILL.md` (技能定義), `agents/Orchestrator/`
- **依賴**: 所有子系統。

### 2.2 分析系統 (Analysis System - Tier 1)
- **ID**: `SYS-ANALYSIS`
- **職責**: 負責各個專業領域的數據採集與初步分析。
- **源碼根目錄**: `agents/FundamentalAnalyst/`, `agents/TechnicalAnalyst/`, `agents/NewsSentimentAnalyst/`, `agents/IndustryResearcher/`
- **依賴**: `twstock`, `yfmcp`, `web_search` 等 MCP 伺服器。

### 2.3 合成系統 (Synthesis System - Tier 2 & 3)
- **ID**: `SYS-SYNTHESIS`
- **職責**: 
  - **對抗辯論**：執行看多/看空研究員間的**雙輪攻防辯論**。第二輪必須包含對第一輪論點的反駁與深化，並支援動態工具調用（Web Search/MCP）來強化論據。
  - **決策合成**：計算交易參數（進場/停損/目標價）、執行風控四道硬邊界審核。
- **源碼根目錄**: `agents/BullishResearcher/`, `agents/BearishResearcher/`, `agents/Trader/`, `agents/RiskManager/`

### 2.4 通訊與基礎設施系統 (Communication & Infra System)
- **ID**: `SYS-INFRA`
- **職責**: 
  - **通訊協議**：定義 `AgentMessage` 與 `MessageBus` 的標準。
  - **執行追蹤 (Tracing)**：受 `trace` 參數控制，負責記錄工具調用軌跡與各 Agent 過程報告至 `reports/Tracing/`。
  - **進化反饋環 (Evolution Feedback Loop)**：維護各 Agent 的 `Evolution.md`。支援「歷史與現況驗證比對」機制——當發現 1 週前的歷史紀錄時，自動驅動各 Agent 進行預測與實踐的因果分析，並將優化心得沉澱為經驗加載至當前 Session。
- **源碼根目錄**: `shared/`, `memory/`

## 3. 物理代碼結構 (Project Tree)

```text
TWFinAgents-Skill/
├── .agent/                # 工作流與技能定義
├── agents/                # 各 Agent 的人格定義與持久化記憶
│   ├── Orchestrator/      # 總管定義
│   ├── FundamentalAnalyst/# 基本面定義
│   ├── ...                # 其他專業 Agent
│   └── RiskManager/       # 風控定義
├── docs/                  # 原始技術文檔 (逐步整合至 genesis)
├── genesis/v1/            # 標準化開發規格與技術文件 (當前版本)
├── reports/               # 最終報告產出與 Tracing 紀錄
├── shared/                # 共享 Python 模組 (協議、數據模型)
├── SKILL.md               # 系統主工作流定義 (技能入口)
└── config.json            # 系統全域配置
```

---
*由 Antigravity System-architect 生成*
