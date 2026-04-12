import os
import sys
import json
import asyncio
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Dict, Any, List

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../")))
from shared.protocol import get_global_bus
from shared.data_models import Stance

class OpenClawOrchestrator:
    """
    OpenClaw 台股投研系統編排員
    """
    def __init__(self):
        self.bus = get_global_bus()
        self.session_id = ""
        self.results = {}
        self.executor = ThreadPoolExecutor(max_workers=5)

    def _run_script_sync(self, script_path: str, input_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        同步執行腳本，避免 Windows asyncio Pipe 錯誤
        """
        full_path = os.path.abspath(script_path)
        try:
            res = subprocess.run(
                [sys.executable, full_path],
                input=json.dumps(input_json).encode('utf-8'),
                capture_output=True,
                check=True
            )
            return json.loads(res.stdout.decode('utf-8'))
        except subprocess.CalledProcessError as e:
            return {"error": e.stderr.decode('utf-8')}
        except Exception as e:
            return {"error": str(e)}

    async def run_script(self, script_path: str, input_json: Dict[str, Any]) -> Dict[str, Any]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self.executor, self._run_script_sync, script_path, input_json)

    async def execute_pipeline(self, sid: str):
        self.session_id = f"{sid}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        print(f"[*] 啟動 Pipeline: {self.session_id}")

        mock_history = [{"date": "2024-04-12", "close": 100, "high": 110, "low": 95, "open": 98}] * 60
        mock_fundamentals = {"roe": 18.5, "eps_ttm": 12.0, "revenue_yoy": 25.0, "current_price": 100.0}
        mock_news = [{"title": "2330 營收表現亮眼，AI 需求強勁"}, {"title": "分析師看好 2330 後市突破箱頂"}]

        # --- Tier 1 ---
        print("[1/3] 執行分析師團隊 (Tier 1)...")
        tasks = [
            self.run_script("agents/fundamental_analyst/scripts/analyze.py", {"sid": sid, "data": mock_fundamentals}),
            self.run_script("agents/technical_analyst/scripts/analyze.py", {"sid": sid, "history": mock_history}),
            self.run_script("agents/news_sentiment_analyst/scripts/analyze.py", {"sid": sid, "news": mock_news})
        ]
        reports = await asyncio.gather(*tasks)
        self.results['fundamental'] = reports[0]
        self.results['technical'] = reports[1]
        self.results['sentiment'] = reports[2]

        # --- Tier 2 ---
        print("[2/3] 執行研究員辯論 (Tier 2)...")
        debate_res = await self.run_script(
            "agents/bullish_researcher/scripts/debate.py", 
            {"sid": sid, "reports": self.results}
        )
        self.results['debate'] = debate_res

        # --- Tier 3 ---
        print("[3/3] 執行交易與風險審核 (Tier 3)...")
        proposal = await self.run_script(
            "agents/trader/scripts/trade.py",
            {"sid": sid, "debate": debate_res}
        )
        self.results['proposal'] = proposal
        
        final_decision = await self.run_script(
            "agents/risk_manager/scripts/audit.py",
            {"proposal": proposal}
        )
        self.results['decision'] = final_decision

        print("[+] Pipeline 執行完成。")
        return self.results

if __name__ == "__main__":
    sid = sys.argv[1] if len(sys.argv) > 1 else "2330"
        
    orch = OpenClawOrchestrator()
    asyncio.run(orch.execute_pipeline(sid))
    
    decision = orch.results.get('decision', {})
    print("\n" + "="*40)
    print(f"標的: {sid}")
    print(f"最終決策: {decision.get('status', 'N/A')}")
    print(f"決策理由: {decision.get('final_rationale', 'N/A')}")
    if decision.get('rejection_reasons'):
        print(f"風控警示: {', '.join(decision['rejection_reasons'])}")
    print("="*40)
