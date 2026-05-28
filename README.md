# TWFinAgents: 台股深度投研多智能體系統 (Skill v1.2.0)

`twfin-analyzing` 是專為 Antigravity 設計的專業台股量化投研 Skill。具備 **雙重運行模式 (Dual-Mode Architecture)**，結合三層對抗性辯論架構（Adversarial Debate）與全市場潛力股掃描，具備自我反省與進化能力。

---

## 🚀 快速啟動
- **個股深度投研 (V1)**：
  - `/twfin-analyzing [股票代碼/名稱]`：執行單股深度投研流程。
  - `/twfin-analyzing [股票代碼] pdf`：分析後自動導出 PDF 報告。
- **全市場潛力股掃描 (V2)**：
  - `/twfin-analyzing scan` 或提及「潛力股/市場掃描」：啟動 V2 全市場潛力股掃描與板塊聚類流程。

---

## 🧠 核心架構：雙重運行模式 (Dual-Mode Pipeline)

系統由 **Orchestrator (總管代理人)** 進行意圖識別與路由切換：

### 模式一：個股深度投研 (V1 3-Tier Pipeline)
1. **Tier 1 (Analysts)**：基本面、技術面、消息面、產業面數據採集與初步建模。
   - **進化機制**：啟動時讀取 `agents/*/Evolution.md` 獲取歷史優化指導。
2. **Tier 2 (Researchers)**：多/空方對抗式辯論，消除單一視角盲點。
   - **記憶機制**：檢索歷史分析，對比當前表現進行自我反省。
3. **Tier 3 (Risk & Output)**：交易員合成參數 (Entry/TP/SL)，風險管理員執行 4 道硬邊界審查，並產出報告。

### 模式二：全市場潛力股掃描與板塊聚類 (V2 Market Scanner)
1. **階段 1：SA 初篩 (Initial Screening)**：`StrategyAnalyst` 透過 `run_command` 調用 `scripts/v2_scanner.py` 取得初步篩選清單，交接給板塊分析師。
2. **階段 2：板塊與產業鏈分析 (Sector Analysis)**：`SectorAnalyst` 執行板塊聚類與產業鏈分析，探索宏觀催化劑與資金流向，產出 >800 字深度報告。
3. **階段 3：彙整與報告分發 (Consolidation)**：`StrategyAnalyst` 執行交叉比對與「擇優保留 2/3 淘汰機制」，調用 `shared/report_generator.py` 產出《發現潛力股報告》。
   - **隔離原則**：V2 報告獨立存儲於 `潛力股報告/` 子目錄，歷史洞察寫入 SQLite (`storage.db`)，避免污染 V1 個股記憶。

---

## 📂 系統詳細目錄與文件結構

### 1. 核心與配置 (Root)
- **`SKILL.md`**: Skill 的核心定義，包含 SOP 流程與多智能體編排邏輯。
- **`config.json`**: 設定報告輸出目錄 (`report_output_dir`) 與全域參數。
- **`pdf-config.json`**: 設定 PDF 導出時的專業佈局參數（如 15mm/20mm 邊距）。
- **`main.py` / `main_v2.py`**: Toolkit 模式下的 V1 與 V2 主程式進入點。

### 2. 技術文檔庫 (`docs/`)
- **`ARCHITECTURE.md`**: 詳細的系統架構圖與組件交互邏輯說明。
- **`SCAN_METHODOLOGY.md`**: 定義 V2 全市場潛力股掃描與板塊聚類的代理人協作流程與淘汰機制。
- **`TRADING_METHODOLOGY.md`**: 定義箱型理論 (20日) 與波浪趨勢 (60日) 等定量計算公式。
- **`STANDARDS.md`**: 系統最高準則，包含數據階層、字數限制與角色規範。

### 3. 多智能體大腦 (`agents/`)
包含 V1 專項分析師 (`FundamentalAnalyst`, `TechnicalAnalyst`, `NewsSentimentAnalyst`, `Trader`, `RiskManager`) 以及 V2 專屬分析師 (`StrategyAnalyst`, `SectorAnalyst`)。標準文件結構如下：
- **`Soul.md`**: **(人格核心)** 定義 Agent 的專業背景、性格與溝通風格。
- **`Identity.md`**: 確立 Agent 在團隊中的法定角色與工作邊界。
- **`Prompt.md`**: 提示詞工程核心，規範內在思考鏈與輸出結構。
- **`Evolution.md`**: **(進化核心)** 紀錄跨 Session 的錯誤反省與邏輯修正。
- **`memory/`**: 存儲對特定標的的歷史分析數據與決定。

### 4. 基礎設施與數據標準 (`shared/`)
- **`protocol.py`**: **(核心協定)** 定義 Agent 間通訊的標準封包格式。
- **`models.py` / `data_models.py`**: Pydantic 數據模型映射，確保數據交換一致性。
- **`report_generator.py`**: 負責處理 V2 報告分發與 PDF 渲染。

---

## 🛡️ 安全、反幻覺與免責
- **數據完整性**：嚴禁虛構數據，所有分析必有 `twstock` 或 `Yahoo Finance` 提供商出處。
- **聲明**：報告內容僅供投研參考，不構成投資買賣建議。
