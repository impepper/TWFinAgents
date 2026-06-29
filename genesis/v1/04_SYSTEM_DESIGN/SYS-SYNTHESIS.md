# 合成系統 (Synthesis System) 系統設計文檔

**System ID**: `SYS-SYNTHESIS`
**Project**: TWFinAgents
**Version**: 1.0
**Status**: Draft
**Author**: Antigravity System-designer
**Date**: 2026-05-09

---

## 1. 概覽 (Overview)

### 1.1 System Purpose (系統目的)
合成系統是 TWFinAgents 的決策大腦。它負責接收 Tier 1 分析師採集的原始數據，通過**多 Agent 對抗式辯論**消除單一視角的偏誤，並最終合成具體的交易策略與執行風控。

### 1.2 System Boundary (系統邊界)
- **輸入 (Input)**: 
  - Tier 1 採集的四大領域數據（基本面、技術面、新聞情緒、產業研究）。
  - 全層級 Agent 的歷史進化經驗 (`Evolution.md`)，包含採集、辯論與合成經驗。
- **輸出 (Output)**: 
  - **投資策略報告**：包含具體交易建議與辯論總結。
  - **交易參數**：進場價、目標價 (TP1/TP2)、停損價 (SL)。
  - **風控決策**：`APPROVED` 或 `REJECTED`。
  - **追蹤報告 (Tracing)**：當 `trace=true` 時，於 `reports/Tracing/` 產出各 Agent 的獨立辯論過程報告。
- **依賴系統 (Dependencies)**: 
  - `SYS-INFRA`: 用於訊息傳遞與進化數據持久化。
  - `web_search`: 用於辯論過程中的動態證據補足。
- **被依賴系統 (Dependents)**: 
  - `SYS-ORCH`: 接收最終報告並呈現給用戶。

### 1.3 System Responsibilities (系統職責)

**負責**:
- 執行**雙輪對抗式辯論** (Bull vs Bear)。
- 確保第二輪辯論對第一輪論點的深度理解與反駁。
- 合成不同領域的衝突數據（如：基本面好但技術面差）。
- 產出符合 `SKILL.md` 規範的七大章節報告。
- 執行風控硬邊界審核。

**不負責**:
- 原始行情數據抓取（由 `SYS-ANALYSIS` 負責）。
- 技能入口觸發與參數解析（由 `SYS-ORCH` 負責）。

---

## 2. 目標與非目標 (Goals & Non-Goals)

### 2.1 Goals
- **[G1] 決策去偏誤化**: 通過看多與看空的對抗，識別過度樂觀或悲觀的陷阱。
- **[G2] 邏輯一致性**: 確保第二輪辯論內容與第一輪邏輯鏈條嚴格掛鉤。
- **[G3] 專業格式符合性**: 投資策略報告必須 100% 符合規範章節。
- **[G4] 零幻覺決策**: 所有建議必須基於 Tier 1 或動態搜尋的證據。

### 2.2 Non-Goals
- **[NG1] 即時高頻交易**: 本系統設計目標為波段/趨勢分析，非毫秒級高頻。

---

## 3. 背景與上下文 (Background & Context)

### 3.1 Why This System?
傳統的量化系統往往缺乏對非結構化數據（如新聞、產業趨勢）的邏輯推導。通過引入多 Agent 辯論，系統能模擬人類基金經理人的投委會決策過程。

**關聯 PRD 需求**: [REQ-001] (三層級架構), [REQ-002] (進化機制), [REQ-005] (專業報告)。

### 3.2 Constraints
- **技術約束 (Antigravity Compliance)**: 
  - 核心邏輯必須使用 Python 3.x 開發，並封裝於 Skill 目錄的 `scripts/` 或 `tools/` 中。
  - 必須能夠通過 `run_command` 或 `mcp_server` 調用，確保在 Antigravity 環境下可直接執行。
