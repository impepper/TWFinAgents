# 系統設計 (System Design) - SYS-REPORT

## 1. 概覽 (Overview)

**SYS-REPORT (Reporting System)** 是 TWFinAgents 的產出呈現層。它負責將 Tier 1 到 Tier 3 的分析結果（儲存於 `AnalysisSession` 中）轉化為具備專業視覺品質、符合法規聲明且易於閱讀的投資策略報告與產業觀察報告。該系統支援 Markdown 與 PDF 雙格式輸出，並嚴格執行 `SKILL.md` 定義的結構規範。

### 1.1 關聯需求
- **[REQ-005]**: 專業級報告產出（七大章節、800字產業報告、PDF 規格）。
- **[REQ-001]**: 交易參數（進場、停損、目標價）的精確呈現。
- **[NFR-001]**: 繁體中文語系。
- **[NFR-003]**: 目錄整潔（最終報告存放於根目錄或指定路徑）。

---

## 2. 目標與非目標 (Goals & Non-Goals)

### 2.1 目標 (Goals)
- 自動化合成多 Agent 的分析產出至統一模板。
- 確保 PDF 產出符合專業金融風格（CSS 定製）。
- 實作報告完整性校驗（核對必要章節與風險聲明）。
- 支持報告的「追蹤鏈」連結（在報告末尾引用 `reports/Tracing/` 的詳細日誌）。

### 2.2 非目標 (Non-Goals)
- 本系統不產生新的分析數據，僅負責現有數據的格式化與渲染。

---

## 3. 核心組件 (Core Components)

### 3.1 報告引擎組件

| 組件名稱 | 職責 | 技術實現 |
| :--- | :--- | :--- |
| **Report Assembler** | 將 `AnalysisSession` JSON 數據填入 Jinja2 模板。 | Python + Jinja2 |
| **Style Manager** | 管理報告的視覺風格 (CSS)，包括字體比例 (85%) 與配色。 | CSS + Markdown Headers |
| **PDF Converter** | 將 Markdown 轉換為專業 PDF。 | `md2pdf-mcp` |
| **Integrity Validator** | 校驗報告結構（如：停損價是否存在、風險聲明是否包含）。 | Python Regex/Rule Engine |

---

## 4. 系統架構 (Architecture)

### 4.1 報告生成流水線 (Pipeline)

```mermaid
graph LR
    Session[(AnalysisSession)] --> Assembler[Report Assembler]
    Templates[(MD Templates)] --> Assembler
    
    Assembler --> MD[Draft Markdown]
    MD --> Validator[Integrity Validator]
    
    Validator -- "Passed" --> Styler[Style Manager]
    Styler --> FinalMD[Final Markdown]
    
    FinalMD --> PDF[PDF Converter]
    PDF --> Deliverables[MD & PDF Reports]
```

---

## 5. 接口設計 (Interface Design)

### 5.1 投資策略報告模板結構 [REQ-005]
嚴格遵循 `SKILL.md` 定義的七大章節：
1. **公司優勢與核心業務**
2. **財務健康度與獲利判斷**
3. **關鍵量化數據摘要**
4. **技術面趨勢與位階分析**
5. **產業環境與競爭見解**
6. **看多/看空辯論核心衝突點**
7. **交易策略建議與風險防範**

### 5.2 報告元數據 (YAML Frontmatter)
```yaml
---
ticker: "2330"
company: "台積電"
date: "2026-05-09"
rating: "STRONG_BUY"
target_price: 950
stop_loss: 820
---
```

---

## 6. 詳細設計 (Detailed Design)

### 6.1 PDF 字體比例控制 (85% 規則)
透過 `Style Manager` 在 Markdown 頂部注入自定義 CSS：
```css
<style>
body {
    font-size: 0.85em; /* 符合 85% 字體比例規範 */
    font-family: "Noto Sans TC", sans-serif;
    line-height: 1.6;
}
h1, h2 { color: #1a365d; } /* 金融專業深藍色 */
.risk-statement { border: 1px solid red; padding: 10px; }
</style>
```

### 6.2 自動化風險聲明 (Risk Disclaimer)
系統強制在每份投資策略報告末尾附加以下內容：
> **風險聲明**：本報告由 TWFinAgents AI 系統生成，僅供參考，不構成投資建議。投資者應獨立評估風險並注意資金管理。
> **精確停損建議**：{{ stop_loss_price }} (觸發則立即執行)。

---

## 7. 技術選型 (Technology Stack)

| 領域 | 選擇 | 理由 |
| :--- | :--- | :--- |
| **模板引擎** | Jinja2 | 支持邏輯判斷與循環，易於處理動態數據。 |
| **PDF 轉換** | md2pdf-mcp (Playwright based) | 支援現代 CSS，渲染效果接近網頁視圖。 |
| **字體** | Noto Sans TC | 確保繁體中文在 PDF 中的顯示美觀且不缺字。 |

---

## 8. Trade-offs & Alternatives (權衡與備選方案)

### 8.1 為什麼選擇 Markdown 作為中間格式而不是 HTML？
- **優點**：Markdown 具備極佳的可讀性，用戶即便在沒有 PDF 的情況下也能直接在終端或 GitHub 查看。
- **權衡**：佈局能力不如純 HTML 強大，但對於標準化金融報告而言，Markdown 已足以應付 90% 的場景。

### 8.2 為什麼不使用單一強大的 Prompt 直接產出報告？
- **理由**：穩定性。LLM 直接產出長文報告容易遺漏章節或發生格式錯誤。透過 `Report Assembler` 進行組裝，可以確保報告結構的 100% 穩定。

---

## 9. 安全性與性能 (Security & Performance)

- **性能**：PDF 生成通常是計算密集型任務，應在報告完成後的背景執行，不阻塞主流程。
- **安全性**：PDF 檔案名稱應包含時間戳或 UUID，防止在多人環境下發生檔案覆蓋。
