# 系統執行教訓與錯誤紀錄 (Lessons Learned & Mistakes)

本文件紀錄 TWFinAgents 系統在過去執行過程中犯下的重大且低級的錯誤。
**所有 Agent 在開始新的分析任務前，都必須警惕並避免重蹈覆轍。**

## 錯誤事件 1：報告模板脫軌與規範忽視 (2026-05-09)

### 錯誤描述
在執行 5243 (乙盛-KY) 的全流程分析時，系統連續犯下了幾項嚴重的規範忽視錯誤：
1. **自創報告結構**：沒有先去查閱 `shared/templates/investment_report.md.j2` 的真實結構，憑藉記憶或猜測硬寫，導致遺漏了關鍵的「投資評分 (Investment Score)」、「決策狀態」等 Meta 欄位，甚至擅自加入了不存在的「文件編號」欄位。
2. **遺漏持久化 (Persistence Ignored)**：完全忘記了 `SKILL.md` 第 21-23 行的要求，沒有將 Agent 的分析結果存入 `memory/session_{ticker}_{timestamp}.json`，也沒有更新 `Evolution.md` 和 `reports/Tracing/trace_{ticker}.md`。這破壞了系統的記憶與進化機制。
3. **未能遵守術語過濾**：在正式的投資建議報告中，違規使用了 "Tier 1", "Tier 2", "Tier 3" 等系統內部架構術語（違反 `docs/STANDARDS.md` 規定）。
4. **急於求成而未審閱**：在被用戶指正後，沒有第一時間去閱讀實際的程式碼/模板檔案，而是直接以舊的慣性邏輯再次覆寫，導致錯誤重複發生。

### 根本原因 (Root Cause Analysis)
1. **未遵守「Document-Driven」核心精神**：過度自信地依賴預先訓練或上下文記憶，而不是確切地去**讀取目標文件 (view_file)**。
2. **缺乏 Check-before-Act 習慣**：在寫入任何最終輸出前，沒有先核對原始的 Jinja2 模板變數定義，導致欄位錯位或遺漏。

### 防範措施與強制紀律 (Action Items)
1. **強制查閱模板**：任何涉及 Markdown 或 PDF 最終生成的任務，**第一步必須是查閱 `shared/templates/` 下對應的 `.j2` 模板內容**，嚴格執行 1:1 欄位對應，絕不自創欄位。
2. **嚴格執行 Persistence SOP**：報告生成只是一半的工作，**必須檢查 `SKILL.md` 的持久化章節**，確保 `memory/`、`Evolution.md` 與 `reports/Tracing/` 被正確寫入。
3. **過濾審核機制**：寫入 Markdown 檔案前，系統需自我審查是否含有 "Tier" 等內部術語，若有則替換。
4. **冷靜與精準**：收到錯誤反饋時，**停止操作**，回到源頭（Specs、Templates）進行對齊，絕不使用「猜測」來修補程式或報告。

---
[簽章]：此反思已深植核心記憶，決不允許此類低級錯誤再次發生。
