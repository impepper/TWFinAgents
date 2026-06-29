# Genesis v1.3 - 版本清单

**创建日期**: 2026-05-19
**状态**: Active
**前序版本**: v1.2

## 版本目标
全面重構 V2 系統以支援跨市場 (台股/美股) 分析，引入 Webhook API 觸發機制，並實作投資報告的 Excel 自動化匯總功能。

## 主要变更
- 整合 `finmind` 與 `yfmcp` (yfinance) 等資料來源以支援美股與台股多元市場。
- 實作 Webhook API 作為常駐伺服器，並採用沙盒隔離進程 (`subprocess.Popen`) 拉起 V1 短生命週期分析。
- 建立 `ExcelConsolidator` 將 `SynthesisEngine` 決策結構化輸出至 `投資策略報告清點彙整.xlsx`，並透過 `filelock` 防止並發寫入崩潰。
- 在 V2 潛力股掃描工作流中引入技術指標進階過濾 (Advanced TA Filtering) 機制，於報告生成前進行二次篩選。

## 文档清单
- [x] 00_MANIFEST.md (本文件)
- [x] 01_PRD.md
- [x] 02_ARCHITECTURE_OVERVIEW.md
- [x] 03_ADR/
- [x] 04_SYSTEM_DESIGN/
- [ ] 05_TASKS.md (由 /blueprint 生成)
- [x] 06_CHANGELOG.md
