# OpenClawAgents — 台股多智能體量化交易分析系統

[![OpenClaw](https://img.shields.io/badge/框架-OpenClaw-blue)]()
[![Python](https://img.shields.io/badge/語言-Python_3.11+-green)]()
[![License](https://img.shields.io/badge/授權-MIT-yellow)]()

基於 **OpenClaw** 框架、**TradingAgents-CN** 架構理念，與台灣股市專屬數據套件 **twstock** 深度整合的多智能體（Multi-Agent）量化投資研究系統。

---

## 一、OpenClaw 三層物理隔離架構

OpenClaw 中每個 Agent 都是一個**物理隔離的獨立虛拟工作者**，隔離分三層，由檔案系統天然保證——不需依賴提示詞工程維持隔離。

### 1.1 目錄對應關係

```
~/.openclaw/
│
├── agents/<agentId>/              ← 身份層 + 狀態層
│   ├── agent/
│   │   ├── auth-profiles.json    # API 金鑰設定（用哪組 Key）
│   │   └── models.json           # 模型選擇（深度思考 vs 快速推理）
│   └── sessions/
│       ├── <session-id>.jsonl    # 獨立對話記錄（不跨 Agent 共享）
│       └── sessions.json         # 會話索引
│
└── workspace-<agentId>/           ← 工作區層（每 Agent 各自獨立辦公室）
    ├── SOUL.md                   # 人格定義（是誰）
    ├── AGENTS.md                 # 行為規則（做什麼）
    ├── USER.md                   # 用戶畫像（服務誰）
    ├── PROMPT.md                 # 提示詞模板（怎麼說）
    ├── IDENTITY.md               # 身份定義（對外名片）
    └── memory/                   # 持久化記憶存儲
```

| 層級 | 目錄 | 用途 | 類比 |
|------|------|------|------|
| **身份層** | `agents/<id>/agent/` | 用哪個模型、哪把 API Key | 工牌 |
| **狀態層** | `agents/<id>/sessions/` | 獨立的對話記錄與路由狀態 | 工作日誌 |
| **工作區** | `workspace-<id>/` | 獨立的人格、規則、記憶 | 獨立辦公室 |

> **重要**：基本面分析師**看不到**技術分析師的記憶；看漲研究員的工作區與風控管理員**完全物理分離**。Agent 間資訊傳遞**只能透過結構化記憶（Durable Memory）主動讀寫**，不會自動洩漏。

---

### 1.2 本系統各 Agent 的目錄對應表

| Agent 名稱 | agentId | 身份層模型配置 | 工作區路徑 |
|-----------|---------|--------------|-----------|
| Orchestrator 協調員 | `orchestrator` | Gemini 2.0 Flash（快速決策） | `workspace-orchestrator/` |
| Fundamental Analyst 基本面分析師 | `fundamental-analyst` | Claude 3.5 Sonnet（深度推理） | `workspace-fundamental-analyst/` |
| Technical Analyst 技術分析師 | `technical-analyst` | Gemini 2.0 Flash + code_interpreter | `workspace-technical-analyst/` |
| News Sentiment Analyst 情緒分析師 | `news-sentiment-analyst` | Gemini 2.0 Flash（快速掃描） | `workspace-news-sentiment-analyst/` |
| Bullish Researcher 看漲研究員 | `bullish-researcher` | o3-pro / Claude 3.5 Sonnet（高推理） | `workspace-bullish-researcher/` |
| Bearish Researcher 看跌研究員 | `bearish-researcher` | o3-pro / Claude 3.5 Sonnet（高推理） | `workspace-bearish-researcher/` |
| Trader 交易員 | `trader` | Claude 3.5 Sonnet | `workspace-trader/` |
| Risk Manager 風控管理員 | `risk-manager` | GPT-4o（規則確認最穩定） | `workspace-risk-manager/` |

---

### 1.3 每個工作區的文件清單（以基本面分析師為例）

```
~/.openclaw/workspace-fundamental-analyst/
├── SOUL.md        # 人格：CFA 資格的嚴謹分析師，數字先行
├── AGENTS.md      # 規則：工具權限、分析 SOP、台股財報規範
├── USER.md        # 用戶畫像：誰在使用這個 Agent（基金經理）
├── PROMPT.md      # 提示詞模板：觸發語句與輸出格式範本
├── IDENTITY.md    # 身份名片：對外展示用的角色介紹
└── memory/
    ├── 2330_fundamental_20260412.md
    ├── 2317_fundamental_20260411.md
    └── ...
```

**本倉庫中對應的來源文件**（部署時複製至上述目錄）：

```
c:\My\OpenclawAgents\
└── agents\fundamental_analyst\
    ├── SOUL.md    → workspace-fundamental-analyst/SOUL.md
    └── AGENT.md   → workspace-fundamental-analyst/AGENTS.md
```

---

## 二、系統整體架構

### 2.1 決策三層架構

```
┌─────────────────────────────────────────────────────────────────┐
│  Tier 1 — 分析師團隊（並行執行，物理工作區完全隔離）             │
│  ┌──────────────────┐ ┌──────────────┐ ┌───────────────────┐   │
│  │ Fundamental      │ │ Technical    │ │ News & Sentiment  │   │
│  │ Analyst          │ │ Analyst      │ │ Analyst           │   │
│  │ ROE/EPS/估值      │ │ 均線/RSI/箱型│ │ PTT/NLP/供應鏈    │   │
│  └────────┬─────────┘ └──────┬───────┘ └────────┬──────────┘   │
└───────────┼──────────────────┼──────────────────┼──────────────┘
            └──────────────────┼──────────────────┘
                           memory_write
                               ↓
┌─────────────────────────────────────────────────────────────────┐
│  Tier 2 — 研究員團隊（對抗性辯論，A2A 結構化訊息交換）          │
│  ┌──────────────────────┐  A2A  ┌──────────────────────────┐   │
│  │ Bullish Researcher   │◄─────►│ Bearish Researcher       │   │
│  │ 多頭論點捍衛者         │ 辯論  │ 魔鬼代言人/財報紅旗          │   │
│  │ 最多 3 輪             │       │ 最多 3 輪                 │   │
│  └──────────────────────┘       └──────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                            memory_write
                                ↓
┌─────────────────────────────────────────────────────────────────┐
│  Tier 3 — 管理層（最終決策）                                    │
│  ┌───────────────────┐  TradeProposal  ┌──────────────────────┐│
│  │ Trader            │ ────────────── ►│ Risk Manager         ││
│  │ 資金配置/時段決策   │                 │ 四道硬邊界驗證         ││
│  └───────────────────┘                 └──────────┬───────────┘│
└──────────────────────────────────────────────────┼─────────────┘
                                                    ↓
                                           APPROVED / REJECTED
                                                    ↓
                                         Telegram 二次確認 → 執行
```

### 2.2 本倉庫完整檔案結構

```
c:\My\OpenclawAgents\
├── README.md                        # ← 本文件
├── DECISION_FLOW.md                 # 完整 Mermaid 流程圖 + 時間軸
│
├── shared/                          # 跨 Agent 共享 Python 模組
│   ├── __init__.py
│   ├── data_models.py               # 6 種標準資料模型（FundamentalReport 等）
│   ├── protocol.py                  # AgentMessage + MessageBus 通訊協定
│   └── state.py                     # PortfolioState（含 T+2 交割追蹤）
│
├── mcp_server/                      # twstock MCP 中介服務
│   └── twstock_mcp_server.py        # FastAPI + Token Bucket 限流
│
├── orchestrator/                    # 協調員（Tier 0）
│   ├── SOUL.md                      # → workspace-orchestrator/SOUL.md
│   └── AGENT.md                     # → workspace-orchestrator/AGENTS.md
│
└── agents/                          # 七大核心 Agent
    ├── fundamental_analyst/         # Tier 1
    │   ├── SOUL.md
    │   └── AGENT.md
    ├── technical_analyst/           # Tier 1
    │   ├── SOUL.md
    │   └── AGENT.md
    ├── news_sentiment_analyst/      # Tier 1
    │   ├── SOUL.md
    │   └── AGENT.md
    ├── bullish_researcher/          # Tier 2
    │   ├── SOUL.md
    │   └── AGENT.md
    ├── bearish_researcher/          # Tier 2
    │   ├── SOUL.md
    │   └── AGENT.md
    ├── trader/                      # Tier 3
    │   ├── SOUL.md
    │   └── AGENT.md
    └── risk_manager/                # Tier 3（最後防線）
        ├── SOUL.md
        └── AGENT.md
```

---

## 三、詳細安裝步驟
## 三、Docker 沙盒環境與安全隔離 (WSL2)

### 3.1 為什麼需要 Docker 沙盒？
本系統的「技術分析師」與「基本面分析師」會使用 `code_interpreter` 執行 Python 腳本（計算指標、處理數據）。為了防止外部生成的程式碼存取主機敏感檔案或造成系統不穩定，**必須將其隔離在 Docker 容器內執行**。

### 3.2 WSL2 環境安裝流程

1. **安裝 Docker Desktop for Windows**:
   - 下載並安裝 [Docker Desktop](https://www.docker.com/products/docker-desktop/)。
   - 在 Settings > General 中勾選 **"Use the WSL 2 based engine"**。
   - 在 Settings > Resources > WSL Integration 中勾選您的 WSL 發行版（如 `Ubuntu`）。

2. **驗證 WSL2 存取**:
   在您的 WSL2 終端機執行：
   ```bash
   docker ps
   # 應顯示容器列表或空列表，而非 Command not found
   ```

3. **拉取基礎映像檔**:
   OpenClaw 預設使用輕量化映像檔執行 Python 腳本：
   ```bash
   docker pull python:3.11-slim
   ```

4. **(選配) GPU 加速**:
   若需使用本地 LLM 或加速矩陣運算，請安裝 [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)。

---

## 四、Redis 環境與全域限流 (WSL2)

### 4.1 為什麼需要 Redis？
當多個 Agent（如基本面與技術分析師）同時發起數據請求時，本地 Token Bucket 可能無法精準跨進程同步剩餘配額。Redis 作為全域狀態層，負責：
- **分散式鎖 (Distributed Lock)**：確保同時間只有一個 Agent 寫入同一份記憶體檔案。
- **全域速率限制 (Global Rate Limiting)**：精準控制對 TWSE 的訪問頻率。

### 4.2 安裝流程

#### 方案 A：WSL2 原生安裝 (推薦)
1. 在 WSL2 終端執行：
   ```bash
   sudo apt update
   sudo apt install redis-server
   ```
2. 啟動服務：
   ```bash
   sudo service redis-server start
   ```
3. 驗證：
   ```bash
   redis-cli ping
   # 應回傳 PONG
   ```

#### 方案 B：Docker 容器化部署
如果你偏好使用 Docker，執行：
```bash
docker run --name redis-openclaw -p 6379:6379 -d redis:7-alpine
```

---

## 五、詳細安裝步驟 (WSL2)

### 前置需求

| 軟體 | 版本要求 | 說明 |
|------|---------|------|
| Python | ≥ 3.11 | 分析腳本與 MCP Server |
| Node.js | ≥ 24 | OpenClaw 執行環境 |
| Docker Desktop | 最新版 | **[必須]** 程式碼執行沙盒（WSL2 Backend） |
| Redis | ≥ 7.0 | **[建議]** 多 Agent 並發限流與狀態共享 |
| WSL2 | Ubuntu 22.04+ | 推薦的執行環境 |
| OpenClaw | 最新版 | 主框架 |

### Step 1 — 安裝 Python 核心依賴

```bash
pip install twstock yfinance pandas numpy fastapi uvicorn httpx
```

**套件說明**：

| 套件 | 用途 |
|------|------|
| `twstock` | 台股 TWSE/TPEX 歷史數據與即時報價 |
| `yfinance` | 補充基本面數據、ADR 夜盤報價 |
| `pandas`, `numpy` | 技術指標計算（RSI、MACD、箱型理論等） |
| `fastapi`, `uvicorn` | 建立 MCP twstock Server |
| `httpx` | MCP Server 的非同步 HTTP 客戶端 |

### Step 2 — 啟動 twstock MCP Server

MCP Server 是所有 Agent 存取台股數據的**統一入口**，內建 Token Bucket 限流保護，防止觸發 TWSE 反爬蟲機制。

```bash
cd c:\My\OpenclawAgents\mcp_server
# 若有安裝 Redis，MCP Server 會自動偵測並調用
python twstock_mcp_server.py --use-redis
```

**預期輸出**：
```
🚀 啟動 mcp-twstock-server (Port 8765)
   Token Bucket: capacity=10, refill_rate=2/s
   OpenClaw MCP setting:
   openclaw mcp add "twstock" http://localhost:8765
INFO:     Uvicorn running on http://0.0.0.0:8765
```

**健康確認**：
```bash
curl http://localhost:8765/health
# 回傳: {"status":"healthy","rate_limiter_tokens_available":10.0,...}
```

**可用工具端點**：

| 工具名稱 | 端點 | 調用 Agent | 說明 |
|---------|------|-----------|------|
| `get_historical_data` | `POST /mcp/tools/call` | 技術分析師 | 近 30 天 OHLCV，計算均線/MACD 等 |
| `get_realtime_quote` | `POST /mcp/tools/call` | 交易員 | 即時五檔報價、最新成交價 |
| `get_stock_codes` | `POST /mcp/tools/call` | 情緒分析師 | 全台股代碼對照表（實體對齊用） |
| `get_price_limits` | `POST /mcp/tools/call` | 風控管理員 | 計算漲停/跌停板（台股 ±10%） |

### Step 3 — 在 OpenClaw 配置 Docker 沙盒

OpenClaw 需要知道 Docker 的 API 套接字位置以啟動沙盒。

```bash
# 在 WSL2 環境中，通常可以直接連接
openclaw config set sandbox.engine "docker"
openclaw config set sandbox.docker.image "python:3.11-slim"
```

### Step 4 — 掛載 twstock MCP Server

```bash
openclaw mcp add "twstock" http://localhost:8765
```

驗證掛載成功：
```bash
openclaw mcp list
# 應出現: twstock  http://localhost:8765  ✓ connected
```

---

## 五、建立各 Agent 的 OpenClaw 工作區

依照 OpenClaw 三層隔離規格，為每個 Agent 建立獨立工作區：

```bash
# 以基本面分析師為例
openclaw agent create fundamental-analyst
# 這會在 ~/.openclaw/workspace-fundamental-analyst/ 建立空工作區

# 複製 SOUL.md 與 AGENTS.md（對應本倉庫的 AGENT.md）
copy "c:\My\OpenclawAgents\agents\fundamental_analyst\SOUL.md"  "%USERPROFILE%\.openclaw\workspace-fundamental-analyst\SOUL.md"
copy "c:\My\OpenclawAgents\agents\fundamental_analyst\AGENT.md" "%USERPROFILE%\.openclaw\workspace-fundamental-analyst\AGENTS.md"
```

**所有 Agent 的建立腳本（Windows PowerShell）**：

```powershell
$agents = @(
  @{ id="orchestrator";           src="orchestrator" },
  @{ id="fundamental-analyst";    src="agents\fundamental_analyst" },
  @{ id="technical-analyst";      src="agents\technical_analyst" },
  @{ id="news-sentiment-analyst"; src="agents\news_sentiment_analyst" },
  @{ id="bullish-researcher";     src="agents\bullish_researcher" },
  @{ id="bearish-researcher";     src="agents\bearish_researcher" },
  @{ id="trader";                 src="agents\trader" },
  @{ id="risk-manager";           src="agents\risk_manager" }
)

$base    = "c:\My\OpenclawAgents"
$ocBase  = "$env:USERPROFILE\.openclaw"

foreach ($a in $agents) {
  $wsDir = "$ocBase\workspace-$($a.id)"
  New-Item -ItemType Directory -Force -Path $wsDir | Out-Null

  # SOUL.md
  Copy-Item "$base\$($a.src)\SOUL.md"  "$wsDir\SOUL.md"  -Force
  # AGENTS.md（對應本倉庫的 AGENT.md）
  Copy-Item "$base\$($a.src)\AGENT.md" "$wsDir\AGENTS.md" -Force
  # memory 目錄
  New-Item -ItemType Directory -Force -Path "$wsDir\memory" | Out-Null

  Write-Host "✅ workspace-$($a.id) 已初始化"
}
```

---

### Step 5 — 設定各 Agent 的模型（身份層）

編輯每個 Agent 的 `~/.openclaw/agents/<id>/agent/models.json`，
依照「深度思考 vs 快速推理」分類調配：

```json
// workspace-bullish-researcher (高推理複雜度)
{
  "primary": "claude-3-5-sonnet-20241022",
  "fallback": "gemini-2.0-flash",
  "thinking": "high"
}
```

```json
// workspace-news-sentiment-analyst (快速掃描)
{
  "primary": "gemini-2.0-flash",
  "fallback": "gpt-4o-mini",
  "thinking": "low"
}
```

| Agent | 推薦模型 | 思考深度 | 理由 |
|-------|---------|---------|------|
| 基本面分析師 | Claude 3.5 Sonnet | high | 財報解讀需深度推理 |
| 技術分析師 | Gemini 2.0 Flash | medium | 數值計算交給 code_interpreter |
| 情緒分析師 | Gemini 2.0 Flash | low | 大量新聞快速篩選 |
| 看漲/看跌研究員 | o3-pro / Claude 3.5 | high | 邏輯辯論是核心能力 |
| 交易員 | Claude 3.5 Sonnet | medium | 需平衡推理與決策速度 |
| 風控管理員 | GPT-4o | low | 規則驗證，確定性優先 |

---

### Step 6 — 開始分析

在 OpenClaw 主介面對話框輸入：

```
分析 2330 台積電的投資機會，包含技術面與進出場點建議
```

或觸發完整 Pipeline：

```
執行完整七 Agent 分析流程：2330
```

**Orchestrator 自動執行的 Pipeline 順序**：

```
① [08:30] 情緒分析師 → 吸收夜間新聞與美股收盤訊息
         ↓
② [09:00] 三位分析師並行（約 5-10 分鐘）
   ├── 基本面分析師 → memory_write("{SID}_fundamental_{date}")
   ├── 技術分析師   → memory_write("{SID}_technical_{date}")
   └── 情緒分析師   → memory_write("{SID}_sentiment_{date}")
         ↓
③ 研究員辯論子會話啟動（最多 3 輪 A2A 辯論，約 5-8 分鐘）
   ├── Round 1: 看漲提出多頭論點
   ├── Round 2: 看跌反駁 + 看漲再辯
   └── Round 3: 最終陳述 → 評分
         ↓
④ 交易員接收辯論分數 → 計算資金配置 → 生成 TradeProposal
         ↓
⑤ 風控管理員執行四道硬邊界檢查
   ├── ✅ 資金足額（含 T+2 鎖定）
   ├── ✅ 漲跌幅合規（±10%）
   ├── ✅ 單一標的集中度（≤20%）
   └── ✅ T+2 交割安全緩衝
         ↓
⑥ APPROVED → Telegram 通知（大額交易需二次確認）
   REJECTED → 退回交易員調整後重新提交
```

---

## 四、台股特殊規則配置（硬編碼邊界）

以下規則寫死在 `risk_manager` 的驗證邏輯中，**不受 LLM 推理結果影響**：

| 規則 | 數值 | 驗證 Agent | 說明 |
|------|------|-----------|------|
| 每日漲跌幅限制 | ±10% | `risk-manager` | 台股多數股票，違規委託直接被交易所拒絕 |
| 交割制度 | T+2 | `trader` + `risk-manager` | 鎖定未結算資金，防止虛假可用餘額超額下單 |
| 盤中逐筆交易截止 | 13:25 | `orchestrator` | 13:25 後強制停止追價指令 |
| 盤尾集合競價 | 13:25–13:30 | `trader` | 改以市價單或優化限價單參與收盤 |
| 盤後零股交易 | 13:40–14:30 | `trader` | 精準再平衡，僅接受限價 ROD 委託 |
| 單一標的上限 | 20% | `risk-manager` | 集中度風險控管 |

---

## 五、記憶體系統與資料流

### 5.1 Agent 間透過 memory 傳遞資訊（避免上下文耗盡）

```
基本面分析師
  └─ memory_write("{SID}_fundamental_{YYYYMMDD}")
      └─► 看漲研究員 memory_search("{SID}_fundamental_*")
      └─► 看跌研究員 memory_search("{SID}_fundamental_*")

技術分析師
  └─ memory_write("{SID}_technical_{YYYYMMDD}")
      └─► 看漲研究員 memory_search("{SID}_technical_*")
      └─► 看跌研究員 memory_search("{SID}_technical_*")

情緒分析師
  └─ memory_write("{SID}_sentiment_{YYYYMMDD}")
      └─► 看漲研究員 memory_search("{SID}_sentiment_*")
      └─► 看跌研究員 memory_search("{SID}_sentiment_*")

看漲研究員
  └─ memory_write("{SID}_bullish_debate_{YYYYMMDD}")
      └─► 交易員 memory_search("{SID}_bullish_debate_*")

看跌研究員
  └─ memory_write("{SID}_bearish_debate_{YYYYMMDD}")
      └─► 交易員 memory_search("{SID}_bearish_debate_*")

交易員
  └─ TradeProposal → 風控管理員（直接傳遞，非記憶體）

風控管理員
  └─ memory_write("{SID}_risk_decision_{YYYYMMDD}_{HHMMSS}")
```

### 5.2 記憶體命名規範

```
{SID}_fundamental_{YYYYMMDD}           → 各分析師 Tier 1 輸出
{SID}_technical_{YYYYMMDD}
{SID}_sentiment_{YYYYMMDD}
{SID}_bullish_debate_{YYYYMMDD}        → 研究員 Tier 2 辯論記錄
{SID}_bearish_debate_{YYYYMMDD}
{SID}_risk_decision_{YYYYMMDD}_{HMS}   → 風控決策，含審核清單
pipeline_{SID}_{YYYYMMDD}_{STATUS}     → Orchestrator 流程狀態
```

---

## 六、安全性設計

| 防護機制 | 實作位置 | 說明 |
|---------|---------|------|
| **物理工作區隔離** | OpenClaw 檔案系統 | Agent 間絕對無法讀取彼此記憶 |
| **Token Bucket 限流** | `twstock_mcp_server.py` | 防止多 Agent 並發觸發 TWSE 封 IP |
| **Docker 沙盒** | `technical-analyst` 工作區 | code_interpreter 在容器內執行，無法存取主機敏感檔案 |
| **提示詞注入防禦** | `news-sentiment-analyst` AGENTS.md | 過濾含有異常指令的外部新聞文字 |
| **工具白名單** | 各 Agent AGENTS.md | 最小權限原則，例如 `risk-manager` 是唯一能觸發 execute_trade 的 Agent |
| **Telegram 二次確認** | `risk-manager` | 單筆交易 > 總資本 10%，強制人工授權 |
| **四道確定性硬邊界** | `risk-manager` | 純數學驗證，不依賴 LLM 判斷，確保合規 |

---

## 七、MCP Server API 參考

**基礎 URL**：`http://localhost:8765`

```bash
# 列出所有可用工具
GET /mcp/tools/list

# 執行工具（範例：取得台積電過去30天歷史數據）
POST /mcp/tools/call
Content-Type: application/json
{
  "name": "get_historical_data",
  "arguments": { "symbol": "2330", "months": 1 }
}

# 即時報價
POST /mcp/tools/call
{
  "name": "get_realtime_quote",
  "arguments": { "symbol": "2330" }
}

# 漲跌停板計算（風控用）
POST /mcp/tools/call
{
  "name": "get_price_limits",
  "arguments": { "prev_close": 915.0 }
}
```

---

## 八、延伸功能

### OpenClaw-RL 強化學習（可選）

收盤後自動評估當日預測 vs 實際收盤：
1. Orchestrator 14:30 啟動 RL 評估例行任務
2. 從 twstock MCP 取得實際收盤價
3. 比對當日 `TradeProposal` 的方向與結果
4. 計算 Reward Signal → 非同步更新模型提示詞或 LoRA 微調

### 兩階段深度研究（可選）

對複雜標的（例如整個 AI 伺服器供應鏈）啟動學術研究模式：
1. Orchestrator 先產出「研究藍圖」請使用者確認
2. 核准後，平行啟動多個子分析緒進行地毯式情蒐
3. 自動產出 PDF / Excel 格式的完整研究報告

---

## 免責聲明

> 本系統僅供學術研究與個人學習使用，不構成任何投資建議。  
> 使用者應獨立判斷並自行承擔所有投資風險。  
> 台股交易相關規則請以台灣證券交易所（TWSE）官方公告為準。
