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

class TWFinAgentsOrchestrator:
    """
    TWFinAgents 台股投研系統編排員
    """
    def __init__(self):
        self.bus = get_global_bus()
        self.session_id = ""
        self.results = {}
        self.executor = ThreadPoolExecutor(max_workers=5)
        self.memory_path = os.path.abspath("orchestrator/memory")
        os.makedirs(self.memory_path, exist_ok=True)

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
            # 優先嘗試 UTF-8，失敗則嘗試 CP950 (台灣常見)，最後用 replace 避免崩潰
            try:
                out_str = res.stdout.decode('utf-8')
            except UnicodeDecodeError:
                out_str = res.stdout.decode('cp950', errors='replace')
            return json.loads(out_str)
        except subprocess.CalledProcessError as e:
            try:
                err_str = e.stderr.decode('utf-8')
            except UnicodeDecodeError:
                err_str = e.stderr.decode('cp950', errors='replace')
            return {"error": err_str}
        except Exception as e:
            return {"error": str(e)}

    async def run_script(self, script_path: str, input_json: Dict[str, Any]) -> Dict[str, Any]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self.executor, self._run_script_sync, script_path, input_json)

    async def execute_pipeline(self, sid: str, historical_data: List[Dict[str, Any]], fundamental_data: Dict[str, Any], news_data: List[Dict[str, Any]]):
        self.session_id = f"{sid}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        print(f"[*] 啟動 Pipeline: {self.session_id}")

        # --- Tier 1 ---
        print("[1/3] 執行分析師團隊 (Tier 1)...")
        tasks = [
            self.run_script("agents/fundamental_analyst/scripts/analyze.py", {"sid": sid, "data": fundamental_data}),
            self.run_script("agents/technical_analyst/scripts/analyze.py", {"sid": sid, "history": historical_data}),
            self.run_script("agents/news_sentiment_analyst/scripts/analyze.py", {"sid": sid, "news": news_data})
        ]
        reports = await asyncio.gather(*tasks)
        self.results['fundamental'] = reports[0]
        self.results['technical'] = reports[1]
        self.results['sentiment'] = reports[2]

        # --- Tier 2 ---
        print("[2/3] 執行多輪對抗辯論 (Tier 2)...")
        debate_history = []
        bullish_args = []
        bearish_args = []
        
        for r in range(1, 4):
            print(f"  - 第 {r} 輪對抗中...")
            # Bullish Researcher 論點
            bull_arg = await self.run_script(
                "agents/bullish_researcher/scripts/debate.py", 
                {"sid": sid, "reports": self.results, "round": r, "history": debate_history}
            )
            bullish_args.append(bull_arg)
            debate_history.append({"round": r, "agent": "bullish", "content": bull_arg})
            
            # Bearish Researcher 論點
            bear_arg = await self.run_script(
                "agents/bearish_researcher/scripts/debate.py", 
                {"sid": sid, "reports": self.results, "round": r, "history": debate_history}
            )
            bearish_args.append(bear_arg)
            debate_history.append({"round": r, "agent": "bearish", "content": bear_arg})

        # 彙整最終分數與共識
        bull_score = sum(a.get("confidence", 0.5) for a in bullish_args) / 3 * 10
        bear_score = sum(a.get("confidence", 0.5) for a in bearish_args) / 3 * 10
        
        consensus = Stance.HOLD
        if bull_score > bear_score + 1.5 and bull_score > 6:
            consensus = Stance.BUY
        elif bear_score > bull_score + 1.5 and bear_score > 6:
            consensus = Stance.SELL
            
        debate_res = {
            "sid": sid,
            "debate_date": datetime.now().isoformat(),
            "bullish_arguments": bullish_args,
            "bearish_arguments": bearish_args,
            "debate_history": debate_history,
            "final_consensus": consensus,
            "bullish_score": float(bull_score),
            "bearish_score": float(bear_score),
            "fundamental_summary": self.results['fundamental'].get("summary", ""),
            "technical_summary": self.results['technical'].get("summary", ""),
            "sentiment_summary": self.results['sentiment'].get("summary", ""),
            "technical_report": self.results['technical']
        }
        self.results['debate'] = debate_res

        # --- Tier 3 ---
        print("[3/3] 執行交易提案與風險審核 (Tier 3)...")
        # 這裡我們傳入當前價格，模擬盤中環境
        current_price = self.results['technical'].get('current_price', 100.0)
        limit_up = self.results['technical'].get('limit_up_price', current_price * 1.1)
        
        proposal = await self.run_script(
            "agents/trader/scripts/trade.py",
            {
                "sid": sid, 
                "debate": debate_res, 
                "portfolio": {
                    "available_cash": 1000000, 
                    "holdings": {},
                    "current_prices": {sid: current_price}
                }
            }
        )
        self.results['proposal'] = proposal
        
        # 注入限價資訊供風控審核
        proposal['limit_up_price'] = limit_up
        proposal['proposed_price'] = current_price
        
        final_decision = await self.run_script(
            "agents/risk_manager/scripts/audit.py",
            {
                "proposal": proposal,
                "risk_state": {
                    "available_cash": 1000000,
                    "max_position_pct": 25.0,
                    "unsettled_buy_total": 0.0
                }
            }
        )
        self.results['decision'] = final_decision

        # 產出最終 Markdown 報告
        report_path = self.generate_final_report(sid)
        print(f"\n[完成] 投資研究報告已產出: {report_path}")

        # 永續化 Session 狀態至本地 memory
        self.save_session_state()

        print("[+] Pipeline 執行完成。")
        return self.results

    def save_session_state(self):
        """將完整的會話結果存入 orchestrator/memory"""
        state_file = os.path.join(self.memory_path, f"session_{self.session_id}.json")
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False, default=str)
        print(f"[*] Session 狀態已存儲於: {state_file}")

    def generate_final_report(self, sid: str) -> str:
        """生成格式化的 Markdown 投資報告"""
        d = self.results['debate']
        tr = self.results.get('proposal', {})
        ri = self.results.get('decision', {})
        
        report = f"""# TWFinAgents 投資研究報告: {sid}
生成時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 1. 執行摘要 (Executive Summary)
- **最終建議**: {ri.get('status', 'PENDING')}
- **交易行動**: {tr.get('action', 'HOLD')} {tr.get('quantity', 0)} 股
- **建議價位**: {tr.get('proposed_price', 'N/A')}
- **停損/停利**: {tr.get('stop_loss_price', 'N/A')} / {tr.get('take_profit_price', 'N/A')}
- **風險等級**: {tr.get('risk_level', 'MEDIUM')}

## 2. 三輪對抗性辯論紀錄 (Adversarial Debate)
"""
        history = d.get('debate_history', [])
        for i in range(1, 4):
            bull = next((h['content'] for h in history if h['round'] == i and h['agent'] == 'bullish'), {})
            bear = next((h['content'] for h in history if h['round'] == i and h['agent'] == 'bearish'), {})
            report += f"### 第 {i} 輪攻防\n"
            report += f"**[多方層面]**: {bull.get('thesis', 'N/A')}\n"
            report += f"- 關鍵證據: {', '.join(bull.get('key_evidence', [])) if bull.get('key_evidence') else '無'}\n\n"
            report += f"**[空方博弈]**: {bear.get('thesis', 'N/A')}\n"
            report += f"- 關鍵證據: {', '.join(bear.get('key_evidence', [])) if bear.get('key_evidence') else '無'}\n\n"

        report += f"""
## 3. 技術分析細節 (Box & Wave Theory)
- **波浪階段**: {self.results['technical'].get('wave_stage', 'N/A')}
- **箱型區間**: {self.results['technical'].get('box_support', 'N/A')} ~ {self.results['technical'].get('box_resistance', 'N/A')}
- **進場策略**: {self.results['technical'].get('entry_zone', 'N/A')}

## 4. 風控審核意見
- **檢查狀態**: {ri.get('status', 'N/A')}
- **審核備註**: {ri.get('final_rationale', '無')}
"""
        # 獲取名稱
        stock_name = self.results.get('fundamental', {}).get('company_name', sid)
        # 去除可能影響檔名的符號，並清理 sid (移除 .TW)
        clean_sid = sid.replace(".TW", "").replace(".tw", "")
        
        os.makedirs("reports", exist_ok=True)
        date_str = datetime.now().strftime('%Y%m%d')
        filename = f"reports/投資策略報告_{clean_sid}_{stock_name}_{date_str}.md"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(report)
        return filename

