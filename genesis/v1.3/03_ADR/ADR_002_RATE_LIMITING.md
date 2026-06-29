# ADR-002: FinMind 頻率限制 (Rate Limiting) 策略

## 狀態
Accepted

## 背景
FinMind 註冊會員的限制為 **600次/小時**，是目前系統中所使用的外部數據源中，唯一具有明確 Token 額度與頻率限制的 API 工具。其他工具（如 `yfinance`, `twstock`）本質上是透過公開網頁解析或無 Token 接口獲取數據，並無官方說明的註冊額度限制（但仍需避免過度頻繁請求觸發 IP 防爬蟲封鎖）。
在執行「市場掃描」時，若直接掃描 1700+ 支台股的細節數據，會瞬間觸發 FinMind 的 429 Too Many Requests 並導致帳號被暫時鎖定。

## 决策
基於 SQLite 本地儲存與 DataGateway 封裝，實作「以 FinMind 為核心的主動限流與節流」以及「策略層快取備援」機制：
1. **全域 SQLite 計數**: 於 `shared/storage.py` 的 `rate_limit_logs` 資料表上記錄所有外部 API 呼叫，並提供 `get_request_count` 方法查詢指定時間範圍內的累積請求次數，藉此實現跨進程、持久化的計數追蹤。
2. **DataGateway 限流控制**: 統一透過 `shared/data_gateway.py` 進行資料存取。在發送請求前，呼叫 `_check_rate_limit` 方法。針對唯一有嚴格限制的 **FinMind API** 實施硬性限流（過去 60 秒的請求數已達上限時，系統會主動執行 `time.sleep` 節流等待，避免觸發 429 錯誤）；對於其他無 Token 限制的工具（如 `yfinance`, `twstock`），限流僅作為避免 IP 被封鎖的軟性保護。
3. **策略層 SQLite 快取 (Caching)**: 針對高頻率的廣域掃描任務（如 V2 轉機股選股），於 `strategies/turnaround_strategy.py` 中引入 `finmind_cache.db` 快取庫（24 小時有效），避免重複抓取相同個股的歷史財務數據，從根本上降低 API 配額的損耗。
4. **異常備援 (Fallback)**: 當偵測到 HTTP 429 限制或 API 配額用盡時，自動降級並載入預置的高品質備援清單，確保掃描流水線永不中斷。

## 權衡點
- **正面**: 
  - 系統具備高韌性，不會因重複請求或短時間高頻存取而觸發 429 封鎖。
  - 狀態持久化：利用 SQLite `storage.db` 儲存請求日誌，即使進程重啟，限流計數依然精確，不易漏算。
  - 快取機制大幅減少不必要的 API 消耗。
- **負面**: 
  - 增加了資料庫並發讀寫的機率（已透過 SQLite WAL 模式與 filelock 防禦）。
  - 對於無快取的新標的大規模掃描，受限流影響，整體掃描時程會拉長。

## 後果
- 使用者需要被告知「掃描任務可能在背景因節流等待而運行較長時間」。
- 頻率上限（LIMITS）與快取時間需可透過 `config.json` 或代碼設定，以應對未來 API 方案升級。
