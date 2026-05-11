# TWFinAgents v2 質疑報告 (Challenge Report)

> **審查日期**: 2026-05-11
> **審查範圍**: genesis/v2 全部設計文檔
> **審查者**: AI Challenger
> **總計發現**: 3 項主要風險

---

## 🎯 審查方法論
本次審查採用三維度分析框架，重點在於「多源數據一致性」與「頻率限制下的穩定性」。

---

## 📊 問題統計

| 嚴重度 | 數量 | 占比 |
|--------|------|------|
| Critical | 1 | 33% |
| High | 1 | 33% |
| Medium | 1 | 33% |
| **Total** | **3** | **100%** |

---

# 第一部分: 工程實現問題

## 🔴 Critical 級別

### C1. 多 Agent 環境下的 RateLimiter 競態與失效
**嚴重度**: Critical  
**文檔**: `ADR-002`, `02_ARCHITECTURE_OVERVIEW.md`

**問題描述**:
設計中提到實作全域 `RateLimiter`，但在多 Agent 架構下，每個 Agent（FundamentalAnalyst, StrategyAnalyst）可能運行在獨立的進程或 Antigravity 的分流環境中。若 `RateLimiter` 僅實作為 Python 單例對象，不同 Agent 間無法共享計數器，將導致：
- 總頻率超過 FinMind 600次/小時限制。
- 頻繁觸發 429 錯誤導致帳號風險。

**建議**:
- **方案 A**: 使用基於文件的鎖定機制（File-based Lock）或簡單的 SQLite 資料庫來持久化全域計數器。
- **方案 B**: 實作一個獨立的 `DataService` 進程，所有 Agent 透過 Socket/HTTP 統一向其請求數據，由該服務進行排隊。

---

# 第二部分: 系統設計問題

## 🟠 High 級別

### H1. 數據合成邏輯不一致 (Data Schism)
**嚴重度**: High  
**文檔**: `PRD [REQ-201]`, `ADR-001`

**問題描述**:
`StrategyAnalyst` 執行掃描時使用的是「廣域數據」（可能經過簡化以換取速度），而 `FundamentalAnalyst` 在 Tier 1 執行深度分析。若 `DataGateway` 內部的公式（如 ROE = 淨利 / 平均權益 vs 淨利 / 期末權益）未嚴格標準化，會出現：
- 掃描選出的股票，在進入 Tier 1 分析時被基本面分析師以「指標不符」為由推翻。
- 造成 Agent 間的「幻覺式爭執」，損害報告可信度。

**建議**:
- 在 `shared/models.py` 中將指標計算邏輯硬碼為靜態方法，禁止各 Agent 自行計算關鍵指標。

---

# 第三部分: 運行模擬問題

## 🟡 Medium 級別

### M1. 產業賦能反饋導致的執行超時 (Timeout Risk)
**嚴重度**: Medium  
**文檔**: `PRD [REQ-203]`

**問題描述**:
`StrategyAnalyst` 產出候選名單後需等待 `IndustryResearcher` 的「趨勢賦能」。這是一個同步等待過程。如果候選名單多達 50 支股票，產業研究員需要調用 `web_search` 進行大量調研，可能導致：
- 使用者等待時間過長（超過 10 分鐘）。
- Antigravity 環境因超時而中斷任務。

**建議**:
- 改採「批次異步反饋」：產業研究員分批返還洞察，策略分析師動態更新名單權重並先產出初步報告。

---

# 🚦 最終判斷
- [ ] 🟢 項目可繼續，風險可控
- [x] 🟡 項目可繼續，但需先解決 **P0 (C1: RateLimiter 持久化)** 問題
- [ ] 🔴 項目需要重新評估

**判斷依據**: 多 Agent 間的狀態同步是此架構的核心挑戰，若不先解決 RateLimiter 的物理共享問題，系統上線後將極其不穩定。
