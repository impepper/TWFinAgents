# 系統設計 (System Design) - SYS-REPORT (v3.0)

**System ID**: SYS-REPORT
**Project**: TWFinAgents V3
**Version**: 3.0
**Status**: Approved
**Author**: Antigravity (System Design Expert)
**Date**: 2026-05-19

---

## 1. 概覽 (Overview)

### 1.1 系統目的 (System Purpose)
`SYS-REPORT (Reporting & Presentation)` 是 TWFinAgents 的產出與呈現核心。負責將分析與決策結果轉化為專業的金融研報（Markdown/PDF 格式），並在 V3 中，新增 `ExcelConsolidator` 組件，以線程與進程安全的方式將決策指標匯總至集中式 Excel 儀表板，為投資人提供一目了然的投資清單。

### 1.2 系統邊界 (System Boundary)
- **輸入 (Input)**：
  - `AnalysisSession` 中儲存的決策與辯論數據。
  - `SynthesisEngine` 生成的結構化分析指標（如進場價、目標價、停損價、投資建議）。
  - 各個報告的渲染模板（Jinja2）。
- **輸出 (Output)**：
  - 符合排版與檔名規範的 Markdown 投資策略報告與產業觀察報告。
  - 觸發平台 PDF 預覽與渲染的 MCP 委派標籤（如 `[[NATIVE_PDF_REQUEST: ...]]`）。
  - 更新至 `reports/投資策略報告清點彙整.xlsx` 的行數據。
- **依賴系統 (Dependencies)**：
  - 依賴 Python 第三方套件 `openpyxl` 處理 Excel 讀寫。
  - 依賴 `filelock` 確保多子進程寫入 Excel 時的互斥鎖。
  - 依賴 `md2pdf-mcp`（在 Antigravity 平台內）或本地 `md2pdf` CLI 工具生成 PDF。
- **被依賴系統 (Dependents)**：
  - 被 Orchestrator 與 V1/V2 啟動工作流直接依賴，做為流程運行的終點。

### 1.3 系統職責 (System Responsibilities)
**負責**：
- **Excel 匯總**：讀取 `SynthesisEngine` 提取的結構化資訊，將其追加或覆寫至 Excel 總表中。
- **檔案寫入鎖保護**：使用 `filelock` 鎖定 Excel 檔案，防止併發沙盒進程同時寫入導致檔案毀損。
- **同日覆寫與新增策略**：比對 Excel 內的股票代號與報告日期，若當日已存在同股紀錄則予以覆寫更新，若日期不同或無紀錄則新增一行。
- **Markdown / PDF 生成**：合成 Jinja2 模板，渲染符合金融排版標準的報告。
- **PDF 換行控制**：在 Markdown 報告中，針對日期、編號、狀態、資料來源、免責聲明等資訊的每一行結尾，強制加上「雙空格」以維持 PDF 換行格式。
- **檔名與標題控制**：
  - 投資策略報告檔名命名為 `投資策略_{股票代號}_{公司名稱}_{YYYYMMDD}.md`，其 H1 標題必須包含「報告」字樣（例如：`# 投資策略報告：...`）。
  - 發現潛力股報告命名為 `發現潛力股_{YYYYMMDD}.md`。
- **路徑配置**：優先讀取 `config.json` 中的 `report_output_dir` 做為報告檔案存檔路徑。

**不負責**：
- 不負責投資決策邏輯的判斷。
- 不負責技術指標的二次過濾（由 `SYS-SCAN` 負責）。
- 不負責 Webhook API 的非同步佇列調度（由 `SYS-INFRA` 負責）。

---

## 2. 目標與非目標 (Goals & Non-Goals)

### 2.1 目標 (Goals)
- **[G1] 數據無損匯總**：使用 `openpyxl` 寫入 `reports/投資策略報告清點彙整.xlsx`，必須確保數據 100% 完整，無 "None" 或空值欄位。
- **[G2] 併發寫入互斥**：在 5 個子進程併發寫入 Excel 的壓力測試下，不得發生檔案損毀或寫入衝突。
- **[G3] 自動覆寫控管**：同股同日覆寫、異日新增，維持儀表板最新狀態。
- **[G4] PDF 格式美化**：利用雙空格換行控制，確保 PDF 轉換後無文字重疊或意外折行，且 H1 標題包含「報告」二字以符合合規性。
- **[G5] 路徑配置靈活性**：動態讀取 `config.json` 中配置的 `report_output_dir`，以確定最終的檔案存放路徑。