- **語言約束**: 全系統通訊與輸出必須使用**繁體中文**，檔案儲存必須使用 **UTF-8** 編碼。
- **性能約束**: 
  - 辯論過程需在 2 分鐘內完成合成。
  - **必須具備頻率限制避讓機制**：針對 MCP 工具（如 `twstock`, `yfmcp`）的 API 限制，需實作重試與緩動邏輯。

---

## 4. 系統架構 (Architecture)

### 4.1 Architecture Diagram (架構圖)

```mermaid
graph TD
    subgraph "Tier 1: 數據採集 (Data Gathering)"
        FA[基本面分析師 Fundamental]
        TA[技術面分析師 Technical]
        NS[新聞情緒分析師 News]
        IR[產業研究員 Industry]
    end

    FA & TA & NS & IR --> DataContext[Tier 1 Data Context]
    DataContext --> BullAgent[看多研究員 BullishResearcher]
    DataContext --> BearAgent[看空研究員 BearishResearcher]
    Evolution[(Evolution Data)] -- "優化採集策略" --> FA & TA & NS & IR
    Evolution -- "提供歷史視角" --> BullAgent & BearAgent
    Evolution -- "決策校準" --> Trader & RiskManager
    
    subgraph "Tier 2: 雙輪辯論 (Adversarial Debate)"
        BullAgent -- "R1: 論點建立" --> DebateBus
        BearAgent -- "R1: 論點建立" --> DebateBus
        DebateBus -- "R2: 攻防辯證 (Context-Aware)" --> BullAgent
        DebateBus -- "R2: 攻防辯證 (Context-Aware)" --> BearAgent
        BullAgent -.-> Search[Web Search / MCP]
        BearAgent -.-> Search
    end
    
    BullAgent & BearAgent --> Trader[交易員 Trader]
    
    subgraph "Tier 3: 合成與風控 (Synthesis & Risk Gate)"
        Trader -- "合成建議 (Entry/TP/SL)" --> RiskManager[風險管理員 RiskManager]
        RiskManager -- "四道邊界審核" --> FinalDecision{決策}
    end
    
    FinalDecision -- "Approved" --> ReportGen[報告生成器]
    FinalDecision -- "Rejected" --> ReportGen
```

### 4.2 Core Components (核心組件)

| Component Name | Responsibility | Tech Stack | Notes |
|---------------|----------------|------------|-------|
| Fundamental Analyst | 提供公司獲利能力、財務健康度與估值數據。 | Python + MCP | 支持個股財務特性進化 |
| Technical Analyst | 提供量化價量指標 (RSI, MACD, MA) 與型態。 | Python + MCP | 支持個股股性/指標偏好進化 |
| News Analyst | 提供重大訊息、媒體觀點與社群情緒脈動。 | Python + Web | 支持媒體信賴度與雜訊過濾進化 |
| Industry Researcher | 提供產業鏈現狀、趨勢與同業競爭力分析。 | Python + Web | 支持產業鏈地圖與競爭者庫進化 |
| BullishResearcher | 建立最強買入論點，挖掘數據中的潛在利多。 | Python + LLM | 追蹤模式下需產出過程文檔 |
| BearishResearcher | 建立最強放空/避險論點，預警潛在風險。 | Python + LLM | 追蹤模式下需產出過程文檔 |
| Trader | 中立合成兩方辯論結論，計算精確交易位階。 | Python + LLM | 基於量化規則與情緒平衡 |
| RiskManager | 最終否決者。檢查資金、價格與邏輯漏點。 | Python + RuleEngine | 擁有最終核准權 |

---

## 5. 接口設計 (Interface Design)

### 5.3 Message Format (Agent 消息格式)

#### 5.3.1 辯論輪次消息 (Debate Message) [REQ-001]

**格式**:
```json
{
  "session_id": "uuid",
  "ticker": "2330",
  "round": 2,
  "sender": "BullishResearcher",
  "context": {
    "opponent_r1_summary": "對方在前一輪提到的毛利率下降風險...",
    "rebuttal_points": [
      "針對毛利率，實際上研發投入轉產能後將會回升...",
      "動態證據 (Search Result): 2330 近期法說會提到..."
    ]
  },
  "verdict": "STRONG_BUY",
  "confidence": 0.85
}
```

