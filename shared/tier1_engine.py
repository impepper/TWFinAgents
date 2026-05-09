import asyncio
import logging
from typing import List
from shared.models import AnalysisSession, AnalystOutput, SentimentOutput, IndustryOutput
from agents.FundamentalAnalyst.agent import FundamentalAnalyst
from agents.TechnicalAnalyst.agent import TechnicalAnalyst
from agents.NewsSentimentAnalyst.agent import NewsSentimentAnalyst
from agents.IndustryResearcher.agent import IndustryResearcher

class Tier1Engine:
    """
    Tier 1 數據採集引擎
    協調四大分析師並行運作
    """

    def __init__(self):
        self.fundamental = FundamentalAnalyst()
        self.technical = TechnicalAnalyst()
        self.sentiment = NewsSentimentAnalyst()
        self.industry = IndustryResearcher()

    def run_all(self, session: AnalysisSession):
        """
        並行執行所有分析師
        """
        ticker = session.metadata.ticker
        logging.info(f"Starting Tier 1 analysis for {ticker}")

        # 在真實環境中，這裡會是並行的 async 呼叫
        # 由於目前 agent.py 內多為 mock 邏輯，我們先以順序執行模擬
        
        # 1. 基本面
        self.fundamental.run(session)
        
        # 2. 技術面
        self.technical.run(session)
        
        # 3. 新聞情緒
        self.sentiment.run(session)
        
        # 4. 產業研究
        self.industry.run(session)

        logging.info(f"Tier 1 analysis completed for {ticker}")
        return session

if __name__ == "__main__":
    from shared.models import create_test_session
    async def test():
        session = create_test_session("2330")
        engine = Tier1Engine()
        await engine.run_all(session)
        print("Fundamental:", session.tier1_data.fundamental.report[:50] + "...")
        print("Technical:", session.tier1_data.technical.report[:50] + "...")
    
    asyncio.run(test())