### 2.2 非目標 (Non-Goals)
- **[NG1]** 本系統不提供 Web 前端 Excel 預覽介面，僅生成實體檔案。
- **[NG2]** 不支援對 PDF 的直接編輯（僅能透過 Markdown 源文件重新生成）。

---

## 3. 背景與上下文 (Background & Context)

### 3.1 為什麼需要此系統？ (Why This System?)
在 V3 中，TWFinAgents 新增了 Webhook 被動觸發機制，並將多個任務排入併發佇列中運行。每個任務在獨立的子進程沙盒內運行。當這些子進程在同一時間分析完成並試圖寫入同一個 Excel 匯總報表時，如果沒有檔案鎖（File Lock）保護，將會直接導致 Excel 檔案寫入衝突（PermissionError 或檔案結構損壞）。

此外，為了解決 V2 散亂 Markdown 報告不易閱讀的問題，我們需要一個統一的「投資策略彙整儀表板（Excel）」，將 V1 產出的 TP、SL、Rating 自動提取並匯整，且具備動態覆寫邏輯以防重複灌水。

**關聯PRD需求**：`[REQ-306]` (結構化資料), `[REQ-307]` (Excel 寫入), `[REQ-308]` (檔案鎖), `[REQ-311]` (寫入更新策略)。

### 3.2 限制條件 (Constraints)
- **技術約束**：使用 Python 的 `openpyxl` 來建立與編輯 `.xlsx` 文件，並搭配 `filelock.FileLock` 建立跨進程的互斥鎖。
- **格式約束**：Markdown 檔案中特定的元數據行結尾必須有雙空格，且檔名與標題格式具有嚴格命名規範。

---

## 4. 系統架構 (Architecture)

### 4.1 報告匯總與生成架構圖

```mermaid
graph TD
    Engine[Synthesis Engine] -->|1. 決策完成| JSON[synthesis_output_ticker.json]
    
    subgraph "SYS-REPORT (報告與匯總)"
        JSON -->|2. 調用| Consolidator[Excel Consolidator]
        Consolidator -->|3. 申請寫入鎖| LockFile[excel_report.xlsx.lock]
        LockFile -->|4. 鎖定成功| Excel[reports/投資策略報告清點彙整.xlsx]
        Excel -->|5. 讀取並匹配 Ticker & Date| OverwriteOrAppend{匹配今日紀錄?}
        OverwriteOrAppend -->|Yes| Overwrite[覆寫該行資料]
        OverwriteOrAppend -->|No| Append[追加新行]
        Overwrite -->|6. 保存檔案並釋放鎖| Excel
        Append -->|6. 保存檔案並釋放鎖| Excel
        
        Engine -->|7. 渲染 Markdown| Jinja[Jinja2 Renderer]
        Jinja -->|8. 控制換行加雙空格| MD[Markdown 報告]
        MD -->|9. 委派 PDF 轉換| PDF[Platform MCP / Local md2pdf]
    end

    style Excel fill:#e1f5ff
    style LockFile fill:#fff4e1
    style PDF fill:#e1ffe1
```

### 4.2 核心組件 (Core Components)

| 組件名稱 | 職責 | 技術棧 | 備註 |
| :--- | :--- | :--- | :--- |
| **ExcelConsolidator** | 負責讀取結構化決策指標，將其安全寫入或更新至匯總 Excel 總表。 | `openpyxl`, `filelock` | 每次寫入必須全程在 FileLock 保護區內進行。 |
| **ReportGenerator** | 負責載入 Jinja2 模板生成 V1/V2 報告，控制雙空格換行。 | `jinja2`, `python-std` | 動態自 `config.json` 讀取輸出路徑。 |
| **Integrity Validator** | 檢查生成的報告檔名、H1 標題是否符合規範。 | `python-std` | 實作檔案與內容校驗。 |
| **PDF Converter** | 將 Markdown 文件轉換為 PDF，優先產出平台委派標籤。 | `md2pdf-mcp` | 作為 CLI 運行時會降級調用本地 `md2pdf`。 |

---

## 5. 接口設計 (Interface Design)

### 5.1 Python 類別介面

