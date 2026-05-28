# 變更日誌 - Genesis v1.2

> 此文件記錄本版本迭代過程中的微調變更（由 /change 處理）。新增功能/任務需創建新版本（由 /genesis 處理）。

## 格式說明
- **[CHANGE]** 微調已有任務
- **[FIX]** 修正問題
- **[REMOVE]** 移除內容

---

## 2026-05-18 - 微調變更
- [CHANGE] T1.2, T3.1: 整合 finmind skill 作為備用數據源之一。
  - 用戶原話: "加入 finmind skill，並將其作為備用數據源之一"
  - 修改內容: 微調 T1.2 與 T3.1 任務描述與驗收標準，並微調 SYS-DATA.md 設計文檔，明確宣告 finmind skill 的備援數據接口與切換機制。
  - 影響範圍: `05_TASKS.md`, `SYS-DATA.md`
  - PRD 追溯: [REQ-201]

## 2026-05-11 - 微調變更
- [CHANGE] T4.1: 重構 Orchestrator 為 V1/V2 統一進入點。
  - 用戶原話: "讓V1/2一開始都是調用Orchestrator...由Orchestrator判斷去進行各自的工作流"
  - 修改內容: 將 V2 啟動邏輯封裝進 Orchestrator.dispatch() 並更新 main.py。
  - 影響範圍: `Orchestrator`, `main.py`, `ReportGenerator`
  - PRD 追溯: [REQ-ORCH-01]

## 2026-05-11 - 初始化
- [ADD] 啟動 Genesis v1.2 版本：FinMind 原生化與多策略掃描系統。
- [ADD] 基於探索報告 `20260511_FinMind_Native_Skill_and_Turnaround_Scanner_Design.md` 啟動設計。
