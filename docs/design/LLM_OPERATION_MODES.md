# TWFinAgents — LLM 運作模式說明文件
# API / Native / 混合架構 (API-LLM-Native Architecture)

> **文件位置**: `docs/design/LLM_OPERATION_MODES.md`
> **最後更新**: 2026-05-10
> **關聯程式**: `shared/llm_provider.py`、`config.json`

---

## 1. 設計動機

TWFinAgents 必須同時支援兩種截然不同的執行環境：

| 情境 | 說明 |
|---|---|
| **開發者本地執行 (Toolkit Mode)** | 直接以 `python main.py {ticker}` 從命令列運行，需要一個真實的 LLM API 端點才能產生分析內容。 |
| **Antigravity Skill 互動 (Skill Mode)** | 透過 `@tw-fin-analyzing` 觸發，宿主 AI (Antigravity/Gemini) 本身就是推理引擎，Python 腳本只需產生 Prompt 並等待宿主接手。 |

為了讓同一套 Python 程式碼在兩個環境中**無縫切換、零修改**，系統設計了 `LLMProvider` 作為統一的推理抽象層。

---

## 2. 三種運作模式

### 2.1 Native 模式（Skill Mode）

**觸發條件**：環境變數 `ANTIGRAVITY_ENV=true`

**運作原理**：
Agent 的 `run()` 方法在合成好 Prompt 之後，**不發出任何網路請求**。取而代之，`LLMProvider` 將完整的 Prompt 與 System Instruction 封裝成一個 JSON 標籤字串輸出：

```
[[NATIVE_LLM_REQUEST: {"agent": "FundamentalAnalyst", "intent": "reasoning", "context": {"system": "...", "prompt": "..."}}]]
```

這個標籤被 **Antigravity 宿主 AI** 捕捉後，直接以自身的推理能力執行分析，並將結果以對話形式回傳給用戶。

**適用場景**：
- 用戶在 Antigravity 環境中呼叫 `@tw-fin-analyzing`
- 不需要額外的 API Key 或本地 LLM 服務
- 推理品質完全由宿主 AI (Gemini) 保證

---

### 2.2 API 模式（Toolkit Mode）

**觸發條件**：環境變數 `ANTIGRAVITY_ENV=false`，或 `config.json` 中 `"llm_mode": "api"`

**運作原理**：
`LLMProvider` 對 `config.json` 中指定的 API 端點發出標準 OpenAI 相容格式的 HTTP 請求：

```python
POST {base_url}/chat/completions
{
    "model": "llama3",
    "messages": [
        {"role": "system", "content": "<system_instruction>"},
        {"role": "user",   "content": "<prompt>"}
    ],
    "temperature": 0.1
}
```

**相容的後端服務**（可透過 `config.json` 的 `api_settings` 切換）：
- **Ollama**（本地，如 `llama3`, `qwen2.5`）
- **LM Studio**（本地圖形介面）
- **OpenAI API**（雲端）
- **Google Gemini（OpenAI 相容端點）**

**適用場景**：
- 本地開發與測試
- CI/CD 自動化批量分析
- 需要完全掌控推理引擎版本的場合

---

### 2.3 混合模式（Hybrid / Fallback）

**觸發條件**：API 模式執行時發生任何 `Exception`（網路逾時、模型不可用等）

**運作原理**：
這是系統的**自動保底機制**。當 API 呼叫失敗時，`LLMProvider` **自動降級（Fallback）** 至 Native 模式，輸出 `[[NATIVE_LLM_REQUEST]]` 標籤，確保流程不會因為 API 異常而中斷。

```python
except Exception as e:
    logging.error(f"API call failed: {e}")
    # Fallback to Native for resilience
    return self._get_native_completion(prompt, system_instruction)
```

**這意味著**：無論在任何環境下，只要宿主 AI 存在（如 Antigravity），系統就永遠有兜底的推理能力，不會因為 API Key 失效或本地服務掛掉而完全癱瘓。

---

## 3. 模式決策流程圖

