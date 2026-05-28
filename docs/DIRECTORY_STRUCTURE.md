# TWFinAgents 專案架構與命名規範 (Directory & Naming Standards)

這份文件記錄了 TWFinAgents 專案的標準目錄結構、各資料夾用途、以及嚴格的命名與編碼規範。所有的開發、寫檔與 Agent 操作都必須**無條件遵守**此規範，以確保系統架構的一致性並避免檔案遺失或編碼錯誤。

## 1. 整體目錄架構 (Global Directory Structure)

```text
TWFinAgents-Skill/
├── agents/                 # 各個 Agent 的專屬核心邏輯與持久化記憶
│   ├── FundamentalAnalyst/ # V1 基本面分析
│   ├── IndustryResearcher/ # V1 產業研究
│   ├── NewsSentimentAnalyst/ # V1 新聞情緒 (注意：必須精確命名，不可寫成 SentimentAnalyst)
│   ├── TechnicalAnalyst/   # V1 技術面分析
│   ├── Trader/             # V1/V2 交易執行員
│   ├── RiskManager/        # V1/V2 風險管理員
│   ├── StrategyAnalyst/    # [V2 專屬] 策略分析師 (負責市場掃描初篩與最終決策)
│   └── SectorAnalyst/      # [V2 專屬] 板塊分析師 (負責板塊聚類與產業鏈分析)
├── docs/                   # 系統規範與技術文件 (如 LESSONS_LEARNED.md, SCAN_METHODOLOGY.md)
├── reports/                # 最終產出的 Markdown/PDF 報告，以及 Tracing 紀錄
│   ├── Tracing/            # 執行軌跡紀錄 (trace_*.md)
│   └── 潛力股報告/         # [V2 專屬] 全市場掃描報告獨立存儲子目錄 (隔離原則)
├── scripts/                # 獨立執行的輔助與掃描腳本
│   └── v2_scanner.py       # [V2 專屬] 本地全市場掃描封裝腳本
├── scratch/                # 棄用的檔案、暫存檔或實驗性腳本放置區
├── shared/                 # 跨 Agent 共用的資源
│   ├── models.py           # 統一的資料流與結構化模型 (Data Models)
│   ├── report_generator.py # 負責處理 V1/V2 報告渲染與生成的腳本
│   └── templates/          # Jinja2 報告樣板 (investment_report.md.j2, discovery_report.md.j2)
├── main.py                 # Toolkit 模式 V1 主程式進入點
├── main_v2.py              # Toolkit 模式 V2 全市場掃描進入點
├── storage.db              # [V2 專屬] 存儲歷史板塊洞察與資金流向之 SQLite 中央資料庫
├── config.json             # 系統全域設定檔 (使用純 JSON，註解需透過 "_comment_" 欄位)
└── SKILL.md                # 系統最高位階的指令與運行協議
```

---

## 2. Agent 內部架構規範 (Agent Internal Structure)

任何位於 `agents/` 下的資料夾，都代表一個獨立運作的實體。其內部**必須**具備以下標準結構：

```text
agents/<AgentName>/
├── agent.py                # 該 Agent 的 Python 執行邏輯與類別定義
├── Prompt.md               # 系統提示詞，定義該 Agent 的行為準則與分析框架
├── Identity.md             # Agent 的角色設定、知識邊界與核心目標
├── Soul.md                 # Agent 的性格特質、說話語氣與深度思維模式
├── Evolution.md            # [重要] 紀錄該 Agent 經過錯誤或覆盤後學到的經驗與原則
└── memory/                 # [重要] 持久化記憶存放區，用於跨 Session 儲存對各標的之分析結果
```

---

## 3. 嚴格命名規範 (Naming Conventions)

系統內任何檔案或變數的創建，均須符合以下命名標準：

### 3.1 目錄與類別命名 (Directories & Classes)
* **Agent 資料夾 / Python Class**: 必須使用 `PascalCase`（大駝峰命名法）。
  * ✅ 正確範例: `NewsSentimentAnalyst`, `StrategyAnalyst`, `SectorAnalyst`
  * ❌ 錯誤範例: `news_sentiment_analyst`, `SentimentAnalyst` (漏字)

### 3.2 腳本與模組命名 (Scripts & Modules)
* **Python 檔案**: 必須使用 `snake_case`（底線命名法）。
  * ✅ 正確範例: `report_generator.py`, `v2_scanner.py`

### 3.3 記憶與報告命名 (Memory & Reports)
* **V1 個股記憶 (Memory)**: `session_{ticker}_{YYYYMMDD}.json`
  * ✅ 範例: `session_5243_20260509.json`
* **V2 歷史洞察記憶**: 必須寫入 SQLite (`storage.db`) 進行中央存儲與隔離，避免污染 V1 個股記憶。
* **V1 分析報告 (Reports)**: `<報告類型>_{ticker}_{公司名稱}_{YYYYMMDD}.<md|pdf>`
  * ✅ 範例: `投資策略_5243_乙盛-KY_20260509.pdf` (注意：H1 標題需含「報告」二字，檔名不含)
  * ✅ 範例: `產業觀察_5243_光電業_20260509.md`
* **V2 潛力股報告 (Discovery Reports)**: `發現潛力股_{YYYYMMDD}.<md|pdf>`
  * ✅ 範例: `發現潛力股_20260518.pdf`
* **追蹤紀錄 (Tracing)**: `trace_{ticker}.md` 或 `trace_v2_{YYYYMMDD}.md`
  * ✅ 範例: `trace_5243.md`, `trace_v2_20260518.md`

---

## 4. 編碼與操作規範 (Encoding & Operations Rules)

1. **強制 UTF-8 編碼**: 
   * 所有創建、修改的文件 (`.py`, `.md`, `.json`) 必須**絕對確保為 UTF-8 編碼**。
2. **禁止命令列寫檔**: 
   * **嚴禁**使用終端機指令（如 PowerShell 的 `echo "..." >> file.md` 或 bash 的 `cat`）來新增或附加文字至檔案中。此行為會造成作業系統預設編碼（如 UTF-16 LE）污染原本的 UTF-8 文件，產生無法讀取的 `<NUL>` 亂碼。
   * 任何檔案內容的操作，必須透過專屬的寫檔/取代工具（如 `write_to_file`, `replace_file_content`）來執行。
3. **JSON 註解規範**:
   * 標準 JSON 檔案（如 `config.json`）禁止使用 `//` 或 `/* */` 等會導致 `JSONDecodeError` 的註解寫法。
   * 若需加註，請使用合法鍵值對，例如：`"_comment_api_settings": "這是一段註解"`。