#### 5.1.1 ExcelConsolidator (excel_consolidator.py)
```python
class ExcelConsolidator:
    def __init__(self, excel_path: str = None):
        """
        初始化匯總器，讀取 config.json 決定存檔路徑
        """
        pass

    def consolidate(self, metrics: Dict[str, Any]) -> str:
        """
        [REQ-307] 匯總核心方法。
        使用 filelock 鎖定檔案，讀取 excel，判斷 Ticker + Date 進行覆寫或追加。
        """
        pass
```

#### 5.1.2 ReportGenerator 擴充方法
```python
class ReportGenerator:
    # 擴充 V3 的檔名與標題格式控制
    def get_report_filename(self, ticker: str, company_name: str, date_str: str) -> str:
        """
        [檔名規範] 返回: 投資策略_{股票代號}_{公司名稱}_{YYYYMMDD}.md
        """
        return f"投資策略_{ticker}_{company_name}_{date_str}.md"
```

### 5.2 結構化指標 JSON 格式 (Synthesis Output Schema)
`SynthesisEngine` 產出之 `synthesis_output_{ticker}.json` 規格如下：
```json
{
  "date": "2026-05-19",
  "ticker": "2330",
  "company_name": "台積電",
  "market": "TW",
  "sector": "半導體",
  "strategy_summary": "受惠於3nm產能滿載及先進封裝需求強勁，基本面展望樂觀，短期技術面處於高檔震盪，建議拉回五日線支撐進場。",
  "rating": "強力買進",
  "current_price": 835.0,
  "entry_price": 820.0,
  "target_price_1": 950.0,
  "target_price_2": 1050.0,
  "stop_loss": 780.0,
  "risk_level": "中等風險",
  "report_filename": "投資策略_2330_台積電_20260519.md",
  "report_filepath": "reports/投資策略_2330_台積電_20260519.md"
}
```

---

## 6. 資料模型 (Data Model)

### 6.1 Excel 試算表結構
`投資策略報告清點彙整.xlsx` 的 A1:O1 表頭與列定義：

| 欄位索引 | 欄位名稱 (表頭) | 資料類型 | 說明 |
| :--- | :--- | :--- | :--- |
| A | 分析日期 | 格式化字串 (YYYY-MM-DD) | 做為同日覆寫比對主鍵之一 |
| B | 股票代號 | 字串 (如 2330, AAPL) | 做為同日覆寫比對主鍵之二 |
| C | 公司名稱 | 字串 (如 台積電, Apple) | 標的繁體或官方名稱 |
| D | 市場別 | 字串 (TW / US) | 標的所屬交易市場 |
| E | 產業板塊 | 字串 (如 半導體, 科技) | 主模組獲取的產業分類 |
| F | 策略摘要 | 字串 (100字以內) | 交易員提煉的簡短投資核心邏輯 |
| G | 投資評等 | 字串 (如 強力買進, 觀望) | 決策管理層最終評分 |
| H | 最新價格 | 浮點數 / 數值 | 報告製作當日該股收盤或最新價格 |
| I | 進場價 | 浮點數 / 數值 | 交易策略建議之建倉價格 |
| J | 目標價1 (TP1) | 浮點數 / 數值 | 第一階段停利目標價 |
| K | 目標價2 (TP2) | 浮點數 / 數值 | 第二階段停利目標價 |
| L | 停損價 (SL) | 浮點數 / 數值 | 交易策略停損價 |
| M | 風險等級 | 字串 (如 低風險, 高風險) | 風控專員最終評定結果 |
| N | 報告檔名 | 字串 | 對應 Markdown 報告的實體檔名 |
| O | 報告路徑 | 字串 (路徑或 Hyperlink) | 本地報告的相對路徑與連結 |

---

## 7. 技術選型 (Technology Stack)

| 領域 | 選擇 | 理由 |
| :--- | :--- | :--- |
| **Excel 引擎** | **openpyxl** | Python 處理 `.xlsx` 格式最成熟、無外部 C 依賴的函式庫，支援儲存格樣式與讀寫。 |
| **併發檔案鎖** | **filelock** | 輕量級跨平台檔案鎖，能在 Windows 和 Linux 上提供一致且可靠的進程級排他鎖保護。 |
| **模板引擎** | **Jinja2** | 支持模板邏輯、過濾器（例如為元數據行自動追加雙空格的 filter）。 |

---

## 8. Trade-offs & Alternatives (權衡與備選方案)

