import time
import logging
from typing import Dict, Any, Optional
from shared.storage import storage

logger = logging.getLogger(__name__)

class DataGateway:
    """
    V2 數據閘道 (DataGateway)
    負責統一專家的數據獲取，並執行全局速率限制 (Rate Limiting)。
    """
    
    LIMITS = {
        "yfinance": 10,  # 每分鐘最多 10 次
        "twstock": 5     # 每分鐘最多 5 次
    }

    def __init__(self):
        self.storage = storage

    def _check_rate_limit(self, service: str):
        """
        檢查是否超過速率限制，若超過則等待。
        """
        count = self.storage.get_request_count(service, seconds_ago=60)
        limit = self.LIMITS.get(service, 5)
        
        if count >= limit:
            wait_time = 10
            logger.warning(f"Rate limit hit for {service} ({count}/{limit}). Waiting {wait_time}s...")
            time.sleep(wait_time)

    def get_financial_data(self, symbol: str) -> Dict[str, Any]:
        """
        獲取基本面財務數據 (FA 使用)
        """
        self._check_rate_limit("yfinance")
        self.storage.log_request("yfinance", "get_financials")
        
        # 這裡未來會真正調用 yfmcp 或其他數據源
        # 目前回傳 Mock 數據供測試
        return {
            "symbol": symbol,
            "revenue_growth": "15%",
            "eps": "5.2",
            "pe_ratio": "18.5"
        }

    def get_technical_data(self, symbol: str) -> Dict[str, Any]:
        """
        獲取技術面指標 (TA 使用)
        """
        self._check_rate_limit("twstock")
        self.storage.log_request("twstock", "get_daily")
        
        return {
            "symbol": symbol,
            "ma5": "125.4",
            "ma20": "120.2",
            "rsi": "65"
        }

    def get_news_sentiment(self, symbol: str) -> Dict[str, Any]:
        """
        獲取新聞情緒 (NSA 使用)
        """
        self._check_rate_limit("yfinance")
        self.storage.log_request("yfinance", "get_news")
        
        return {
            "symbol": symbol,
            "sentiment_score": "0.75",
            "top_news": "AI server demand remains strong."
        }

# 全域單例
gateway = DataGateway()
