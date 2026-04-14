---
description: 觸發 TWFinAgents 總管大腦執行完整台股深度投研流程
---
// turbo-all
當使用者輸入類似「TWFinAgent 請幫我分析 台股 [股票代號]」或調用此 workflow 時，請你進入 Orchestrator (總管大腦) 模式，並嚴格遵循以下步驟執行：

1. **代號解析 (若輸入為公司名稱)**：
   若使用者輸入的是公司名稱（如「台積電」）而非代號，請先使用 `yfmcp.yfinance_search` 或搜索工具確認其對應的台股代號（包含 `.TW` 或 `.TWO` 字尾）。

2. **查閱系統架構與規範**：
   先閱讀 `c:\My\TWFinAgents\docs\ARCHITECTURE.md` 與 `c:\My\TWFinAgents\docs\THOUGHT_PROTOCOL.md` 確認核心規範。

3. **收集與交叉驗證數據**：
   - 針對目標股票獲取報價與技術歷史數據。必須交叉使用 `yfinance` MCP 工具與 `TWStockMCPServer`（或呼叫本地端 python 驗證腳本），互相驗證確認無誤，絕不能憑空捏造。
   - 透過 Web Search 工具爬取新聞與基本面資料，搜尋來源強制限定於：【Yahoo 財經】、【玩股網】、【鉅亨網】、【經濟日報】、【MSN財經】。

4. **啟動 Pipeline 分層分析**：
   快速查閱各代理人目錄（如 `agents/fundamental_analyst`、`agents/technical_analyst` 等）下的 `AGENT.md` 與 `SOUL.md`，並執行：
   - **Tier 1 (廣度分析)**：扮演基本面、技術面、新聞情緒分析師。技術指標（如 RSI/MACD/箱型波浪等）須基於真實取得的價格數據進行 Python 計算。
   - **Tier 2 (深度對抗)**：扮演「多方」與「空方」研究員，對 Tier 1 報告進行至少 2 輪的對抗性激辯。
   - **Tier 3 (風控與決策)**：根據辯論結果，導入風控經理思維判斷風險等級。

5. **儲存記憶與編寫產出報告**：
   - 在各 Agent 分段得出觀點後，請將原始產出（JSON格式，**必須包含 `thoughts` 思考區塊**）儲存至他們各自專屬的 `memory` 目錄下，檔名遵守格式：`session_{股票代號}_{YYYYMMDD}_{HHMMSS}.json`。
   - 將最終決策撰寫為一份專業的 Markdown 投資策略報告，儲存至 `reports/` 目錄，檔名遵守格式：`投資策略報告_{股票代號}_{公司名稱}_{YYYYMMDD}.md`。
   - 🛑 **報告格式鐵律**：最終報告的「最開頭或執行摘要中」，必須強制加入該公司「主要營業項目 / 護城河優勢」的深度說明，並明確給出最終評級 (STRONG_BUY / BUY / HOLD / SELL) 以及進出場（停損/停利）操作價位建議。

6. **MANDATORY Cleanup (強制環境清理)**：
   - 在報告 (MD 與 PDF) 確認產出且使用者收到通知後，必須立即刪除所有本次 session 產生的臨時腳本與中間檔（如 `tmp_*.py`, `tmp_*.json`, `tmp_driver_*.py` 等），嚴禁殘留於工作空間。
