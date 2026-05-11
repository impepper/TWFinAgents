# ADR-001: 統一數據網關 (DataGateway) 模式

## 狀態
Accepted

## 背景
隨著 FinMind 的引入，系統現在擁有三個主要的數據來源：
1. **FinMind**: 深度財務數據、還原股價（主要）。
2. **twstock**: 即時報價、基本交易量（備援）。
3. **yfmcp**: 宏觀經濟、跨市場對比（補充）。

如果讓各個 Agent（如 FundamentalAnalyst, StrategyAnalyst）直接調用底層工具，會導致：
- 認證邏輯碎片化。
- 財務指標計算公式不一致（如 ROE 的計算方式）。
- 難以實作跨源備援機制。

## 决策
建立 `shared/data_gateway.py` 作為唯一的數據訪問入口。Agent 僅向網關請求「標準化財務對象 (FinancialMetrics)」，而不必關心數據是來自哪個 API。

## 權衡點
- **正面**: 分析邏輯與數據獲取邏輯解耦；易於實作緩存與頻率限制；保證全系統指標一致性。
- **負面**: 增加了一層抽象，開發初期工作量較大；若網關接口設計不當，可能成為效能瓶頸。

## 後果
- Agent 代碼將變得更簡潔，僅專注於推理。
- 修改數據源（如 FinMind API 升級）時，只需改動網關。
- 需要定義嚴格的 `FinancialMetrics` Pydantic 模型。
