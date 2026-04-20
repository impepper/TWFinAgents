# TWFinAgents: 台股深度投研多智能體系統 (Skill v1.1.2)

`twfin-analyzing` 是專為 Antigravity 設計的專業台股量化投研 Skill。採用三層對抗性辯論架構（Adversarial Debate），具備自我反省與進化能力。

---

## 🚀 快速啟動
- `/twfin-analyzing [股票代碼/名稱]`：執行深度投研流程。
- `/twfin-analyzing [股票代碼] pdf`：分析後自動導出 PDF 報告。

---

## 🧠 核心架構：3-Tier Pipeline
1. **Tier 1 (Analysts)**：基本面、技術面、消息面數據採集與初步建模。
   - **進化機制**：啟動時讀取 `agents/*/EVOLUTION.md` 獲取歷史優化指導。
2. **Tier 2 (Researchers)**：多/空方對抗辯論。
   - **記憶機制**：檢索 7 天前的歷史分析，對比當前表現進行自我反省。
3. **Tier 3 (Risk & Output)**：執行風控檢查、產出交易提案，並由 Orchestrator 合成進化指令。

---

## 📂 系統詳細目錄與文件結構

### 1. 核心與配置 (Root)
- **`SKILL.md`**: Skill 的核心定義，包含 SOP 流程與多智能體編排邏輯。
- **`config.json`**: 設定報告輸出目錄 (`report_output_dir`) 與全域參數。
- **`pdf-config.json`**: 設定 PDF 導出時的專業佈局參數（如 15mm/20mm 邊距）。

### 2. 技術文檔庫 (`docs/`)
- **`ARCHITECTURE.md`**: 詳細的系統架構圖與組件交互邏輯說明。
- **`THOUGHT_PROTOCOL.md`**: 定義多智能體在進行 `sequential-thinking` 時的邏輯推理標準。

### 3. 多智能體大腦 (`agents/`)
每個職能 Agent 底下均包含以下標準文件結構，實現「人格化」與「成長性」：
- **`SOUL.md`**: **(人格核心)** 定義 Agent 的專業背景（如 CFA 證照）、性格（嚴謹/激進）與溝通風格。
- **`IDENTITY.md`**: 確立 Agent 在團隊中的法定角色與工作邊界。
- **`AGENT.md`**: **(SOP)** 操作手冊，定義工具調用流程與具體分析維度。
- **`PROMPT.md`**: **(CoT)** 提示詞工程核心，規範其內在思考鏈與輸出結構。
- **`USER.md`**: 定義該 Agent 針對終端使用者的交互守則。
- **`EVOLUTION.md`**: **(進化核心)** 紀錄跨 Session 的錯誤反省、邏輯修正與總管大腦的指導。
- **`memory/`**: 存儲對特定股票的歷史分析數據與決定。

### 4. 基礎設施與數據標準 (`shared/`)
- **`protocol.py`**: **(核心協定)** 定義 Agent 間通訊的標準封包格式。
- **`data_models.py`**: **(數據完整性)** Pydantic 數據模型映射，確保數據交換的一致性且防止幻覺。
- **`state.py`**: 全域 Session 狀態管理器。

---

## 🛡️ 安全、反幻覺與免責
- **數據完整性**：嚴禁虛構數據，所有分析必有 `TWSE` 或 `Yahoo Finance` 提供商出處。
- **聲明**：報告內容僅供投研參考，不構成投資買賣建議。
