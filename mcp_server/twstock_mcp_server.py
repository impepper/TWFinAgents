"""
twstock MCP Server
==========================================
將 twstock 套件封裝為 FastAPI MCP Server。
內建 Token Bucket 限流（防 TWSE 反爬蟲機制）。
對應報告第三章的 MCP 整合架構。
"""
import asyncio
import time
import threading
from typing import Optional, List, Dict, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import uvicorn


# ─────────────────────────────────────────
#  令牌桶限流器（Token Bucket Rate Limiter）
# ─────────────────────────────────────────

class TokenBucket:
    """
    Thread-safe Token Bucket 實作。
    防止多個 Agent 並發請求觸發 TWSE 的反爬蟲機制。

    預設參數：
        capacity=10   → 最多可爆發 10 個並發請求
        refill_rate=2 → 每秒補充 2 個令牌（每0.5秒1次）
    """

    def __init__(self, capacity: int = 10, refill_rate: float = 2.0):
        self.capacity = capacity
        self.refill_rate = refill_rate      # tokens per second
        self.tokens = float(capacity)
        self.last_refill = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self):
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(
            self.capacity,
            self.tokens + elapsed * self.refill_rate
        )
        self.last_refill = now

    def acquire(self, tokens_needed: int = 1, timeout: float = 10.0) -> bool:
        """
        嘗試消耗令牌。
        若令牌不足，最多等待 timeout 秒後返回 False。
        """
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self._lock:
                self._refill()
                if self.tokens >= tokens_needed:
                    self.tokens -= tokens_needed
                    return True
            time.sleep(0.1)
        return False

    async def acquire_async(self, tokens_needed: int = 1, timeout: float = 10.0) -> bool:
        """非同步版本，供 async handler 使用"""
        deadline = asyncio.get_event_loop().time() + timeout
        while asyncio.get_event_loop().time() < deadline:
            with self._lock:
                self._refill()
                if self.tokens >= tokens_needed:
                    self.tokens -= tokens_needed
                    return True
            await asyncio.sleep(0.1)
        return False

    @property
    def available(self) -> float:
        with self._lock:
            self._refill()
            return self.tokens


# 全局令牌桶
_rate_limiter = TokenBucket(capacity=10, refill_rate=2.0)


# ─────────────────────────────────────────
#  twstock 數據函式（安全包裝）
# ─────────────────────────────────────────

def _safe_get_historical(sid: str, months: int = 1) -> Dict[str, Any]:
    """歷史 OHLCV（封裝 twstock.Stock）"""
    try:
        import twstock
        stock = twstock.Stock(sid)

        if months == 1:
            data = stock.fetch_31()
        else:
            from datetime import date
            today = date.today()
            data = stock.fetch(today.year, today.month)

        if not data:
            return {"error": f"無法取得 {sid} 的歷史數據", "records": []}

        records = []
        for d in data:
            records.append({
                "date": str(d.date),
                "open": d.open,
                "high": d.high,
                "low": d.low,
                "close": d.close,
                "volume": d.capacity,
                "transactions": d.transaction,
                "change": d.change,
            })

        return {
            "sid": sid,
            "total_records": len(records),
            "records": records,
            "source": "TWSE via twstock"
        }

    except ImportError:
        return {"error": "twstock 未安裝，請執行: pip install twstock"}
    except Exception as e:
        return {"error": str(e), "records": []}


def _safe_get_realtime(sid: str) -> Dict[str, Any]:
    """即時報價（封裝 twstock.realtime）"""
    try:
        import twstock
        data = twstock.realtime.get(sid)

        if not data or data.get("success") is False:
            return {"error": f"{sid} 即時報價取得失敗", "success": False}

        info = data.get("info", {})
        realtime = data.get("realtime", {})

        return {
            "sid": sid,
            "company_name": info.get("company", ""),
            "current_price": float(realtime.get("latest_trade_price", 0) or 0),
            "open": float(realtime.get("open", 0) or 0),
            "high": float(realtime.get("high", 0) or 0),
            "low": float(realtime.get("low", 0) or 0),
            "volume": int(realtime.get("accumulate_trade_volume", 0) or 0),
            "best_bid_price": realtime.get("best_bid_price", []),
            "best_bid_volume": realtime.get("best_bid_volume", []),
            "best_ask_price": realtime.get("best_ask_price", []),
            "best_ask_volume": realtime.get("best_ask_volume", []),
            "success": True,
            "timestamp": datetime.now().isoformat(),
            "source": "mis.twse.com.tw via twstock"
        }

    except ImportError:
        return {"error": "twstock 未安裝", "success": False}
    except Exception as e:
        return {"error": str(e), "success": False}


