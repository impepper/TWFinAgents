# 任務清單 (Task Blueprint) - TWFinAgents v1

## 1. 任務依賴圖 (Task Dependency Graph)

```mermaid
graph TD
    subgraph "Phase 1: Foundation (INFRA)"
        T1.1.1[模型定義 models.py] --> T1.1.2[通訊匯流排 bus.py]
        T1.1.1 --> T1.1.3[進化管理器 evolution.py]
        T1.1.1 --> T1.1.4[追蹤日誌 tracing.py]
    end

    subgraph "Phase 2: Analyst Layer (ANALYSIS)"
        T1.1.2 --> T2.1.1[基本面分析師]
        T1.1.2 --> T2.1.2[技術面分析師]
        T1.1.2 --> T2.1.3[新聞情緒分析師]
        T1.1.2 --> T2.1.4[產業研究員]
    end

    subgraph "Phase 3: Intelligence Layer (SYNTHESIS)"
        T2.1.1 & T2.1.2 & T2.1.3 & T2.1.4 --> T3.1.1[雙輪辯論引擎]
        T3.1.1 --> T3.1.2[交易員與風控模組]
    end

    subgraph "Phase 4: Presentation (REPORT)"
        T3.1.2 --> T4.1.1[Jinja2 報告模板]
        T4.1.1 --> T4.1.2[PDF 生成與樣式定製]
    end

    subgraph "Phase 5: Orchestration (ORCH)"
        T1.1.4 & T4.1.2 --> T5.1.1[主工作流 SKILL.md 整合]
        T5.1.1 --> T5.1.2[全流程集成測試 1815]
    end
```

---

## 2. 詳細任務清單

### Phase 1: Foundation (基礎設施系統 - SYS-INFRA)

- [x] **T1.1.1** [REQ-001]: 統一數據模型實作
  - **描述**: 在 `shared/models.py` 中定義 `AnalysisSession`, `AgentMessage`, `ReportSection` 等 Pydantic/Dataclass 模型。
  - **輸入**: SYS-SYNTHESIS.md 中的數據結構定義。
  - **輸出**: `shared/models.py`。
  - **驗證說明**: 導入模組並成功實例化一個包含 Tier 1-3 數據的 `AnalysisSession` 對象。
  - **估時**: 4h
  - **狀態**: 完成 (2026-05-09)

- [x] **T1.1.2** [REQ-004]: 持久化通訊匯流排 (MessageBus)
  - **描述**: 實作 `shared/bus.py`，負責將 Agent 間的消息保存至文件系統，並支持讀取歷史消息。
  - **輸入**: T1.1.1 的數據模型。
  - **輸出**: `shared/bus.py`。
  - **驗證說明**: 模擬兩個 Agent 發送消息，確認在文件系統中生成正確的 JSON 序列化文件。
  - **估時**: 4h
  - **狀態**: 完成 (2026-05-09)

- [x] **T1.1.3** [REQ-002]: 進化管理器 (Evolution Manager) 與 歷史記憶兼容
  - **描述**: 實作 `shared/evolution.py` 與 `shared/memory.py`。支持讀取現有的 `Evolution.md` 格式與 `agents/*/memory/*.json` 歷史紀錄。
  - **輸入**: 現有 `agents/` 目錄結構與 `Evolution.md`。
  - **輸出**: `shared/evolution.py`, `shared/memory.py`。
  - **驗證說明**: 成功解析舊版 `Evolution.md` 中的 ### 標題與教訓，並能讀取歷史 Ticker 的 JSON 總結。
  - **狀態**: 完成 (2026-05-09) - 已實作舊格式解析器與 MemoryManager。

- [x] **T1.1.4** [REQ-004]: 執行追蹤日誌 (Tracing Logger)
  - **描述**: 實作 `shared/tracing.py`，受 `trace=true` 參數控制，將工具調用與意圖記錄至 `reports/Tracing/`。
  - **輸入**: `AnalysisSession`。
  - **輸出**: `shared/tracing.py`, `reports/Tracing/` 目錄結構。
  - **驗證說明**: 運行一段測試邏輯，確認在指定目錄生成 Markdown 格式的追蹤報告。
  - **估時**: 3h
  - **狀態**: 完成 (2026-05-09)

### Phase 2: Analyst Layer (分析系統 - SYS-ANALYSIS)
> [!IMPORTANT]
> **Agent 配置標準化**: 所有 Agent 必須遵循 **4 核心檔案** 規範 (`Soul.md`, `Identity.md`, `Prompt.md`, `Evolution.md`)。開發時需整併冗餘的 `Agent.md` 或 `User.md` 資訊至核心檔案中。

