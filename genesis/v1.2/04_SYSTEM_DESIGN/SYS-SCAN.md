# 系統設計文檔：市場掃描系統 (SYS-SCAN) - v2.1

## 1. 概覽 (Overview)
`SYS-SCAN` 是 TWFinAgent v2 的「發現引擎」。它負責從台灣上市櫃約 1,800 支個股中，根據預定義的 `StrategyPlugins` 篩選出具備投資價值的候選名單。本系統深度依賴 `SYS-DATA` 的記憶回想功能，實現基於歷史洞察的「演化式篩選」。

## 2. 目標與非目標 (Goals & Non-Goals)
### 目標
- **插件化策略引擎**: 支援 `Turnaround` (轉機)、`Momentum` (動能) 等多種策略動態加載 [ADR-003]。
- **記憶驅動評分**: 篩選過程中主動回想 `insight_memory`，對歷史表現優異或有重要產業標籤的個股進行加權。
- **高效能全市場處理**: 支援異步分組請求，確保掃描延遲在可接受範圍。
- **產業反饋閉環**: 將掃描發現的集體性異常反饋給 `IndustryResearcher` [REQ-203]。

### 非目標
- 不負責執行具體的買賣單。
- 不提供即時的技術指標監控。

## 3. 系統架構 (Architecture)

### 3.1 核心流程：記憶增強掃描 (Memory-Augmented Scanning)
```mermaid
sequenceDiagram
    participant SA as StrategyAnalyst
    participant ST as StrategyPlugin
    participant DG as DataGateway
    participant IM as InsightMemory (SQLite)

    SA->>ST: 初始化策略 (e.g., Turnaround)
    SA->>DG: 獲取全市場基礎指標 (Batching)
    DG-->>SA: 結構化財務矩陣
    
    loop 每一支候選個股
        SA->>IM: 檢索該個股的歷史洞察 (Recall)
        IM-->>SA: 歷史標籤 (e.g., "AI供貨商", "法說會利多")
        SA->>ST: 執行量化篩選 + 記憶加權
        ST-->>SA: 加權評分 (Confidence Score)
    end
    
    SA->>SA: 排序並生成 CandidateList
    SA-->>User: 掃描報告
```

## 4. 接口設計 (Interface Design)

### 4.1 策略插件接口 (Strategy API)
```python
class BaseStrategy(ABC):
    @abstractmethod
    def calculate_score(self, metrics: dict, insights: List[dict]) -> float:
        """
        輸入：標準化指標 + 歷史洞察記憶
        輸出：0.0 ~ 1.0 的推薦分數
        """
        pass
```

### 4.2 掃描結果載荷
```json
{
  "symbol": "2330",
  "name": "台積電",
  "score": 0.85,
  "triggers": ["FCF轉正", "產業地位：龍頭"],
  "historical_context": "2024-Q1 曾被標記為先進製程受益者",
  "action": "DEEP_RESEARCH_REQUIRED"
}
```

## 5. 技術選型 (Technology Stack)
- **Engine**: `StrategyAnalyst` (基於 LangGraph 或自定義狀態機)。
- **Computation**: `Pandas` 用於矩陣運算，`NumPy` 用於向量化評分。
- **Concurrency**: `asyncio` 用於非阻塞式數據獲取。

## 6. Trade-offs & Alternatives
- **過濾順序：量化優先 vs. 記憶優先**
    - *Decision*: 量化優先。
    - *Reason*: 全市場 1800 支股票全部執行記憶檢索開銷太大。先透過量化指標過濾至 ~100 支，再針對這 100 支進行 `insight_memory` 深度回想。
- **策略定義：JSON vs. Python Class**
    - *Decision*: Python Class。
    - *Reason*: 財務邏輯（如扣除一次性損益）在代碼中表達比 JSON 更有彈性且易於單元測試。

## 7. 安全性與性能 (Security & Performance)
- **限流保護**: 每個掃描批次間隔由 `SYS-DATA` 的 `RateLimiter` 強制控制，防止 API 被封禁。
- **緩存策略**: 掃描過程中使用 `metrics_cache`，同一天內不再重複請求相同數據。

## 8. 測試策略 (Testing Strategy)
- **回測驗證 (Sanity Check)**：使用去年的數據，驗證系統是否能成功掃描出當時的黑馬股。
- **壓力測試**：模擬全市場數據獲取失敗時的優雅降級邏輯。

---
*由 Antigravity System Designer 生成 (v2.1)*
