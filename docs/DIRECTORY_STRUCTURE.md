# TWFinAgents 專案架構與命名規範 (Directory & Naming Standards)

這份文件記錄了 TWFinAgents 專案的標準目錄結構、各資料夾用途、以及嚴格的命名與編碼規範。所有的開發、寫檔與 Agent 操作都必須**無條件遵守**此規範，以確保系統架構的一致性並避免檔案遺失或編碼錯誤。

## 1. 整體目錄架構 (Global Directory Structure)

```text
TWFinAgents-Skill/
├── agents/                 # 各個 Agent 的專屬核心邏輯與持久化記憶
│   ├── FundamentalAnalyst/
│   ├── IndustryResearcher/
│   ├── NewsSentimentAnalyst/ # 注意：必須是精確命名，不可寫成 SentimentAnalyst
│   ├── TechnicalAnalyst/
│   ├── Trader/
│   ├── RiskManager/
│   └── ...                 # 其他通過批准的 Agent 資料夾
├── docs/                   # 系統規範與技術文件 (如 LESSONS_LEARNED.md, 此文件)
├── reports/                # 最終產出的 Markdown/PDF 報告，以及 Tracing 紀錄
├── scratch/                # 棄用的檔案、暫存檔或實驗性腳本放置區
├── shared/                 # 跨 Agent 共用的資源
│   ├── models.py           # 統一的資料流與結構化模型 (Data Models)
│   ├── report_generator.py # 負責處理報告渲染與生成的腳本
│   └── templates/          # Jinja2 報告樣板 (例如 investment_report.md.j2)
├── main.py                 # 主程式進入點 / Orchestrator 啟動腳本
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
└── memory/                 # [重要] 持久化記憶存放區，用於跨 Session 儲存對各標的的分析結果
```

---

## 3. 嚴格命名規範 (Naming Conventions)

系統內任何檔案或變數的創建，均須符合以下命名標準：

### 3.1 目錄與類別命名 (Directories & Classes)
* **Agent 資料夾 / Python Class**: 必須使用 `PascalCase`（大駝峰命名法）。
  * ✅ 正確範例: `NewsSentimentAnalyst`, `FundamentalAnalyst`
  * ❌ 錯誤範例: `news_sentiment_analyst`, `SentimentAnalyst` (漏字)

### 3.2 腳本與模組命名 (Scripts & Modules)
* **Python 檔案**: 必須使用 `snake_case`（底線命名法）。
  * ✅ 正確範例: `report_generator.py`, `models.py`

### 3.3 記憶與報告命名 (Memory & Reports)
* **記憶檔 (Memory)**: `session_{ticker}_{YYYYMMDD}.json`
  * ✅ 範例: `session_5243_20260509.json`
* **分析報告 (Reports)**: `<報告類型>_{ticker}_{公司名稱}_{YYYYMMDD}.<md|pdf>`
  * ✅ 範例: `投資建議_5243_乙盛-KY_20260509.pdf`
  * ✅ 範例: `產業觀察_5243_光電業_20260509.md`
* **追蹤紀錄 (Tracing)**: `trace_{ticker}.md`
  * ✅ 範例: `trace_5243.md`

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
