# 架构决策记录 (ADR) - 001: Webhook 伺服器與進程隔離選型

## 状态 (Status)
已接受 (Accepted) - 2026-05-19

## 上下文 (Context)
TWFinAgents V3 版本需要引入一個常駐的 Webhook API 來接收外部的股票分析觸發請求。然而，原有的分析邏輯 (V1) 是專為短生命週期的 CLI 工具 (`main.py`) 所設計，Agent 在運行過程中會累積大量狀態。若直接將 CLI 邏輯載入到常駐伺服器的記憶體中，將引發嚴重的記憶體洩漏與狀態交叉污染。
同時，V3 需要整合 Excel 報表匯總功能，並解決多進程寫入同一個 Excel 檔案時的鎖死問題。

## 决策 (Decision)

1. **Webhook 框架：FastAPI**
   - **原因**：FastAPI 提供高效的非同步 (Async) 支援，且內建自動化 OpenAPI 文件生成，適合對外提供簡潔的 Webhook 接口。
2. **進程隔離機制：Antigravity Agent CLI 沙盒執行**
   - **原因**：為了保證 V1 分析流程的「絕對乾淨」，Webhook 伺服器在接收到請求後，不直接在當前 Python 進程執行邏輯，而是使用 `subprocess` 拉起獨立的 Antigravity 代理進程 (例如執行 `antigravity --task "@tw-fin-agents <ticker>"`)。這不僅確保每次分析結束後作業系統會自動回收記憶體與狀態，也讓執行樣貌與使用者手動輸入指令無異。
3. **Excel 寫入與並發控制：`openpyxl` + `filelock`**
   - **原因**：`openpyxl` 是處理 `.xlsx` 最穩定且無額外依賴的純 Python 庫。為了防止多個 `subprocess` 幾乎同時寫入 Excel 造成檔案損壞，我們引入 `filelock` 套件。在任何進程嘗試寫入前，必須獲取獨佔鎖 (Exclusive Lock)。
4. **依賴管理：`requirements.txt`**
   - **原因**：隨著引入 `FastAPI`, `uvicorn`, `openpyxl`, `filelock` 等外部庫，專案必須建立 `requirements.txt` 以鎖定版本，防止未來套件漂移。

## 后果 (Consequences)
- **正面影響**：
  - Agent 邏輯保持原樣，不需為了適應常駐服務而大量重構重置狀態的方法。
  - Webhook 伺服器本身極度輕量，不易崩潰。
  - Excel 報表寫入具備 ACID 特性，無並發損毀風險。
- **負面影響 (Trade-offs)**：
  - 每個分析請求會開啟一個新的 OS Process，啟動成本略高於 Thread 或 Async Task，但在金融分析場景 (數分鐘/次) 中此開銷可忽略不計。
  - 需要在系統部署時額外安裝新的第三方依賴套件。