```mermaid
flowchart TD
    Start([Agent 呼叫 get_completion]) --> CheckEnv{讀取環境變數\nANTIGRAVITY_ENV}

    CheckEnv -- "= true" --> Native[🟢 Native 模式\n輸出 NATIVE_LLM_REQUEST 標籤\n宿主 AI 接手推理]
    CheckEnv -- "= false" --> API[🔵 API 模式\n發送 HTTP 請求至本地/雲端 LLM]
    CheckEnv -- "未設定" --> ReadConfig{讀取 config.json\nllm_mode}

    ReadConfig -- "native" --> Native
    ReadConfig -- "api" --> API

    API --> APIResult{API 呼叫成功?}
    APIResult -- "✅ 成功" --> Return([回傳 LLM 分析文字])
    APIResult -- "❌ 失敗/逾時" --> Fallback[🟡 混合 Fallback\n自動切換至 Native 模式]
    Fallback --> Native
    Native --> Return
```

---

## 4. 環境變數與設定參數

### 4.1 環境變數（最高優先級）

| 變數名稱 | 值 | 效果 |
|---|---|---|
| `ANTIGRAVITY_ENV` | `true` | 強制 Native 模式（Skill 環境） |
| `ANTIGRAVITY_ENV` | `false` | 強制 API 模式（Toolkit 環境） |
| `ANTIGRAVITY_ENV` | 未設定 | 讀取 `config.json` 決定 |

### 4.2 config.json 設定（次要優先級）

```json
{
  "llm_mode": "api",
  "_comment_api_settings": "目前未啟用，api_settings 保留供日後 API 模式使用",
  "api_settings": {
    "provider": "openai_compatible",
    "base_url": "http://localhost:11434/v1",
    "model": "llama3",
    "api_key": "ollama"
  }
}
```

> ⚠️ **注意**：`api_settings` 目前標記為未啟用狀態。API 模式在實際使用前，需先確認本地 LLM 服務（如 Ollama）已啟動，或填入有效的雲端 API Key。

---

## 5. Agent 側的使用方式

每個 Agent 的 `agent.py` 透過 `BaseAgent` 自動獲得 `self.llm` 實例，無需自行管理模式切換：

```python
class FundamentalAnalyst(BaseAgent):
    def run(self, session):
        # 1. 合成 Prompt（加載 Soul/Identity/Prompt.md）
        full_prompt = f"""
        {self.soul}
        {self.identity}
        {prompt_template}
        """
        
        # 2. 呼叫 LLM（自動處理 API/Native 模式切換）
        report_text = self.llm.get_completion(
            prompt=full_prompt,
            system_instruction="你是一位專業的台股基本面分析師..."
        )
        
        # 3. 解析結果（不需要關心推理是由哪個引擎執行的）
        ...
```

`BaseAgent.__init__()` 中的初始化：

```python
from shared.llm_provider import get_llm

class BaseAgent:
    def __init__(self, agent_name, agents_dir=None):
        self.agent_name = agent_name
        self.llm = get_llm(agent_name)  # 自動偵測模式
```

---

## 6. 各模式的輸出格式對比

### Native 模式輸出
```
[[NATIVE_LLM_REQUEST: {
  "agent": "FundamentalAnalyst",
  "intent": "reasoning",
  "context": {
    "system": "你是一位專業的台股基本面分析師...",
    "prompt": "...完整分析 Prompt..."
  }
}]]
```
> 宿主 AI 讀取此標籤後，以自身能力執行推理並直接回應。

### API 模式輸出
直接回傳 LLM 的原始文字，例如：
```
## 基本面分析報告 - 2330 台積電

### 盈利能力分析
台積電 2025 Q1 EPS 達 13.94 元，YoY 成長 54%...
（500 字以上的實質分析內容）

[[SUMMARY]]
台積電憑藉 N3/N2 製程技術優勢...（200 字精簡摘要）
```

---

## 7. 安全注意事項

1. **API Key 保護**：禁止將任何 API Key 寫入程式碼或 `config.json`（後者會進入 Git）。所有金鑰應透過環境變數（`.env` 檔案，已列入 `.gitignore`）傳入。
2. **本地推理隱私**：使用 Ollama 等本地模型時，股票分析數據完全不離開本機。
3. **Fallback 透明度**：API 失敗觸發 Fallback 時，系統會在 log 中記錄 `ERROR`，確保開發者可追蹤異常原因。
