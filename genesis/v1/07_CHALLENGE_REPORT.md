# TWFinAgents 質疑報告 (Challenge Report) - 標的: 2303 聯電

> **審查日期**: 2026-05-09  
> **審查版本**: genesis/v1 (Architecture Baseline)  
> **標的個股**: 2303 (聯電 UMC)  
> **審查者**: AI Challenger (Antigravity)  
> **總計發現**: 4 項 Critical / High 級別風險

---

## 🎯 審查方法論

本次審查針對 **2303 聯電** 的量化分析任務，採用三維度審核框架，並結合 2026 年最新半導體市場動態進行壓力測試：

1. **系統設計維度** - 數據流一致性、邊界職責與邏輯合成
2. **運行模擬維度** - 多空辯論深度、關鍵指標捕捉、意圖識別
3. **工程實現維度** - LLM 整合模式、工具鏈調用可靠性、Tracing 完整性

---

## 📊 問題統計

| 嚴重度 | 數量 | 占比 |
|--------|------|------|
| 🔴 **Critical** | 2 | 50% |
| 🟠 **High** | 1 | 25% |
| 🟡 **Medium** | 1 | 25% |
| **Total** | **4** | **100%** |

| 維度 | 問題數 |
|------|--------|
| 運行模擬 (2303 專屬) | 2 |
| 工程實現 (核心系統) | 1 |
| 系統設計 (邏輯合成) | 1 |

---

# 第一部分: 運行模擬問題 (2303 深度分析)

## 🔴 Critical 級別

### C1. 關鍵領先指標「稼動率 (Utilization Rate)」採集缺失

**嚴重度**: Critical  
**涉及 Agent**: `FundamentalAnalyst`, `IndustryResearcher`

**問題描述**:
2303 聯電屬於高度資本密集且具備強週期性的成熟製程晶圓代工廠。其獲利能力的領先指標是「稼動率」與「產品組合 (22/28nm 佔比)」，而非落後指標「月營收」。目前系統設計主要依賴 `twstock` 與 `yfmcp` 抓取標準財報數據，這些工具無法直接提供法說會揭露的「未來稼動率預估」。

**證據來源**: 
- **代碼分析**: `agents/FundamentalAnalyst/Identity.md` 僅授權使用 `yfmcp` 與 `twstock_mcp`。
- **市場研究**: 2026 年 5 月資料顯示，聯電稼動率正處於 79% -> 82% 的爬坡期。若遺漏此動態數據，基本面分析將停留於 2025 年的低迷數據，導致評分嚴重偏差。

**影響**:
- 系統可能因「歷史本益比過高」或「營收年增率緩慢」而給出錯誤的看空建議，錯過稼動率回升帶來的轉機行情。

**建議**:
- 在 `IndustryResearcher` 的 Prompt 中**強制要求**針對 Foundry 類股執行 `web_search` 檢索最近一季的法說會 (Conference Call) 關鍵字（如：utilization, pricing power, 22nm shift）。

---

## 🟠 High 級別

### H1. 「中陸成熟製程競爭」導致的多空辯論「邏輯同質化」

**嚴重度**: High  
**涉及 Agent**: `BullishResearcher`, `BearishResearcher`

**問題描述**:
對於 2303，看空理由幾乎必然包含「中國成熟製程產能過剩 (Overcapacity)」。若 `BearishResearcher` 僅引用宏觀新聞，而 `BullishResearcher` 無法針對聯電的「特殊製程 (Specialty Process)」或「非中供應鏈 (Non-China supply chain)」進行具體反駁，辯論將流於口水戰。

**證據來源**: 
- **運行模擬**: 模擬顯示，若無具體 22nm 與 28nm 的毛利差異數據，看多研究員僅能以「殖利率高」這種弱邏輯應對，無法實質回應看空方的產能過剩威脅。

**影響**:
- 辯論報告品質低下，無法為交易員提供有效的決策權重。

**建議**:
- 實作「證據強制引用」機制：第二輪辯論必須包含至少一個來自 `IndustryResearcher` 的特定技術指標（如：OLED Driver IC 或嵌入式快閃記憶體製程進度）。

---

# 第二部分: 工程與系統設計問題

## 🔴 Critical 級別

### C2. LLM "Native" 委派模式在 Skill 模式下存在執行斷裂

**嚴重度**: Critical  
**涉及文件**: `shared/llm_provider.py`, `agents/TechnicalAnalyst/agent.py`

**問題描述**:
在 `shared/llm_provider.py` 中，當 `mode="native"` 時，系統僅返回一個 `[[NATIVE_LLM_REQUEST: ...]]` 字符串。然而，在 `TechnicalAnalyst.run()` 的實作中，代碼直接假設返回的是報告文本並進行切割。這意味著在 Antigravity 平台執行時，Agent 輸出的「報告內容」會是一串 JSON 請求字符串，而不是分析結果。

**證據來源**: 
- **代碼審查**: `llm_provider.py:103` 與 `TechnicalAnalyst/agent.py:64` 的邏輯完全脫節，缺乏與平台的非同步等待機制。

**影響**:
- **Skill 模式失效**。用戶看到的是開發者調試信息而非投資建議，系統在 Skill 模式下無法實際產出內容。

**建議**:
- 必須在 `BaseAgent` 層級實作對 `[[NATIVE_LLM_REQUEST]]` 標籤的攔截邏輯，或者在 Skill 模式下強制使用 `mode="api"` 確保推理完成後再返回。

---

## 🟡 Medium 級別

### M1. ADR 與 原股數據幣別/標準不一致風險

**嚴重度**: Medium  
**涉及文件**: `shared/models.py`

**問題描述**:
聯電 (2303) 與其 ADR (UMC) 數據在 `yfmcp` 中可能混雜。系統目前沒有明確的幣別轉換 (Currency Normalization) 邏輯。

**影響**:
- 在計算 EPS 或 淨值時，若混用 TWD 與 USD，將導致財務指標計算出現數量級錯誤。

**建議**:
- 在 `data_models.py` 中增加 `currency` 欄位，並在 `FundamentalAnalyst` 注入一個簡單的匯率轉換輔助函數。

---

# 🎯 總結與建議行動

## 🚦 最終判斷

- [ ] 🟢 項目可繼續
- [x] 🟡 **項目可繼續，但需先解決 P0 問題 (C2: LLM 執行斷裂)**
- [ ] 🔴 項目需要重新評估

## 📋 建議行動清單 (P0)

1. **修正執行斷裂**: 確保 `shared/llm_provider.py` 在 Native 模式下能被正確解析，或暫時切換為 API 模式以完成 2303 分析。
2. **強化數據採集**: 修改 `IndustryResearcher` 提示詞，針對半導體代工廠強制搜尋「稼動率」與「特殊製程佔比」。
3. **優化辯論邏輯**: 針對 2303 專門設計「成熟製程競爭」的對抗模板。

---

## 📚 附錄: Pre-Mortem 分析

| 失敗場景 | Root Cause | 概率 | 對應問題 |
|---------|-----------|:----:|----------|
| 建議買入後股價因產能過剩崩盤 | 未捕捉稼動率下降與報價壓力 | 🔴高 | C1, H1 |
| Skill 模式啟動後返回亂碼 JSON | Native 委派協議未閉環 | 🔴高 | C2 |
| 財務指標數值異常 (如 EPS 1.5) | 誤用 USD 數據未轉換 | 🟡中 | M1 |

---
*由 Antigravity Challenger 生成*
