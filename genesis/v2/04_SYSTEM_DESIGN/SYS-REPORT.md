# 系統設計文檔：報告系統 (SYS-REPORT) - v2.1

## 1. 概覽 (Overview)
`SYS-REPORT (Reporting & Presentation)` 是 TWFinAgents 的最終產出層。它負責將 Tier 1-3 的分析與辯論結果轉化為具備「金融專業感」的 PDF 與 Markdown 報告。在 v2 中，該系統不再依賴散亂的文字檔，而是統一由 `SYS-DATA` 驅動數據源，並強化了合規性校驗。

## 2. 目標與非目標 (Goals & Non-Goals)
### 目標
- **結構標準化**: 嚴格遵守 `SKILL.md` 的七大章節規範。
- **數據一致性**: 確保報告中的價格與圖表數據來源於 `DataGateway` 的同一時間截點。
- **視覺卓越**: 產出具備自定義 CSS 樣式的高品質 PDF [REQ-005]。
- **追溯性**: 報告需包含關鍵辯論點摘要 (引自 `analysis_traces`)。

### 非目標
- 不負責數據分析或買賣決策邏輯。
- 不負責原始圖表生成（僅負責圖表路徑的嵌入）。

## 3. 系統架構 (Architecture)

### 3.1 報告生成流水線
```mermaid
graph LR
    Session[SQLite: StrategyResults] --> Assembler[Report Assembler]
    Traces[SQLite: analysis_traces] --> Assembler
    
    Assembler --> MD[Markdown Output]
    MD --> Validator[Integrity Validator]
    Validator -->|Success| PDF[md2pdf-mcp]
    PDF --> Final[Final PDF Report]
```

### 3.2 核心組件
1. **Report Assembler**: 使用 Jinja2 模板，將專家 Agent 的專業點評與分析參數進行合成。
2. **Integrity Validator**: 實作「硬規則」檢查（如：必須包含「投資風險聲明」、停損價不得高於進場價等）。
3. **Style Manager**: 封裝 `md2pdf-mcp` 的 V2 特定 CSS（包含繁體中文字體設置與頁眉頁腳）。

## 4. 接口設計 (Interface Design)

### 4.1 報告請求 (GenerateReport)
- `session_id`: 獲取該次分析的所有上下文。
- `format`: `PDF` | `MD` | `BOTH`。
- `include_traces`: 是否在附錄包含詳細辯論過程。

### 4.2 輸出規格
- **Potential Discovery Report**: `發現潛力股_YYYYMMDD.pdf` (或 `.md`)
- **Investment Strategy Report**: `投資策略_{股票代號}_{公司名稱}_{YYYYMMDD}.pdf` (或 `.md`)
- **Industry Observation**: `產業觀察_{股票代號}_{產業名稱}_{YYYYMMDD}.pdf` (或 `.md`)

## 5. Trade-offs & Alternatives
- **即時生成 vs. 延遲渲染**
    - *Decision*: 採即時生成。
    - *Reason*: 報告是投資決策的最後一步，用戶需要立即看到結果。
- **HTML vs. PDF**
    - *Decision*: 統一 PDF。
    - *Reason*: PDF 格式不可篡改且利於離線存檔，符合金融從業人員習慣。

## 6. 安全性與合規 (Security & Compliance)
- **PII 清洗**: 確保報告內容不包含 Agent 的內部 Prompt 或敏感 Key。
- **Disclaimers**: 報告末尾強制插入標準免責聲明，缺少該章節則 Validator 會報錯並攔截 PDF 生成。

## 7. 性能考慮 (Performance Considerations)
- **PDF 渲染**: `md2pdf-mcp` 啟動瀏覽器核心較耗時，應採用非阻塞異步調用，避免卡死 Orchestrator。

## 8. 測試策略 (Testing Strategy)
- **模板一致性測試**: 確保不同個股填入後，排版不會崩潰。
- **字體測試**: 驗證 PDF 在 Windows/macOS 下的繁體中文渲染是否正確。

---
*由 Antigravity System Designer 生成 (v2.1)*
