# TWFinAgents in Antigravity: 系統架構說明

## 1. 概述 (Overview)

TWFinAgents 是一個基於 Antigravity 架構開發的自動化台股定量研究與交易系統。它整合了來自台灣證券交易所 (TWSE) 與 Yahoo Finance 的數據，並利用 `sequential-thinking` MCP 協議進行深度的分層推理分析。

## 2. 核心組件 (Core Components)

### 2.1 Orchestrator 協調層
- **orchestrator.py**: 負責協調 Tier 1-3 的 Agent 執行流。
- **antigravity_bridge.py**: Antigravity 與 TWFinAgents 的橋樑，負責數據對接與 Pipeline 調用。

### 2.2 數據層 (Data Layer)
- **TwStockMCPServer**: 本地運行的 MCP 服務，提供即時報價、歷史數據以及限流保護。
- **yfmcp**: 獲取基本面數據 (EPS, ROE) 與國際市場指標。

### 2.3 Agent 團隊層
- **分析師團隊 (Tier 1)**: 基本面、技術面、新聞情緒並行分析。
- **研究員團隊 (Tier 2)**: 多空雙方進行對抗性辯論，強化決定信心。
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
├── agents/              # 各個 AI Agent 的邏輯與記憶
├── orchestrator/        # 核心協調器與 Antigravity 整合
├── docs/                # 技術文件與說明文檔
├── shared/              # 共享通訊協定與數據模型範例
└── TWStockMCPServer/    # 官方台股 MCP 伺服器 (Local)
```