- [x] **T2.1.1** [REQ-003]: 基本面分析師實作 (FundamentalAnalyst)
  - **描述**: 實作 `agents/FundamentalAnalyst/agent.py`。繼承 `BaseAgent`，整合財報採集、估值計算邏輯，並產出結構化報告。
  - **輸入**: AnalysisSession, Soul.md, Identity.md。
  - **輸出**: 更新後的 `AnalysisSession` (包含基本面數據)。
  - **驗證說明**: 針對 1815 運行分析，確認 `tier1_data.fundamental` 欄位被正確填充，且分析師提交的獨立分析報告內容不得少於 500 字。
  - **狀態**: 完成 (2026-05-09) - 已實作 BaseAgent 基礎類別與分析師主體邏輯。

- [x] **T2.1.2** [REQ-001]: 技術面分析師 (TechnicalAnalyst) 實作
  - **描述**: 實作技術指標計算與 K 線型態解讀邏輯。已完成 4 核心檔案優化 (`Soul.md`, `Identity.md`, `Prompt.md`, `Evolution.md`)。
  - **輸入**: `agents/TechnicalAnalyst/Identity.md`。
  - **輸出**: 分析師 Python 邏輯。
  - **驗證說明**: 確認能產出當前趨勢、支撐壓力位與量價異常點，且獨立分析報告內容不得少於 500 字。
  - **狀態**: 完成 (2026-05-09) - 繼承 BaseAgent 並實作核心分析邏輯與配置優化。

- [x] **T2.1.3** [REQ-001]: 新聞情緒分析師 (NewsSentimentAnalyst) 實作
  - **描述**: 實作新聞抓取與情緒評分 (0-100) 邏輯。已完成 4 核心檔案優化 (`Soul.md`, `Identity.md`, `Prompt.md`, `Evolution.md`)。
  - **輸入**: `agents/NewsSentimentAnalyst/Identity.md`。
  - **輸出**: 分析師 Python 邏輯。
  - **驗證說明**: 確認能對特定股票產出量化情緒分數與關鍵事件列表，且獨立分析報告內容不得少於 500 字。
  - **狀態**: 完成 (2026-05-09) - 繼承 BaseAgent 並實作情緒量化與供應鏈聯想邏輯。

- [x] **T2.1.4** [REQ-005]: 產業研究員 (IndustryResearcher) 實作
  - **描述**: 實作產業環境、競爭格局與效益分析。已完成 4 核心檔案優化 (`Soul.md`, `Identity.md`, `Prompt.md`, `Evolution.md`)。
  - **輸入**: `agents/IndustryResearcher/Identity.md`。
  - **輸出**: 分析師 Python 邏輯。
  - **驗證說明**: 確認能產出包含 6 大章節的深度產業觀察報告與競爭力比對，且獨立產業觀察報告字數不得少於 800 字。
  - **狀態**: 完成 (2026-05-09) - 繼承 BaseAgent 並實作產業鏈建模與宏觀趨勢分析。

### Phase 3: Intelligence Layer (合成系統 - SYS-SYNTHESIS)

- [x] **T3.1.1** [REQ-001]: 雙輪對抗辯論引擎實作
  - **描述**: 實作 Bull/Bear 研究員的人格與兩輪攻防邏輯（立場建立、反駁與證據補強）。
  - **輸入**: Tier 1 產出的 `AnalysisSession`。
  - **輸出**: 辯論歷程 JSON。
  - **驗證說明**: 模擬辯論過程，確認第二輪的消息確實包含對第一輪論點的引用與反駁。
  - **狀態**: 完成 (2026-05-09) - 實作 `DebateEngine` 並完成多空雙方的兩輪攻防邏輯與聯網證據搜集。

- [x] **T3.1.2** [REQ-001]: 交易決策與風控合成
  - **描述**: 實作 Trader 與 RiskManager 邏輯，計算交易參數並執行四道風控審核。
  - **輸入**: 辯論結果。
  - **輸出**: 最終決策建議（進場/停損/目標價）。
  - **驗證說明**: 若辯論衝突過大或數據不足，風控應能正確觸發「拒絕建議」。
  - **狀態**: 完成 (2026-05-09) - 導入投資評分 (0-100) 與持有期間建議，並實作四階段風險審核機制。

### Phase 4: Presentation Layer (報告引擎 - SYS-REPORT)

