# DECISION_FLOW — 決策流程依賴架構

## 完整流程圖

```mermaid
flowchart TD
    USER(["👤 使用者\n「分析 2330」"])
    ORCH["🎮 總管大腦 (AI Brain)\nAntigravity SKILL"]

    subgraph TIER1["Tier 1 — 分析師團隊（並行執行）"]
        FA["📊 基本面分析師\nFundamental Analyst\n─────────────────\n優先級: TWStockMCPServer\n遵循: SOUL/IDENTITY/PROMPT\n記憶 Key: {SID}_fundamental_{date}"]
        TA["📈 技術分析師\nTechnical Analyst\n─────────────────\n交叉驗證: TWStock + yfmcp\n遵循: SOUL/IDENTITY/PROMPT\n記憶 Key: {SID}_technical_{date}"]
        NA["📰 新聞情緒分析師\nNews Sentiment Analyst\n─────────────────\n遵循: SOUL/IDENTITY/PROMPT\n記憶 Key: {SID}_sentiment_{date}"]
        IR["🌐 產業研究員\nIndustry Researcher\n─────────────────\n原則: 產業優先 / 宏觀微觀\n長度: > 800 字\n記憶 Key: {SID}_industry_{date}"]
    end

    subgraph TIER2["Tier 2 — 研究員團隊（對抗性辯論）"]
        BR["🟢 看漲研究員\nBullish Researcher\n─────────────────\n角色: 多頭論點捍衛者\n辯論回合: 最多3輪"]
        BER["🔴 看跌研究員\nBearish Researcher\n─────────────────\n角色: 魔鬼代言人\n挖掘: 下行風險/財務隱患"]
    end

    subgraph TIER3["Tier 3 — 管理層（最終決策）"]
        TR["💼 交易員\nTrader\n─────────────────\n決策: 進出場時機\n輸出: TradeProposal"]
        RM["🛡️ 風險管理員\nRisk Manager\n─────────────────\n驗證: 四道硬邊界\n輸出: RiskDecision\n能力: 最終否決權"]
    end

    MCP[("🗄️ MCP twstock Server\nToken Bucket 限流\n─────────────────\n• get_historical_data\n• get_realtime_quote\n• get_price_limits\n• get_stock_codes")]

    MEM[("🧠 OpenClaw\n持久化記憶\n(Durable Memory)")]

    EXEC["⚡ 交易執行\n（需 Telegram 授權確認）"]
    TG["📱 Telegram\n通知 / 二次確認"]

    %% 主流程
    USER --> ORCH
    ORCH -->|並行觸發| TIER1
    FA -->|memory_write| MEM
    TA -->|memory_write| MEM
    NA -->|memory_write| MEM
    MEM -->|memory_search| BR
    MEM -->|memory_search| BER

    BR <-->|A2A 辯論\n結構化協定\n最多3輪| BER
    BR -->|memory_write| MEM
    BER -->|memory_write| MEM
    MEM -->|辯論記錄| TR

    TR -->|TradeProposal| RM
    RM -->|APPROVED ✅| EXEC
    RM -->|REJECTED ❌| TR
    RM -->|大額單→確認| TG
    TG -->|授權| EXEC
    EXEC -->|結果通知| TG

    %% MCP 數據流
    FA -.->|get_historical_data| MCP
    TA -.->|get_historical_data\nget_realtime_quote\nget_price_limits| MCP
    NA -.->|get_stock_codes| MCP
    TR -.->|get_realtime_quote\nget_price_limits| MCP
    RM -.->|get_price_limits\nget_realtime_quote| MCP

    MCP -.->|TWSE API\n(限流保護)| TWSE[("🏦 台灣證券交易所\nTWSE")]

    %% 樣式
    classDef tier1 fill:#dbeafe,stroke:#3b82f6,color:#1e40af
    classDef tier2 fill:#dcfce7,stroke:#16a34a,color:#166534
    classDef tier3 fill:#fef9c3,stroke:#ca8a04,color:#713f12
    classDef system fill:#f3f4f6,stroke:#6b7280,color:#374151
    classDef external fill:#fce7f3,stroke:#db2777,color:#9d174d

    class FA,TA,NA tier1
    class BR,BER tier2
    class TR,RM tier3
    class ORCH,MCP,MEM system
    class TWSE,TG external
```

---

## Agent 間依賴關係矩陣

| | Fundamental | Technical | News Sentiment | Bullish R. | Bearish R. | Trader | Risk Mgr |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Orchestrator** | ▶ 觸發 | ▶ 觸發 | ▶ 觸發 | - | - | - | - |
| **Fundamental** | - | - | - | ⬆ 輸入 | ⬆ 輸入 | - | - |
| **Technical** | - | - | - | ⬆ 輸入 | ⬆ 輸入 | - | - |
| **News Sentiment** | - | - | - | ⬆ 輸入 | ⬆ 輸入 | - | - |
| **Bullish R.** | - | - | - | - | ↔ 辯論 | ⬆ 輸入 | - |
| **Bearish R.** | - | - | - | ↔ 辯論 | - | ⬆ 輸入 | - |
| **Trader** | - | - | - | - | - | - | ⬆ 輸入 |
| **Risk Mgr** | - | - | - | - | - | ↩ 退回 | - |

