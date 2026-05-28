# 開發任務清單 (WBS) - TWFinAgents V1.3

下面是將 TWFinAgents V1.3 系統架構拆解後的可執行 WBS 任務清單與依賴關係。

```mermaid
graph TD
    T1.1.1[T1.1.1: Models 擴增 Market] --> T1.1.2[T1.1.2: Orchestrator 標的識別]
    T1.1.2 --> T1.2.1[T1.2.1: DataGateway 跨市場路由]
    T1.2.1 --> T4.1.1[T4.1.1: 獲取個股技術指標]
    T4.1.1 --> T4.2.1[T4.2.1: V2 技術過濾集成]
    
    T2.1.1[T2.1.1: FastAPI Server 路由] --> T2.2.1[T2.2.1: 任務佇列限流]
    T2.2.1 --> T2.3.1[T2.3.1: 子進程沙盒啟動]
    
    T3.1.1[T3.1.1: SynthesisEngine 結構化輸出] --> T3.2.1[T3.2.1: ExcelConsolidator 與檔案鎖]
    
    T4.3.1[T4.3.1: 環境依賴配置]
```

---

## 任務清單與驗收標準

### 核心 1: 跨市場動態路由 (Orchestration & Data Routing)

#### T1.1: 標的與市場別識別
- [x] **T1.1.1** [REQ-301]: 擴增 `core/models.py` 支援 Market 屬性
  - **描述**: 修改 `SessionMetadata` 類別，新增 `market` 屬性（選填/預設為 "TW"），用以標記分析標的所屬市場。
  - **狀態**: 已完成 (Verified)
  - **估時**: 2h

- [x] **T1.1.2** [REQ-301]: 實現 `core/orchestrator.py` 市場感知識別邏輯
  - **描述**: 修改 Orchestrator 的 `dispatch` 邏輯。在分析 Ticker 前，自動解析標的名稱：若為純數字或後綴為 `.TW` 則標記 `market="TW"`；若為純英文（如 `AAPL`）則標記 `market="US"`。將此資訊更新至 `SessionMetadata`。
  - **狀態**: 已完成 (Verified)
  - **估時**: 3h

#### T1.2: 資料閘道器 (DataGateway) 重構
- [x] **T1.2.1** [REQ-302]: 實現 `shared/data_gateway.py` 跨市場 API 調用路由
  - **描述**: 重構 `DataGateway` 中獲取歷史價格、財務指標與基本面數據的接口。依據 `SessionMetadata` 傳入的 `market` 進行路由：
    - 若為 `TW`，資料獲取鏈為：`twstock` ➔ `finmind` ➔ `yfinance`；
    - 若為 `US`，資料獲取鏈為：`yfinance` ➔ `finmind`。
  - **狀態**: 已完成 (Verified)
  - **估時**: 6h

---

### 核心 2: Trigger & Sandbox Infrastructure (觸發與沙盒執行)

#### T2.1: FastAPI 伺服器建置
- [x] **T2.1.1** [REQ-303][REQ-309]: 實作 Webhook API 入口 `server.py`
  - **描述**: 新增 `server.py`，使用 FastAPI 框架建立 Web 服務。提供 `POST /webhook/analyze`（接收 `{"ticker": "xxx"}`）與 `GET /webhook/status`。對輸入之 `ticker` 使用正則表達式 `^[A-Za-z0-9\.]+$` 進行防注入驗證。
  - **狀態**: 已完成 (Verified)
  - **估時**: 4h

#### T2.2: 併發佇列與速率控制
- [x] **T2.2.1** [REQ-304]: 實作線程安全任務佇列與消費 Worker
  - **描述**: 在 `server.py` 中引入 `queue.Queue` 與背景消費線程 `threading.Thread`。將接收到的合法分析請求排入佇列，由 Worker 線程順序（串行，併發數 = 1）取出處理。
  - **狀態**: 已完成 (Verified)
  - **估時**: 4h

#### T2.3: 沙盒隔離執行
- [x] **T2.3.1** [REQ-305]: 實作 Subprocess Sandbox 啟動器
  - **描述**: 於 `server.py` 的 Worker 邏輯中，使用 `subprocess.Popen` 調用本機 python 解釋器執行 `main.py {ticker}`。將 `shell` 參數設為 `False`。子進程的 stdout 與 stderr 輸出重定向寫入 `reports/logs/{ticker}_{timestamp}.log`。
  - **狀態**: 已完成 (Verified)
  - **估時**: 5h

---

### 核心 3: Excel Report Aggregation (報表匯總與鎖)

#### T3.1: 決策結構化輸出
- [x] **T3.1.1** [REQ-306]: 實作 `SynthesisEngine` 決策結構化 JSON 輸出
  - **描述**: 在 `SynthesisEngine`（決策合成階層）分析結束時，除了生成 Markdown 報告外，需將 TP（停利）、SL（停損）、投資建議（評等）與分析時間，格式化輸出為一個結構化 JSON 檔案（儲存於暫存區或回傳給 Orchestrator）。
  - **狀態**: 已完成 (Verified)
  - **估時**: 4h

#### T3.2: ExcelConsolidator 與鎖機制
- [x] **T3.2.1** [REQ-307][REQ-308][REQ-311]: 實作 `shared/excel_consolidator.py`
  - **描述**: 新增 `shared/excel_consolidator.py`。使用 `openpyxl` 讀寫 `reports/投資策略報告清點彙整.xlsx`。寫入時利用 `filelock` 機制鎖定該檔案。實作更新策略：若該標的今日已有紀錄則覆寫；非今日紀錄或新標的則新增一行。
  - **狀態**: 已完成 (Verified)
  - **估時**: 6h

---

### 核心 4: V2 Advanced Technical Filtering (V2 技術指標二次篩選)

#### T4.1: 技術指標獲取擴充
- [x] **T4.1.1** [REQ-313]: 擴增技術分析數據獲取接口
  - **描述**: 於 `DataGateway` 中實作或擴充獲取指定 Ticker 過去 20 日/60 日 MA 均線與 RSI 指標的接口，以供 V2 掃描流程呼叫。
  - **狀態**: 已完成 (Verified)
  - **估時**: 4h

#### T4.2: V2 工作流技術過濾集成
- [x] **T4.2.1** [REQ-314]: 於 `main_v2.py` 整合二次過濾篩選器
  - **描述**: 修改 V2 市場掃描工作流（`main_v2.py`）。在 `SectorAnalyst` 找出板塊熱門個股後，對每個候選個股呼叫技術過濾器（判斷是否 MA5 > MA20 多頭排列，且 RSI 指標大於 50 具備動能）。僅保留通過篩選之個股寫入最終的 `發現潛力股_{YYYYMMDD}.md` 報告。
  - **狀態**: 已完成 (Verified)
  - **估時**: 5h

#### T4.3: 環境依賴配置
- [x] **T4.3.1** [REQ-303]: 更新 `requirements.txt` 環境套件清單
  - **描述**: 在 `requirements.txt` 中新增 `fastapi`, `uvicorn`, `filelock`, `openpyxl` 及其他必要套件與版本號，確保部署環境乾淨無誤。
  - **狀態**: 已完成 (Verified)
  - **估時**: 2h
