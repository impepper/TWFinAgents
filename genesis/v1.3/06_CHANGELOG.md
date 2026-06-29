# 变更日志 - Genesis v1.3

> 此文件记录本版本迭代过程中的微调变更（由 /change 处理）。新增功能/任务需创建新版本（由 /genesis 处理）。

## 格式说明
- **[CHANGE]** 微调已有任务（由 /change 处理）
- **[FIX]** 修复问题
- **[REMOVE]** 移除内容

---

## 2026-05-19 - 初始化
- [ADD] 创建 Genesis v1.3 版本
- [CHANGE] 更新 PRD (REQ-305) 明確 Webhook 觸發將以 Antigravity Agent Skill 模式 (`@tw-fin-agents {ticker}`) 進行隔離執行
- [CHANGE] 根據用戶反饋解決 PRD 待決問題：新增 REQ-309 (不需 callback 僅回傳 202)、REQ-311 (同日覆寫 Excel，異日新增)、REQ-312 (美股技術指標預設沿用 20 日標準)
- [ADD] 補齊 PRD 與架構規劃中對 V2 潛力股技術指標進階過濾 (REQ-313/REQ-314 與 Scenario C) 的缺漏，確保對齊 Scout 報告第 4 點。
- [CHANGE] 修正 ADR-002 的設計描述，將原先規劃的獨立 rate_limiter.py，修正為對應目前實際以 SQLite storage.db (`rate_limit_logs`) 進行持久化請求日誌及由 DataGateway / TurnaroundStrategy 共同實施流控與快取之實作狀態。並明確指出僅 FinMind API 具有註冊 Token 的硬性流控限制，其他工具（如 yfinance, twstock）僅採軟性流控。
- [CHANGE] 更新 ADR-003 策略插件實作方式，加入「規則一致性約束」，嚴格要求策略插件（.py 代碼邏輯）與元數據（.md 文本描述）中定義的篩選規則內容必須保持 100% 一致。