**圖示說明**：  
`▶ 觸發` = Orchestrator 主動啟動  
`⬆ 輸入` = 從記憶讀取前置 Agent 的輸出  
`↔ 辯論` = A2A 雙向結構化訊息交換  
`↩ 退回` = 審核失敗時退回重新計算

---

## 台股時間軸決策流程

```
07:00 ════════════════════════════════════════════════════════════
      OpenClaw-RL 評估：分析昨日決策結果，計算 Reward Signal

08:30 ════════════════════════════════════════════════════════════
      [Orchestrator 排程觸發]
      ▶ 產業研究員：執行「產業優先」掃描，從全球標準導向在地競爭。
      ▶ 新聞情緒分析師：吸收美股收盤訊息、夜間總經新聞。
      ▶ 基本面分析師：優先透過 TWStockMCPServer (twstock) 更新財報數據。
      ┌─────────────────────────────────────────────────────────┐
      │ 盤前集合競價開始（08:30-09:00）                          │
      │ 技術分析師優先讀取 TWStockMCP 即時數據 (備援: yf)        │
      └─────────────────────────────────────────────────────────┘

09:00 ════════════════════════════════════════════════════════════
      ▶ 三位分析師並行執行（約 5-10 分鐘）
      ▶ 看漲/看跌研究員辯論（3輪，約 5-8 分鐘）
      ▶ 交易員計算最優配置
      ┌─────────────────────────────────────────────────────────┐
      │ 盤中逐筆交易（09:00-13:25）                              │
      │ 每15分鐘監控突破訊號（Token Bucket 保護 TWSE API）       │
      └─────────────────────────────────────────────────────────┘

13:25 ════════════════════════════════════════════════════════════
      ⛔ 風險管理員強制截止：停止所有新的追價指令
      ┌─────────────────────────────────────────────────────────┐
      │ 盤尾集合競價（13:25-13:30）                              │
      │ 需平倉的部位改用市價單參與收盤                           │
      └─────────────────────────────────────────────────────────┘

13:40 ════════════════════════════════════════════════════════════
      ▶ 盤後零股交易（13:40-14:30）：精準再平衡尾數持倉

14:00 ════════════════════════════════════════════════════════════
      [Orchestrator 每日完整分析]
      完整 7-Agent pipeline → 產出盤後日報

14:30 ════════════════════════════════════════════════════════════
      [RL 評估啟動]
      比對盤中預測 vs 實際收盤 → 計算 Reward → 非同步模型優化
```

---

## 通訊協定：Agent 訊息傳遞規格

所有 Agent 間的訊息傳遞使用 `shared.protocol.AgentMessage` 格式：

```json
{
  "sender": "technical_analyst",
  "receiver": "bullish_researcher",
  "msg_type": "technical_report",
  "session_id": "2330_20260412",
  "timestamp": "2026-04-12T09:05:23",
  "payload": {
    "sid": "2330",
    "ma5": 925.0,
    "rsi_14": 52.3,
    "macd": 12.5,
    "box_resistance": 940.0,
    "box_support": 890.0,
    "wave_stage": "主升段",
    "stance": "BUY",
    "confidence": 0.72
  }
}
```

---

## 確定性硬邊界（Risk Manager 四道檢查）

```
┌────────────────────────────────────────────────────────────┐
│                   TradeProposal 進入                        │
│─────────────────┬──────────────────────────────────────────┤
│   Check 1       │  資金足額：                               │
│   資金驗證       │  effective_cash >= 委託金額              │
│                 │  (effective_cash = 現金 - T+2鎖定)        │
│─────────────────┼──────────────────────────────────────────┤
│   Check 2       │  台股漲跌幅：                             │
│   價格合規       │  跌停價 ≤ 委託價 ≤ 漲停價               │
│                 │  漲停 = 前收 × 1.10                       │
│─────────────────┼──────────────────────────────────────────┤
│   Check 3       │  集中度：                                 │
│   風險分散       │  單標的總曝險 ≤ 總資本 × 20%             │
│─────────────────┼──────────────────────────────────────────┤
│   Check 4       │  T+2 交割：                               │
│   交割安全       │  (現金 - 本次委託 - 所有T+2負債) ≥ 0     │
└─────────────────┴──────────────────────────────────────────┘
         │全過                   │任一失敗
         ▼                       ▼
   ✅ APPROVED             ❌ REJECTED / ⚠️ ADJUSTED
```

---

## 代理人定義遵從性 (Agent Compliance)
每個 Agent 的決策邏輯必須由以下三個維度共同約束：
1. **SOUL (靈魂)**: 核心價值。例如基本面分析師的「財務誠信」。
2. **IDENTITY (身分)**: 特有的語言風格與專業口吻。
3. **PROMPT (指令)**: 具體的 CoT 思考步驟與工具採集順序。

## 記憶體命名與存放 (Persistence Logic)
```
agents/{name}/memory/session_{ticker}_{timestamp}.json
```
**規格說明**：
- `{ticker}`: 股票代號 (如 2330)。
- `{timestamp}`: 格式為 `YYYYMMDD_HHMMSS`。
- 每個 Agent 必須將其分析結果（如 `TechnicalReport`, `FundamentalReport`）封裝在此 JSON 中。

**存放路徑**：必須同步存入 `TWFinAgents-Skill/agents/*/memory/` 與已安裝之技能路徑下。
