from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
import uuid

# ─────────────────────────────────────────
#  1. 元數據 (Metadata)
# ─────────────────────────────────────────

@dataclass
class SessionConfig:
    trace: bool = True
    model: str = "Gemini 3.1 Pro"
    is_fallback: bool = False

@dataclass
class SessionMetadata:
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    ticker: str = ""
    company_name: str = ""
    current_price: float = 0.0
    price_date: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    config: SessionConfig = field(default_factory=SessionConfig)

# ─────────────────────────────────────────
#  2. 進化上下文 (Evolution Context)
# ─────────────────────────────────────────

@dataclass
class EvolutionContext:
    last_analysis_date: Optional[str] = None
    historical_lessons: List[str] = field(default_factory=list)
    applied_rules: List[str] = field(default_factory=list)

# ─────────────────────────────────────────
#  3. Tier 1: 數據採集 (Data Collection)
# ─────────────────────────────────────────

@dataclass
class AnalystOutput:
    data: Any = None
    report: str = ""
    summary: str = ""
    source: Literal["MCP", "WEB"] = "MCP"

@dataclass
class SentimentOutput:
    score: float = 0.0  # -1.0 to 1.0
    key_events: List[str] = field(default_factory=list)
    report: str = ""
    summary: str = ""

@dataclass
class IndustryOutput:
    chain_level: Literal["UP", "MID", "DOWN", "UNKNOWN"] = "UNKNOWN"
    competitors: List[str] = field(default_factory=list)
    report: str = ""
    summary: str = ""

@dataclass
class Tier1Data:
    fundamental: Optional[AnalystOutput] = None
    technical: Optional[AnalystOutput] = None
    news_sentiment: Optional[SentimentOutput] = None
    industry: Optional[IndustryOutput] = None

# ─────────────────────────────────────────
#  4. Tier 2: 辯論歷程 (Adversarial Debate)
# ─────────────────────────────────────────

@dataclass
class DebateRound1:
    bull_thesis: str = ""
    bear_antithesis: str = ""

@dataclass
class DebateRound2:
    bull_rebuttal: str = ""
    bear_rebuttal: str = ""
    dynamic_evidence: List[str] = field(default_factory=list)

@dataclass
class Tier2Debate:
    round_1: DebateRound1 = field(default_factory=DebateRound1)
    round_2: DebateRound2 = field(default_factory=DebateRound2)

# ─────────────────────────────────────────
#  5. Tier 3: 決策與合成 (Synthesis & Risk)
# ─────────────────────────────────────────

@dataclass
class TraderDecision:
    recommendation: Literal["BUY", "SELL", "NEUTRAL"] = "NEUTRAL"
    entry_price: float = 0.0
    target_price: float = 0.0
    stop_loss: float = 0.0
    rr_ratio: float = 0.0
    investment_score: int = 0  # 0-100
    holding_period: str = ""   # e.g., "2-4 weeks", "3-6 months"
    position_size: str = "Standard"
    logic_summary: str = ""

@dataclass
class RiskAuditDetails:
    liquidity_check: str = ""
    volatility_check: str = ""
    event_risk: str = ""

@dataclass
class RiskManagerDecision:
    status: Literal["APPROVED", "REJECTED", "CONDITIONALLY_APPROVED"] = "REJECTED"
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "EXTREME"] = "HIGH"
    audit_details: RiskAuditDetails = field(default_factory=RiskAuditDetails)
    veto_reasons: List[str] = field(default_factory=list)
    mitigation_advice: str = ""

@dataclass
class Tier3Synthesis:
    trader: TraderDecision = field(default_factory=TraderDecision)
    risk_manager: RiskManagerDecision = field(default_factory=RiskManagerDecision)

# ─────────────────────────────────────────
#  ROOT: 分析會話 (Analysis Session)
# ─────────────────────────────────────────

@dataclass
class AnalysisSession:
    metadata: SessionMetadata = field(default_factory=SessionMetadata)
    evolution: EvolutionContext = field(default_factory=EvolutionContext)
    tier1_data: Tier1Data = field(default_factory=Tier1Data)
    tier2_debate: Tier2Debate = field(default_factory=Tier2Debate)
    tier3_synthesis: Tier3Synthesis = field(default_factory=Tier3Synthesis)

# ─────────────────────────────────────────
#  基礎設施: Agent 訊息 (Agent Message)
# ─────────────────────────────────────────

@dataclass
class AgentMessage:
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    sender: str = ""      # e.g., "FundamentalAnalyst"
    receiver: str = ""    # e.g., "Orchestrator" or "ALL"
    content_type: str = "" # e.g., "tier1_report", "debate_r1"
    payload: Any = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

def create_test_session(ticker: str) -> AnalysisSession:
    """
    建立一個用於測試的 AnalysisSession 實例
    """
    metadata = SessionMetadata(ticker=ticker)
    return AnalysisSession(metadata=metadata)