def _safe_get_stock_codes() -> Dict[str, Any]:
    """台股代碼對照表（供新聞分析師實體對齊）"""
    try:
        import twstock
        codes = {}
        for sid, info in twstock.codes.items():
            codes[sid] = {
                "name": getattr(info, "name", ""),
                "market": getattr(info, "market", ""),
                "type": getattr(info, "type", ""),
            }
        return {"total": len(codes), "codes": codes, "source": "twstock.codes"}
    except ImportError:
        return {"error": "twstock 未安裝"}
    except Exception as e:
        return {"error": str(e)}


def _calculate_price_limits(prev_close: float) -> Dict[str, float]:
    """計算台股漲跌停板（±10%）"""
    # 台股最小變動單位 0.01 元（簡化版）
    limit_up = round(prev_close * 1.10, 2)
    limit_down = round(prev_close * 0.90, 2)
    return {
        "prev_close": prev_close,
        "limit_up": limit_up,
        "limit_down": limit_down,
        "fluctuation_pct": 10.0,
        "note": "台股每日漲跌幅限制 ±10%"
    }


# ─────────────────────────────────────────
#  FastAPI MCP Server
# ─────────────────────────────────────────

app = FastAPI(
    title="mcp-twstock-server",
    description="台股 twstock MCP Server（含 Token Bucket 限流）",
    version="1.0.0"
)

MCP_TOOLS = [
    {
        "name": "get_historical_data",
        "description": "取得指定股票近一個月的歷史 OHLCV 資料（供技術分析師計算均線、MACD等）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "台股代碼，例如 '2330'"},
                "months": {"type": "integer", "default": 1, "description": "回溯月數 (1 or 2)"}
            },
            "required": ["symbol"]
        }
    },
    {
        "name": "get_realtime_quote",
        "description": "取得即時報價與最佳五檔（供交易員評估下單時機）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "台股代碼"}
            },
            "required": ["symbol"]
        }
    },
    {
        "name": "get_stock_codes",
        "description": "取得台股完整代碼對照表（供新聞分析師進行實體對齊）",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_price_limits",
        "description": "計算指定股票的漲跌停板價格（風控硬邊界）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prev_close": {"type": "number", "description": "前日收盤價"}
            },
            "required": ["prev_close"]
        }
    }
]


@app.get("/")
async def root():
    return {"service": "mcp-twstock-server", "status": "running", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "rate_limiter_tokens_available": _rate_limiter.available,
        "timestamp": datetime.now().isoformat()
    }


# ── MCP 協定端點 ────────────────────────

@app.get("/mcp/tools/list")
async def list_tools():
    """列出所有可用工具（MCP Resources 規範）"""
    return {"tools": MCP_TOOLS}


@app.post("/mcp/tools/call")
async def call_tool(request: Request):
    """執行指定工具（MCP Tools Call 規範）"""
    body = await request.json()
    name = body.get("name")
    arguments = body.get("arguments", {})

    # ── Token Bucket 檢查 ──
    if not await _rate_limiter.acquire_async(tokens_needed=1, timeout=8.0):
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "message": "TWSE API 請求頻率過高，請稍後重試",
                "retry_after_seconds": 1
            }
        )

    # ── 工具路由 ──
    if name == "get_historical_data":
        sid = arguments.get("symbol", "").replace(".TW", "")
        months = arguments.get("months", 1)
        result = await asyncio.to_thread(_safe_get_historical, sid, months)

    elif name == "get_realtime_quote":
        sid = arguments.get("symbol", "").replace(".TW", "")
        result = await asyncio.to_thread(_safe_get_realtime, sid)

    elif name == "get_stock_codes":
        result = await asyncio.to_thread(_safe_get_stock_codes)

    elif name == "get_price_limits":
        prev_close = arguments.get("prev_close", 0.0)
        result = _calculate_price_limits(float(prev_close))

    else:
        raise HTTPException(status_code=404, detail=f"未知工具: {name}")

    return {
        "tool": name,
        "arguments": arguments,
        "result": result,
        "executed_at": datetime.now().isoformat()
    }


# ─────────────────────────────────────────
#  啟動入口
# ─────────────────────────────────────────

if __name__ == "__main__":
    print("🚀 啟動 mcp-twstock-server (Port 8765)")
    print("   Token Bucket: capacity=10, refill_rate=2/s")
    print("   OpenClaw MCP setting:")
    print('   openclaw mcp add "twstock" http://localhost:8765')
    uvicorn.run(app, host="0.0.0.0", port=8765, log_level="info")
