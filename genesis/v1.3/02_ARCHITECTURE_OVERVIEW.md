# 系統架構總覽 (Architecture Overview) - TWFinAgents V1.3

## 1. 系統邊界與職責 (System Boundaries)
TWFinAgents V1.3 是一個文件驅動 (Document-Driven) 的多智能體 (Multi-Agent) 投資決策系統。在 V1.3 中，系統分為四大核心邊界：

1. **Trigger & Routing (觸發與路由層)**
   - **Webhook API**: 作為常駐服務，接收外部請求。
   - **Task Queue**: 緩衝與節流，防止外部 API 速率超限。
   - **Sandbox Launcher**: 使用 `subprocess` 獨立拉起後端工作流。
2. **Orchestration (流程編排層)**
   - **Orchestrator**: 負責意圖解析與市場別 (TW/US) 識別，並初始化 `SessionMetadata`。
   - **V1 (Deep Research)**: 單一個股深度多空對抗分析。
   - **V2 (Market Scan)**: 潛力股掃描與板塊輪動，並於板塊候選個股中導入技術指標進階過濾 (Advanced TA Filtering)。
3. **Data Access (資料存取層)**
   - **DataGateway**: 實作市場感知 (Market-Aware) 的路由邏輯，負責在 `twstock`, `yfinance`, `finmind`, `websearch` 間切換或聯集查詢。
4. **Agent & Synthesis (決策與匯總層)**
   - **Expert Agents**: Tier 1 專項分析師、Tier 2 對抗辯論員、Tier 3 決策管理層。
   - **ReportGenerator**: 生成 Markdown 與 PDF 文件。
   - **ExcelConsolidator**: 提取關鍵決策數據寫入 Excel 總表。

## 2. 物理代碼結構 (Project Tree)
```text
TWFinAgents/
├── main.py                  # CLI 啟動入口 (維持原樣)
├── main_v2.py               # [修改] 支援板塊潛力股的技術指標二次篩選 (REQ-313)
├── server.py                # [新增] Webhook API 啟動入口
├── requirements.txt         # [新增] 套件依賴清單
├── shared/
│   ├── data_gateway.py      # [修改] 支援跨市場路由與多源聯集
│   ├── excel_consolidator.py# [新增] Excel 匯總與檔案鎖邏輯
│   └── report_generator.py  # 報告組裝
├── core/
│   ├── orchestrator.py      # [修改] 支援市場標的識別
│   └── models.py            # [修改] 擴充 SessionMetadata 以支援 Market 屬性
├── agents/                  # [維持原樣] 專家 Agent 邏輯
│   ├── FundamentalAnalyst/
│   ├── TechnicalAnalyst/
│   ├── IndustryResearcher/
│   ├── NewsSentimentAnalyst/
│   ├── StrategyAnalyst/
│   ├── Debate/
│   └── Management/
└── reports/
    ├── 投資策略報告清點彙整.xlsx # [修改] ExcelConsolidator 的目標輸出
    └── ...
```

## 3. 數據流與通信設計 (Data Flow & Communication)
- **進程間通信 (IPC)**:
  - 外部系統 ➔ `server.py` (FastAPI HTTP POST)
  - `server.py` ➔ `Antigravity Agent CLI` (Subprocess Args, e.g., `@tw-fin-agents {ticker}`)
  - 各 Agent 間：透過本地 JSON 檔案 (例如 `agents/{Agent}/memory/session_{ticker}.json`) 與 Memory 實例進行非同步狀態同步。
- **資料庫/檔案存取鎖**:
  - `ExcelConsolidator` 使用 `filelock` 確保 `reports/投資策略報告清點彙整.xlsx` 的寫入具備互斥性。