### 8.1 為什麼在寫入時使用 FileLock，而不是使用 SQLite 作為 Excel 寫入的中介？
- **方案 A: SQLite 中介轉存**
  - ❌ **缺點**：如果先寫入 SQLite，再由定時任務（Cron）或單一腳本導出 Excel，會導致使用者無法在 V1 進程結束後「立刻」看到 Excel 更新，喪失即時性。
- **方案 B: FileLock 保護的直接寫入 (✅ 採用)**
  - ✅ **優點**：簡單且符合即時性。只要獲取鎖，即表示獲得 Excel 的獨佔寫入權，寫入完成後立刻釋放。`filelock` 比起 Redis 等分散式鎖更加簡單、免配置，且適合單機多進程架構。

### 8.2 為什麼在 ExcelConsolidator 內「同時」將載入與儲存放在鎖區間？
- ❌ **錯誤做法**：在鎖外部調用 `load_workbook`，然後在鎖區間內進行 `save`。
  - **後果**：當進程 A 載入了 Excel，進程 B 此時獲得鎖並寫入儲存；接著進程 A 獲得鎖，將其載入的舊版數據（未包含 B 的新資料）覆蓋寫入，導致 B 的寫入直接被「遺失」。
- ✅ **正確做法 (採用)**：
  - `with FileLock:` 區間必須包覆 `load_workbook` ➔ `尋找/修改 rows` ➔ `save` 的完整過程。這是一個不可分割的原子操作（Atomic Transaction），徹底防範「髒讀（Dirty Read）」與「丟失更新（Lost Updates）」。

---

## 9. 安全性考慮 (Security Considerations)

### 9.1 檔案路徑與目錄穿越防範
寫入 Excel 或 Markdown 報告時，必須校驗 `report_output_dir` 或輸入之 `ticker` 與 `company_name`：
- 不允許檔名包含 `..`、`/`、`\` 等路徑分隔符，避免分析結果被惡意寫入到 workspace 以外的敏感系統目錄（如 `C:\Windows\` 或 `C:\Users\Administrator\`）。
- 使用 Python 的 `os.path.basename` 或校驗正則進行檔名過濾。

### 9.2 免責聲明強制校驗
在所有生成的策略報告結尾，必須強制寫入標準的繁體中文免責聲明。

---

## 10. 性能考慮 (Performance Considerations)

### 10.1 線程/進程解鎖逾時控制 (Timeout)
為防止某個子進程因異常死鎖（Deadlock）而永遠佔用 Excel 檔案鎖，必須在 `FileLock` 構造中設定合理的 `timeout`（例如 10 秒）。如果超過 10 秒仍無法獲取鎖，應拋出逾時異常、記錄錯誤日誌並繼續運行，以確保整個分析流水線不被鎖死。

### 10.2 雙空格渲染過濾器
使用 Jinja2 自定義過濾器（Filter）或模板控制，在渲染報告開頭的「報告元數據（日期、編號、狀態、資料來源）」與結尾「聲明」時，針對每行末尾自動補齊兩個半角空格（`  `），防止 Markdown 轉 PDF 時，多行被排版引擎擠壓合併在同一行中。

---

## 11. 測試策略 (Testing Strategy)

### 11.1 單元測試 (Unit Testing)
- 驗證 `ReportGenerator` 生成的檔名是否嚴格吻合 `投資策略_{股票代號}_{公司名稱}_{YYYYMMDD}.md`。
- 驗證 H1 標題是否正確包含「報告」字樣。
- 驗證 Markdown 文件中，元數據行結尾是否確實帶有雙空格。

### 11.2 併發衝突集成測試 (Concurrency Testing)
- 撰寫測試腳本，利用多線程/多進程併發調用 `ExcelConsolidator.consolidate()` 寫入 20 筆不同的股票決策指標。
- 驗證寫入結束後，Excel 檔案沒有損毀，且 20 筆資料行數正確無遺漏。

### 11.3 Overwrite/Append 規則測試
- 測試情境 1：寫入 Ticker `"2330"`，日期 `"2026-05-19"`。Excel 原無資料 ➔ 驗證追加一列。
- 測試情境 2：再次寫入 Ticker `"2330"`，日期 `"2026-05-19"` ➔ 驗證該列資料被直接覆寫，總行數不變。
- 測試情境 3：寫入 Ticker `"2330"`，日期 `"2026-05-20"` ➔ 驗證追加新的一列（異日新增）。
