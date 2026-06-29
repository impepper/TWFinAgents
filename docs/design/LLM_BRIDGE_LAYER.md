# 技術設計文檔 (Technical Design Document) - LLM 橋接層 (T4.2)

## 1. 背景與動機 (Context)
TWFinAgents 需要從「靜態模擬內容」轉向「動態智能推理」。為了支援開發者在本地使用 (Toolkit) 以及在 Antigravity 環境中使用 (Skill)，我們需要一個能夠根據運行環境自動切換推理引擎的抽象層。

## 2. 系統架構 (Architecture)

### 2.1 雙軌模式定義 (Dual-Mode Definition)
- **Toolkit Mode (API 驅動)**: 
    - 適用場景：本地 CLI 執行、自動化排程。
    - 推理引擎：Google Gemini 1.5 系列 API。
    - 依賴：`GEMINI_API_KEY` 環境變數。
- **Skill Mode (原生委派)**:
    - 適用場景：Antigravity (@tw-fin-analyzing) 互動環境。
    - 推理引擎：Antigravity Native LLM (Gemini 3 Flash)。
    - 協議：產出 `[[NATIVE_LLM_REQUEST]]` 標籤，由宿主 AI 接手推理。

### 2.2 類別圖 (Class Diagram)
```mermaid
classDiagram
    class BaseAgent {
        +LLMProvider llm
        +run(session)
    }
    class LLMProvider {
        +get_completion(prompt, system)
        -_api_call(prompt, system)
        -_native_delegate(prompt, system)
    }
    class GeminiAPIHandler {
        +call_api()
    }
    LLMProvider --> GeminiAPIHandler : Toolkit Mode
    BaseAgent --> LLMProvider : Composition
```

## 3. 推理協議設計 (Reasoning Protocol)

### 3.1 Prompt 注入機制
每個 Agent 將加載其目錄下的 `Soul.md` (人格)、`Identity.md` (職責) 與 `Prompt.md` (SOP)，動態合成 System Instruction。

### 3.2 Skill 模式下的「人機協同」
當 `TWFIN_LLM_MODE=native` 時：
1. Agent 在 Python 環境中生成完整的分析 Prompt。
2. `LLMProvider` 將其封裝為 JSON 字符串並加上 `[[NATIVE_LLM_REQUEST]]` 標記。
3. Python 腳本輸出該標記。
4. **Antigravity (宿主)** 捕捉此輸出，執行推理，並將結果回填至報告中或直接進行語音/文字導讀。

## 4. 數據流 (Data Flow)
1. **Input**: `AnalysisSession` (包含所有採集到的 Fact)。
2. **Step**: 呼叫 `self.llm.get_completion()`。
3. **Trace**: 存儲 Prompt/Response 至 `tracing/{session_id}/{agent}_llm.json`。
4. **Output**: 結構化 Markdown 內容填入 `AnalystOutput`。

## 5. 安全與成本控制 (Security & Cost)
- **API Key 保護**: 嚴禁將 API Key 寫死在代碼中，統一由環境變數讀取。
- **Token 限制**: 在 `config.json` 中設定 `max_output_tokens`，防止異常循環消耗額度。
- **隱私**: 所有的分析數據保留在本地 `memory/` 與 `reports/` 目錄，不進行額外的雲端存儲（API 調用除外）。

## 6. 當前狀態 (Current Status)
- [x] 實作 `LLMProvider` 與雙軌分流邏輯 (T4.2)。
- [x] 全面重構全體 Agent (Fundamental, Technical, Sentiment, Industry, Debate, Synthesis) 接入真實推理。
- [x] 驗證在 `Toolkit Mode` (API) 與 `Skill Mode` (Native) 下的運作穩定性。
- [x] 完成 Trace 系統與 Prompt 追蹤機制的整合。

## 7. 後續演進 (Future Evolution)
1. **安全性優化**: 在 `LLMProvider` 中加入基礎的速率限制與 Token 消耗統計。
2. **記憶增強**: 讓 Agent 在推理時能更智能地檢索 `memory/` 中的長期歷史數據。
3. **多模型支持**: 預留接入 OpenCode 或其他開源模型 (GGUF) 的接口。
