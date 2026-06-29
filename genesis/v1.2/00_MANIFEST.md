# Genesis v1.2 - 版本清單 (FinMind 原生化與多策略掃描系統)

**創建日期**: 2026-05-11
**狀態**: Active
**前序版本**: v1

## 版本目標
將 FinMind 財經數據服務內化為專案原生技能，並建立由 StrategyAnalyst 驅動的多策略台股掃描系統，實現「量化找底、產業找風」的進階分析架構。

## 主要變更
- **數據層**: 引入 `skills/finmind` 獨立技能與 `shared/data_gateway.py` 統一網關。
- **策略層**: 建立 `StrategyAnalyst` 角色與插件化策略系統 (Strategy Plugins)。
- **分析層**: 強化 `IndustryResearcher` 的產業趨勢賦能 (Momentum Acceleration) 職責。

## 文檔清單
- [x] 00_MANIFEST.md (本文件)
- [ ] 01_PRD.md
- [ ] 02_ARCHITECTURE_OVERVIEW.md
- [ ] 03_ADR/
- [ ] 04_SYSTEM_DESIGN/
- [ ] 05_TASKS.md (由 /blueprint 生成)
- [x] 06_CHANGELOG.md
