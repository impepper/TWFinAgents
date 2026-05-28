# Scout 偵查報告 - TWFinAgents-Skill

**日期**: 2026-05-09
**版本**: v1 (初始偵查)

## 1. 系統指紋 (System Fingerprint)
目前的專案是一個用於台股研究的多 Agent 系統。它**嚴格遵循 Antigravity Agent Skill (技能) 規範**進行開發，採用分層架構（數據採集、辯論、決策），並已配置標準的 `SKILL.md` 與 `skill-rules.json` 以確保在 Antigravity 平台上的相容性。

### 核心組件：
- **Agents**: 9 個專業 Agent（Orchestrator, FundamentalAnalyst, TechnicalAnalyst, NewsSentimentAnalyst, IndustryResearcher, BullishResearcher, BearishResearcher, Trader, RiskManager）。
- **通訊協定**: 定義於 `shared/protocol.py` (MessageBus, AgentMessage)。
- **數據模型**: 定義於 `shared/data_models.py`。
- **技術文件**: 位於 `docs/` (ARCHITECTURE.md, THOUGHT_PROTOCOL.md, TRADING_METHODOLOGY.md)。

## 2. 構建拓撲 (Build Topology)
- **構建根目錄**: 專案根目錄。
- **拓撲類型**: 自定義技能結構。主要定義位於 Markdown 文件中（`Agent.md`, `Soul.md` 等）。
- **依賴項**: 依賴於 `twstock`, `yfmcp`, 以及 `md2pdf-mcp` 等 MCP 伺服器。
- **風險**: 缺乏標準的 Python 套件管理器（如 `pyproject.toml`），使得在不同環境下的依賴管理較為脆弱。

## 3. 運行時拓撲 (Runtime Topology)
- **入口點**: `SKILL.md`（技能定義）以及 `shared/protocol.py`（通訊機制）。
- **處理鏈**: Orchestrator 觸發 Tier 1 (數據) -> Tier 2 (辯論) -> Tier 3 (決策)。
- **契約狀態**: **強 (Strong)**。通訊協議在 Python 代碼和文件中均有明確定義。
- **風險**: 如果 Agent 的提示詞 (Prompt) 定義偏離了 Python 中的 `shared/protocol.py` 或 `data_models.py`，可能存在「協議漂移 (Protocol Drift)」的風險。

## 4. 歷史耦合分析 (Git Forensics)
- **熱點模塊 (Hotspots)**:
  - `SKILL.md`: 核心邏輯與工作流。
  - `shared/protocol.py`: 通訊邏輯。
  - `agents/*/Evolution.md`: 持久化的 Agent 狀態紀錄。
- **耦合度**: Orchestrator 邏輯 (`SKILL.md`) 與各個 Agent 定義之間存在高度耦合。

## 5. 領域概念建模 (Gap Analysis)
- **代碼/文檔中的概念**:
  - `AgentMessage`: 標準化的通訊單元。
  - `Evolution`: Agent 從過往會話中學習的機制。
  - `對抗式辯論 (Adversarial Debate)`: 多空辯證邏輯，確保客觀結論。
- **落差 (Gaps)**:
  - 現有的文檔 (`docs/`) 雖然存在，但需要重新整合以符合用戶要求的標準開發規格與技術文件。
  - 缺乏統一的「開發規範 (Dev Spec)」來連結所有組件。

## 6. 風險矩陣與暗坑
| 風險類型 | 描述 | 影響程度 |
| :--- | :--- | :--- |
| **依賴風險** | 缺乏 `requirements.txt` 或 `pyproject.toml`。 | 中 |
| **邏輯耦合** | 工作流硬編碼在 `SKILL.md` 中。 | 高 |
| **協議漂移** | `Agent.md` 提示詞與 `protocol.py` 定義不一致。 | 中 |
| **資源清理** | 非同步 MessageBus 需要仔細清理會話日誌。 | 低 |

---
*報告由 Antigravity Scout 2.0 生成*