- [x] **T4.1.1** [REQ-005]: Jinja2 報告模板設計
  - **描述**: 設計投資策略與產業觀察的 Markdown 模板。
  - **輸入**: `shared/models.py`。
  - **輸出**: `shared/templates/investment_report.md.j2`。
  - **驗證說明**: 使用測試數據渲染，確認生成文件章節完整、Frontmatter 格式正確，且最終投資建議報告中，各分析師摘要段落篇幅不得少於 200 字。
  - **狀態**: 完成 (2026-05-09) - 建立 `investment_report.md.j2` 並支持 3 層級全數據渲染。

- [x] **T4.1.2** [REQ-005]: PDF 生成與樣式定製
  - **描述**: 整合 `md2pdf-mcp` 並注入專業金融樣式。
  - **輸入**: T4.1.1 產出的 MD。
  - **輸出**: `reports/投資建議_{Ticker}_{Date}.pdf`。
  - **驗證說明**: 檢查 PDF 字體大小與邊距，確認繁體中文顯示正常（Noto Sans）。
  - **狀態**: 完成 (2026-05-09) - 成功串接 `ReportGenerator` 與 `md2pdf-mcp` 並完成繁體中文 PDF 渲染驗證。

### Phase 5: Orchestration (總管系統 - SYS-ORCH)

- [x] **T5.1.1** [REQ-001]: 主工作流 SKILL.md 整合
  - **描述**: 將原先的 `main.py` 重構為符合 `BaseAgent` 規範的 `Orchestrator Agent`，負責 Tier 1-3 的並行/串行執行調度，**並建立全域的目錄與命名規範文件 (`docs/DIRECTORY_STRUCTURE.md`) 以供遵循**。
  - **輸入**: 股票代號 (ticker)。
  - **輸出**: 可運行的系統入口與 Tracing 紀錄。
  - **驗證說明**: 成功運行 `python main.py {ticker}` 調用整個 Tier 1-3 流程，**且確認專案中存在 `docs/DIRECTORY_STRUCTURE.md` 並嚴格規範了目錄、命名與 UTF-8 編碼守則**。
  - **狀態**: 完成 (2026-05-09) - 實作符合 4 核心規範的 `Orchestrator` 並整合進 `main.py` 入口。

- [x] **T5.1.2** [REQ-001]: 2330 台積電 全流程集成測試 (Toolkit & Skill Mode)
  - **描述**: 使用 2330（台積電）作為案例，執行端到端分析。驗證專案作為 Toolkit (CLI) 與 Skill (AI 導讀) 的雙重可用性。
  - **輸入**: 股票代號 2330。
  - **輸出**: 完整的 MD/PDF 報告、Tracing 紀錄與 AI 導讀思維。
  - **驗證說明**: 確認 `main.py` 正確生成報告，且 Antigravity 能讀取報告並基於 Skill 規範向用戶提供決策建議。
  - **狀態**: 完成 (2026-05-09) - 通過 2330 驗證雙模式整合：CLI 生成報告穩定，Skill 模式下 AI 能精準提取核心邏輯並進行導讀。

### Phase 6: Intelligence Realization (智能實體化 - SYS-LLM)

- [x] **T6.1.1** [REQ-001]: LLM 多模態提供者 (LLM Provider) 開發
  - **描述**: 建立 `shared/llm_provider.py`，支援 Google Gemini API 與 Antigravity Native 模式切換。
  - **驗證說明**: 測試在不同環境變數下，系統能正確切換 API 調用或 Native 委派。
  - **狀態**: 完成 (2026-05-09) - 已於 `shared/llm_provider.py` 中實作切換邏輯。

- [x] **T6.1.2** [REQ-001]: 全 Agent 推理邏輯對接
  - **描述**: 重構所有 Agent 的 `run()` 方法，將 hardcoded 模擬內容替換為真實 LLM Prompt，並在 Prompt 中明確注入篇幅指令：分析報告 > 500 字，產業報告 > 800 字，總結段落 > 200 字。
  - **驗證說明**: 運行 2330 分析，確認產出內容具有邏輯深度且每次運行具備隨機性/多樣性。
  - **狀態**: 完成 (2026-05-09) - 已將 `get_completion()` 接入各 Agent，並注入了相應的篇幅指令約束。

---

---

## 3. 複雜度審計 (Complexity Audit)

- **最大單個任務估時**: 8h (T2.1.4, T3.1.1, T5.1.1, T5.1.2) - 合理，符合 AI 開發步調。
- **依賴深度**: 最深 4 層 (Models -> Infra -> Analysis -> Synthesis -> Report) - 符合層級架構設計。
- **循環依賴**: 無。所有數據流向均為單向（從採集到合成再到呈現）。
