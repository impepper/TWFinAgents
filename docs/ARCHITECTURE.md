# TWFinAgents in Antigravity: 系統架構說明

## 1. 概述 (Overview)

TWFinAgents 是一個基於 Antigravity 架構開發的自動化台股定量研究與交易系統。它整合了來自台灣證券交易所 (TWSE) 與 Yahoo Finance 的數據，並利用 `sequential-thinking` MCP 協議進行深度的分層推理分析。

## 2. 核心組件 (Core Components)

### 2.1 AI 指揮與通用協定層 (Hybrid Orchestration Layer)
- **Antigravity SKILL**: 系統的核心大腦，直接編排 Multi-Agent 工作流。
- **Shared Python Core (shared/)**: 提供跨服務的通訊協定 (`protocol.py`) 與數據模型 (`data_models.py`)，確保 AI 在不同 MCP Server 間傳遞數據時的結構一致性。
- **TRADING_METHODOLOGY.md**: 定義了箱型理論、波浪理論等定量指標的計算公式。

### 2.2 數據層 (Data Layer)
- **twstock**: 本地運行的台股數據與分析 MCP 服務，提供即時報價、大盤統計、籌碼數據、財務報表及估值指標。
- **yfmcp**: 獲取基本面數據 (EPS, ROE) 與國際市場指標。

### 2.3 Agent 團隊層
- **分析師團隊 (Tier 1)**: 基本面、技術面、新聞情緒、**產業研究 (Industry Research)** 之並行分析。產業研究員負責產出深度產業鏈觀察報告。
- **研究員團隊 (Tier 2)**: 多空雙方結合 Tier 1 的數據與產業背景進行對抗性辯論，強化決定信心。
- **管理層 (Tier 3)**: 交易員計算配置，風險管理員執行嚴格的風控審核。

## 3. 深度思考流程 (Deep Thinking Workflow)

系統依照以下流程執行：
1. **任務接收**: Assistant 接收使用者指令或排程任務。
2. **數據獲取**: 使用 MCP 工具獲取指定標的（如 `2330.TW`）的技術與財報數據。
3. **深度推理**: 使用 `sequential-thinking` 進行跨維度邏輯分析。
4. **Agent 協作**: Bridge 將數據封裝並送入 Multi-Agent 系統產出結論。
5. **決策與反饋**: 最終由 Assistant 產出投資建議報告。

## 4. 專案目錄結構

```text
/c:/My/TWFinAgents/
├── agents/              # 各個 AI Agent 的性格、記憶與進化數據 (不再含 scripts/)
├── docs/                # 技術規範、思考協議與交易策略公式 (TRADING_METHODOLOGY.md)
├── reports/             # 最終產出的投資策略報告與產業分析報告 (MD/PDF)
├── shared/              # 共享通訊協定與範例數據模型
└── TWStockMCPServer/    # 提供台股核心數據與分析工具的本地伺服器
```
