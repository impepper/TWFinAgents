"""
OpenClawAgents 全局投資組合狀態管理
==========================================
持久化追蹤持倉、未結算資金（T+2）與風險曝露。
對應報告第 2.2 節的 Durable Memory 設計。
"""
import json
import os
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional
from datetime import datetime, timedelta


STATE_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "portfolio_state.json")


@dataclass
class Position:
    """單一持倉記錄"""
    sid: str
    company_name: str
    quantity: int               # 股數
    avg_cost: float             # 平均成本
    current_price: float = 0.0
    unrealized_pnl: float = 0.0
    entry_date: str = ""
    stop_loss: float = 0.0
    take_profit: float = 0.0


@dataclass
class UnsettledLiability:
    """T+2 未結算負債"""
    sid: str
    amount: float               # 金額(元)
    trade_date: str             # T 日
    settlement_date: str        # T+2 日


@dataclass
class PortfolioState:
    """全局投資組合狀態"""

    # 資金
    total_capital: float = 1_000_000.0      # 總資本(元)
    cash_available: float = 1_000_000.0    # 可用現金
    max_single_asset_pct: float = 20.0    # 單一標的上限(%)
    max_risk_exposure_pct: float = 80.0   # 最大風險曝露(%)

    # 持倉
    positions: Dict[str, Position] = field(default_factory=dict)

    # T+2 未結算
    unsettled_liabilities: List[UnsettledLiability] = field(default_factory=list)

    # 歷史決策
    decision_history: List[Dict] = field(default_factory=list)

    # 每日績效追蹤（用於 RL 獎勵計算）
    daily_returns: List[float] = field(default_factory=list)

    last_updated: str = field(
        default_factory=lambda: datetime.now().isoformat()
    )

    # ─── 計算屬性 ───────────────────────────────

    @property
    def t2_locked_amount(self) -> float:
        """計算當前鎖定於 T+2 未結算的資金總額"""
        today = datetime.now().date()
        total = 0.0
        for lib in self.unsettled_liabilities:
            settle_dt = datetime.fromisoformat(lib.settlement_date).date()
            if settle_dt >= today:
                total += lib.amount
        return total

    @property
    def effective_cash(self) -> float:
        """有效可用現金（扣除 T+2 鎖定）"""
        return max(0.0, self.cash_available - self.t2_locked_amount)

    @property
    def total_market_value(self) -> float:
        """持倉總市值"""
        return sum(
            p.quantity * p.current_price
            for p in self.positions.values()
        )

    @property
    def risk_exposure_pct(self) -> float:
        """當前風險曝露比例"""
        if self.total_capital <= 0:
            return 0.0
        return (self.total_market_value / self.total_capital) * 100.0

    # ─── 操作方法 ───────────────────────────────

    def can_afford(self, amount: float) -> bool:
        """確認有效可用現金是否足夠"""
        return self.effective_cash >= amount

    def get_single_asset_limit(self) -> float:
        """單一標的可投入上限（元）"""
        return self.total_capital * (self.max_single_asset_pct / 100.0)

    def add_unsettled_liability(self, sid: str, amount: float, trade_date: str) -> None:
        """買進後立即記錄 T+2 負債"""
        trade_dt = datetime.fromisoformat(trade_date)
        # 跳過週末（簡化版，實際應考慮台股休假日）
        settle_dt = trade_dt + timedelta(days=2)
        self.unsettled_liabilities.append(UnsettledLiability(
            sid=sid,
            amount=amount,
            trade_date=trade_date,
            settlement_date=settle_dt.date().isoformat()
        ))

    def clean_settled_liabilities(self) -> None:
        """清除已過交割日的負債記錄"""
        today = datetime.now().date()
        self.unsettled_liabilities = [
            lib for lib in self.unsettled_liabilities
            if datetime.fromisoformat(lib.settlement_date).date() >= today
        ]

    def record_decision(self, decision_data: dict) -> None:
        """記錄決策到歷史（供 RL 獎勵計算使用）"""
        decision_data["recorded_at"] = datetime.now().isoformat()
        self.decision_history.append(decision_data)
        # 只保留近 90 筆決策
        if len(self.decision_history) > 90:
            self.decision_history = self.decision_history[-90:]

    # ─── 持久化 ───────────────────────────────

    def save(self, filepath: str = STATE_FILE) -> None:
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        self.last_updated = datetime.now().isoformat()
        with open(filepath, "w", encoding="utf-8") as f:
            # 需要手動序列化 dataclass 物件
            data = asdict(self)
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, filepath: str = STATE_FILE) -> "PortfolioState":
        if not os.path.exists(filepath):
            return cls()
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        state = cls()
        state.total_capital = data.get("total_capital", 1_000_000.0)
        state.cash_available = data.get("cash_available", 1_000_000.0)
        state.max_single_asset_pct = data.get("max_single_asset_pct", 20.0)
        state.max_risk_exposure_pct = data.get("max_risk_exposure_pct", 80.0)
        state.positions = {
            sid: Position(**pos)
            for sid, pos in data.get("positions", {}).items()
        }
        state.unsettled_liabilities = [
            UnsettledLiability(**lib)
            for lib in data.get("unsettled_liabilities", [])
        ]
        state.decision_history = data.get("decision_history", [])
        state.daily_returns = data.get("daily_returns", [])
        state.last_updated = data.get("last_updated", "")
        state.clean_settled_liabilities()
        return state