---

## 6. 數據模型 (Data Model)

### 6.1 統一分析會話結構 (Unified Analysis Session)
系統採用單一 JSON 結構紀錄完整生命週期，確保數據追蹤、辯論上下文與自我進化的連貫性。

```typescript
interface AnalysisSession {
  // 1. 會話元數據 (Metadata)
  metadata: {
    session_id: string;      // UUID
    ticker: string;          // 股票代號 (e.g., "2330")
    timestamp: string;       // ISO 8601
    config: {
      trace: boolean;        // 是否開啟追蹤
      model: string;         // 當前執行模型 (e.g., "Gemini 3.1 Pro")
      is_fallback: boolean;  // 是否處於降級模式
    }
  };

  // 2. 進化上下文 (Evolution Context)
  evolution: {
    last_analysis_date: string | null;
    historical_lessons: string[];    // 從 Evolution.md 讀取的優化要點
    applied_rules: string[];        // 本次分析適用的修正規則
  };

  // 3. Tier 1: 原始分析結果 (Data Collection)
  tier1_data: {
    fundamental: { data: any, report: string, source: "MCP" | "WEB" };
    technical: { data: any, report: string, source: "MCP" | "WEB" };
    news_sentiment: { 
      score: number;      // -1.0 to 1.0
      key_events: string[];
      report: string; 
    };
    industry: { 
      chain_level: "UP" | "MID" | "DOWN";
      competitors: string[];
      report: string; 
    };
  };

  // 4. Tier 2: 辯論歷程 (Adversarial Debate)
  tier2_debate: {
    round_1: {
      bull_thesis: string;
      bear_antithesis: string;
    };
    round_2: {
      bull_rebuttal: string;     // 針對 R1 Bear 的反駁
      bear_rebuttal: string;     // 針對 R1 Bull 的反駁
      dynamic_evidence: string[]; // R2 過程中額外搜尋的證據
    };
  };

  // 5. Tier 3: 決策與合成 (Synthesis & Risk)
  tier3_synthesis: {
    trader: {
      entry_price: number;
      tp1: number;
      tp2: number;
      sl: number;
      position_size: string; // e.g., "20%"
      logic: string;
    };
    risk_manager: {
      status: "APPROVED" | "REJECTED";
      audit_findings: string[];
      gate_checks: {
        capital_safety: boolean;
        price_validity: boolean;
        risk_diversification: boolean;
        settlement_security: boolean;
      };
    };
  };

  // 6. 最終產出 (Final Outputs)
  outputs: {
    strategy_report_md: string; // 報告存儲路徑
    industry_report_md: string;
    tracing_log_md?: string;
  };
}
```

---

## 7. 技術選型 (Technology Stack)

### 7.1 Core Technologies
| Domain | Choice | Rationale |
|--------|--------|-----------|
| Implementation | **Antigravity Skill Pattern** | 將 Python 邏輯作為 Skill 工具 (Scripts) 調用，符合部署規範。 |
| Agent Framework | Python Standard Lib | 保持輕量化，不依賴外部複雜 Agent 框架，確保跨平台穩定性。 |
| Reasoning | LLM (DeepSeek/Claude) | 透過 Antigravity 內建模型調用能力處理辯證邏輯。 |
| Search | Tavily / Google Search | 獲取即時新聞與論據補足。 |
| Serialization | UTF-8 JSON | 確保所有 Session 與報告在 Windows/Linux 平台下編碼一致。 |

---

## 8. Trade-offs & Alternatives (權衡與備選方案)

### 8.1 為什麼選擇「雙輪辯論」而不是「多輪」或「單輪」？
- **Option A: 單輪辯論 (One-shot)**
  - ❌ 缺點: 缺乏攻防，Agent 容易陷入自說自話。
- **Option B: 多輪辯論 (> 3 輪)**
  - ❌ 缺點: Token 消耗高，且邏輯容易發散，邊際效用遞減。