if __name__ == "__main__":
    import asyncio
    import argparse

    parser = argparse.ArgumentParser(description="TWFinAgents Orchestrator")
    parser.add_argument("symbol", nargs="?", default="2330.TW", help="Stock symbol (e.g., 2330.TW)")
    parser.add_argument("--real", action="store_true", help="Use real data instead of simulated data")
    args = parser.parse_args()

    sid = args.symbol

    if args.real:
        print(f"[*] 使用真實數據模式，正在抓取 {sid} 的資料...")
        try:
            import yfinance as yf
            ticker = yf.Ticker(sid)
            hist = ticker.history(period="1mo")
            if not hist.empty:
                last_quote = hist.iloc[-1]
                historical = [
                    {"Date": str(date.date()), "Close": float(row['Close']), "Volume": int(row['Volume'])}
                    for date, row in hist.iterrows()
                ]
                current_price = float(last_quote['Close'])
            else:
                historical = []
                current_price = 0.0

            info = ticker.info
            fundamental = {
                "currentPrice": current_price,
                "trailingPE": info.get("trailingPE", 0.0),
                "name": info.get("shortName", sid)
            }
            # 簡單模擬新聞或從 real 獲取
            news_data = info.get("news", [])
            news = [{"title": n.get("title", ""), "sentiment": "Neutral"} for n in news_data[:3]]
            if not news:
                news = [{"title": f"{sid} 最新市場動態", "sentiment": "Neutral"}]

        except ImportError:
            print("[!] 未安裝 yfinance 套件，請執行 `pip install yfinance`。退回模擬數據。")
            args.real = False
        except Exception as e:
            print(f"[!] 抓取真實數據失敗: {e}。退回模擬數據。")
            args.real = False

    if not args.real:
        print("[*] 使用模擬數據模式 (可加上 --real 啟用真實數據)...")
        historical = [{"Date": "2026-04-14", "Close": 2055.0, "Volume": 38000}]
        fundamental = {"currentPrice": 2055.0, "trailingPE": 31.0, "name": "TSMC"}
        news = [{"title": "台積電強勢上攻", "sentiment": "Bullish"}]

    orch = TWFinAgentsOrchestrator()
    asyncio.run(orch.execute_pipeline(sid, historical, fundamental, news))
    
    decision = orch.results.get('decision', {})
    print("\n" + "="*40)
    print(f"標的: {sid}")
    print(f"最終決策: {decision.get('status', 'N/A')}")
    print(f"決策理由: {decision.get('final_rationale', 'N/A')}")
    print("="*40)
