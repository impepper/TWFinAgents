# ADR 001: 技術棧選擇 (Tech Stack Selection)

## 狀態
已接受 (Accepted)

## 背景
TWFinAgents 是一個基於 Agent 的量化研究系統，需要高度的擴充性（容易增加新 Agent）、強大的數據處理能力（Python）以及良好的報告產出能力。

## 決策
我們選擇以下技術棧：

1. **核心語言**: Python 3.x
   - *原因*: 金融數據分析、非同步處理與 AI 工具整合的首選語言。
2. **Agent 定義模式**: 基於 Markdown 的宣告式定義 (Declarative Definition)
   - *原因*: 使用 `Agent.md`, `Soul.md`, `Identity.md` 等文件定義 Agent 的人格與指令，使非技術人員也能調整 Agent 行為，並符合 Agentic Framework 的主流設計模式。
3. **通訊機制**: Python Dataclasses + MessageBus (內存/文件基礎)
   - *原因*: 提供強型別的通訊契約 (`AgentMessage`)，並透過文件系統 (`memory/`) 達成持久化追蹤。
4. **外部數據集成**: 模型上下文協議 (Model Context Protocol, MCP)
   - *原因*: 透過 `twstock`, `yfmcp` 等 MCP Server 標準化數據存取，解耦核心邏輯與具體爬蟲實現。
5. **報告系統**: Markdown + md2pdf
   - *原因*: 易於生成、易於版本管理，並能透過 CSS 定制專業化外觀。

## 後果
- **正面**: 高度的模組化，Agent 的增減與調整非常直覺。
- **負面**: 目前缺乏標準的 Python 環境管理（如 poetry/venv），部署時需手動安裝依賴。

---
*由 Antigravity Tech-evaluator 生成*