- **Option C: 雙輪辯論 (✅ Selected)**
  - ✅ 優點: 第一輪確立立場，第二輪強制要求「回應用戶」與「回擊對手」，足以產生高品質的對抗性且性能受控。

### 8.2 為什麼 RiskManager 使用「規則 + LLM」雙重校驗？
- **單純 LLM**: 容易在極端市場情緒下給出過於寬鬆的停損位。
- **單純規則**: 缺乏對特殊產業狀況的理解。
- **權衡**: 風控員先用 LLM 分析邏輯，最後由規則引擎執行「停損價必須低於進場價 X%」等硬邊界檢查。

---

## 9. 安全性考慮 (Security Considerations)

- **Prompt 安全**: 設置系統層級指令，防止 Agent 輸出虛擬的財務數據（必須有來源）。
- **數據完整性**: 通過 `reports/Tracing/` 記錄所有中間思維過程，防止決策黑盒化。

---

## 10. 性能考慮 (Performance Considerations)

### 10.1 Optimization Strategies (優化策略)
1. **並行執行**: 第一輪辯論 Bull/Bear 採並行非同步執行，以最大化利用時效。
2. **Context 裁剪**: 在第二輪辯論時，僅保留第一輪的核心摘要而非全部原文，以避免 Token 溢出與焦點模糊。
3. **Async I/O**: 核心邏輯採用異步調用 MCP 工具，減少等待時間。

### 10.2 API Rate Limit Handling (頻率限制處理)
針對 MCP 工具可能遇到的 Request Limit，系統採取以下機制：
1. **指數退避重試 (Exponential Backoff)**：當工具返回 429 或超時錯誤時，自動延遲重試（1s, 2s, 4s...）。
2. **數據持久化緩存 (Local Caching)**：Tier 1 已獲取的數據必須完整傳遞給 Tier 2，嚴禁在辯論中重複請求相同的基礎財務指標。
3. **請求分流 (Request Throttling)**：在並行執行時，限制同時併發的工具調用數量（Max Concurrency = 2），防止觸發 API 封鎖。
4. **備援路徑 (Fallback Paths)**：若主數據源持續限流，自動切換至備援源或 Web Search 抓取公開數據。

### 10.3 LLM 配額與模型降級 (LLM Quota & Model Fallback)
為了應對 Antigravity 環境中不同模型的 Quota 限制（如 Gemini 3.1 Pro 額度用罄），系統實作「層級化模型降級」策略：
1. **配額偵測**：當系統偵測到 LLM 返回 `RESOURCE_EXHAUSTED` (Quota 耗盡) 或持續性的 Rate Limit 錯誤時，自動啟動切換流程。
2. **模型優先級鏈 (Priority Chain)**：
   - **優先級 1 (高邏輯要求)**：Gemini 3.1 Pro / Claude Opus (適用於 Tier 2 辯論與 Tier 3 合成)。
   - **優先級 2 (高效能備援)**：Gemini 3 Flash / GPT OSS (適用於數據採集摘要與初步分析)。
3. **動態切換邏輯**：
   - 若優先級 1 模型配額用完，自動降級至優先級 2 模型繼續執行當前任務，確保分析流程不中斷。
   - **自我修復提示**：降級至 Flash 等輕量模型時，自動調整 Prompt 以減少單次上下文壓力，提升生成穩定性。
4. **狀態反饋**：在最終報告中標註本次分析所使用的核心模型，確保用戶知曉推理能力的位階（例如：標註 [Fallback to Flash Mode]）。

---

## 11. 测试策略 (Testing Strategy)

- **對抗性測試**: 刻意餵入「財報差但股價漲」的極端數據，測試雙方是否能產生合理的邏輯碰撞。
- **回歸測試**: 確保重整後的 `SYS-SYNTHESIS` 在處理歷史個股時，產出的報告格式與現有 `reports/` 案例完全一致。

---
*由 Antigravity System-designer 生成*
