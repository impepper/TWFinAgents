"""
# TWFinAgents 標準化資料模型
==========================================
定義所有 Agent 間傳遞的結構化資料格式。
使用 dataclass 確保欄位的型別與文件同步。
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ─────────────────────────────────────────
#  列舉型別
# ─────────────────────────────────────────

class Stance(str, Enum):
    STRONG_BUY  = "STRONG_BUY"
    BUY         = "BUY"
    HOLD        = "HOLD"
    SELL        = "SELL"
    STRONG_SELL = "STRONG_SELL"
    UNKNOWN     = "UNKNOWN"


class RiskLevel(str, Enum):
    LOW    = "LOW"
    MEDIUM = "MEDIUM"
    HIGH   = "HIGH"
    EXTREME = "EXTREME"


class DecisionStatus(str, Enum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ADJUSTED = "ADJUSTED"
    PENDING  = "PENDING"


# ─────────────────────────────────────────
#  Tier 1：分析師輸出模型
# ─────────────────────────────────────────

@dataclass
class FundamentalReport:
    """基本面分析師輸出：企業財務核心指標"""
    sid: str                        # 股票代碼, e.g. "2330"
    company_name: str
    analysis_date: str              # ISO8601

    # 估值指標
    pe_ratio: Optional[float] = None          # 本益比
    pb_ratio: Optional[float] = None          # 股價淨值比
    eps_ttm: Optional[float] = None           # 近四季EPS
    revenue_yoy_growth: Optional[float] = None  # 營收年增率(%)

    # 獲利能力
    roe: Optional[float] = None               # 股東權益報酬率(%)
    operating_margin: Optional[float] = None  # 營業利益率(%)
    net_margin: Optional[float] = None        # 淨利率(%)

    # 估值判斷
    intrinsic_value_estimate: Optional[float] = None  # 估計內在價值
    current_price: Optional[float] = None
    mispricing_pct: Optional[float] = None    # 錯誤定價比例(%)

    # 質性判斷
    stance: Stance = Stance.UNKNOWN
    key_positives: List[str] = field(default_factory=list)
    key_risks: List[str] = field(default_factory=list)
    summary: str = ""
    confidence: float = 0.5        # 0.0～1.0
    thoughts: str = ""             # 思考推導邏輯 (sequential-thinking)

    # 原始數據來源
    data_sources: List[str] = field(default_factory=list)
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TechnicalReport:
    """技術分析師輸出：量價時空指標"""
    sid: str
    analysis_date: str

    # 當前價格資訊
    current_price: Optional[float] = None
    prev_close: Optional[float] = None
    volume_today: Optional[int] = None
    avg_volume_5d: Optional[float] = None

    # 移動平均線
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma60: Optional[float] = None
    ma120: Optional[float] = None
    ma_alignment: str = ""          # e.g. "多頭排列/空頭排列"

    # 震盪指標
    rsi_14: Optional[float] = None
    kd_k: Optional[float] = None
    kd_d: Optional[float] = None

    # 趨勢指標
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    trix: Optional[float] = None

    # 箱型理論（壓力/支撐）
    box_resistance: Optional[float] = None   # 箱頂壓力
    box_support: Optional[float] = None      # 箱底支撐

    # 波段理論
    wave_stage: str = ""            # e.g. "初升段/主升段/末升段/下跌段"
    wave_targets: List[float] = field(default_factory=list) # 基於波段理論的目標價位
    trend_direction: str = ""       # "UP/DOWN/SIDEWAYS"

    # 漲跌幅限制（台股硬邊界）
    limit_up_price: Optional[float] = None   # 漲停板
    limit_down_price: Optional[float] = None  # 跌停板

    stance: Stance = Stance.UNKNOWN
    entry_zone: str = ""            # 建議進場區間
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    summary: str = ""
    confidence: float = 0.5
    thoughts: str = ""
    data_sources: List[str] = field(default_factory=list)


@dataclass
class SentimentReport:
    """新聞與情緒分析師輸出：市場情緒量化指標"""
    sid: str
    analysis_date: str

    # 情緒分數 -1.0(極度看空) ～ +1.0(極度看多)
    overall_sentiment_score: float = 0.0
    news_sentiment_score: float = 0.0     # 財經新聞
    social_sentiment_score: float = 0.0  # 社群媒體(PTT等)
    institutional_sentiment_score: float = 0.0  # 法人籌碼

    # 關鍵訊號
    bullish_factors: List[str] = field(default_factory=list)
    bearish_factors: List[str] = field(default_factory=list)
    key_news_headlines: List[str] = field(default_factory=list)

    # 供應鏈關聯（台股特性）
    related_supply_chain: List[str] = field(default_factory=list)  # e.g. ["廣達","雙鴻"]
    sox_impact: str = ""            # 費半指數影響評估
    ai_theme_relevance: float = 0.0  # AI概念股關聯度 0～1

    stance: Stance = Stance.UNKNOWN
    summary: str = ""
    confidence: float = 0.5
    thoughts: str = ""
    data_sources: List[str] = field(default_factory=list)


# ─────────────────────────────────────────
#  Tier 2：研究員辯論模型
# ─────────────────────────────────────────

@dataclass
class ResearchArgument:
    """單方研究員的論點"""
    stance: str                     # "BULLISH" or "BEARISH"
    thesis: str                     # 核心論點
    key_evidence: List[str] = field(default_factory=list)
    risk_factors: List[str] = field(default_factory=list)
    confidence: float = 0.5
    rebuttal_to: str = ""           # 針對對方的反駁
    thoughts: str = ""


@dataclass
class ResearchDebate:
    """看漲/看跌研究員辯論結果"""
    sid: str
    debate_date: str
    debate_rounds: int = 3

    bullish_arguments: List[ResearchArgument] = field(default_factory=list)
    bearish_arguments: List[ResearchArgument] = field(default_factory=list)

    # 辯論結論
    final_consensus: Stance = Stance.UNKNOWN
    bullish_score: float = 0.0      # 0～10
    bearish_score: float = 0.0      # 0～10
    key_debate_points: List[str] = field(default_factory=list)
    unresolved_risks: List[str] = field(default_factory=list)

    # 傳入的分析師報告摘要
    fundamental_summary: str = ""
    technical_summary: str = ""
    sentiment_summary: str = ""

    debate_transcript: str = ""     # 完整辯論紀錄


# ─────────────────────────────────────────
#  Tier 3：交易員與風控模型
# ─────────────────────────────────────────

@dataclass
class TradeProposal:
    """交易員提案"""
    sid: str
    proposal_date: str
    company_name: str = ""

    # 交易方向
    action: str = "HOLD"            # "BUY/SELL/HOLD/ADD/REDUCE"
    quantity: int = 0               # 股數（台股以1000股=1張）
    proposed_price: Optional[float] = None
    is_limit_order: bool = True     # True=限價, False=市價

    # 資金配置
    capital_allocation_pct: float = 0.0  # 佔投組比例(%)
    commission_estimate: float = 0.0

    # 風控參數
    stop_loss_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    max_holding_days: int = 20

    # T+2 交割標記
    settlement_date: str = ""       # T+2日期
    unsettled_amount: float = 0.0   # T+2 鎖定資金

    # 決策依據
    rationale: str = ""
    based_on_debate_score: float = 0.0
    risk_level: RiskLevel = RiskLevel.MEDIUM

    # 台股硬邊界確認
    limit_up_price: Optional[float] = None
    limit_down_price: Optional[float] = None
    price_within_limits: bool = False
    thoughts: str = ""


@dataclass
class RiskDecision:
    """風險管理員最終審核結果"""
    sid: str
    decision_date: str

    status: DecisionStatus = DecisionStatus.PENDING
    original_proposal: Optional[TradeProposal] = None

    # 調整後的交易指令（若有）
    adjusted_price: Optional[float] = None
    adjusted_quantity: Optional[int] = None
    adjusted_allocation_pct: Optional[float] = None

    # 風控檢查清單
    capital_check_passed: bool = False
    price_limit_check_passed: bool = False
    concentration_check_passed: bool = False
    settlement_check_passed: bool = False

    # 否決理由 / 調整說明
    rejection_reasons: List[str] = field(default_factory=list)
    adjustment_notes: str = ""
    final_rationale: str = ""

    # 最終確認
    approved_by: str = "RiskManager"
    requires_human_confirmation: bool = False  # Telegram 二次確認旗標
    thoughts: str = ""


# ─────────────────────────────────────────
#  通用包裝
# ─────────────────────────────────────────

@dataclass
class AgentOutput:
    """任意 Agent 的包裝輸出，供 MessageBus 使用"""
    agent_id: str
    output_type: str                # e.g. "FundamentalReport"
    payload: Any = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    error: Optional[str] = None
    success: bool = True
