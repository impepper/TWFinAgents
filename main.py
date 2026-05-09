import asyncio
import sys
import os
from agents.Orchestrator.agent import Orchestrator

async def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <ticker>")
        return
    
    try:
        orchestrator = Orchestrator()
        ticker = sys.argv[1]
        
        # 指定輸出目錄為工作區根目錄的 reports
        output_dir = "c:/My/CodeRepo/TWFinAgents/reports"
        
        print(f"\n[START] Starting analysis pipeline for ticker: {ticker}")
        md_path, ind_path = await orchestrator.run_from_ticker(ticker, output_dir=output_dir)
        
        print(f"\n[DONE] Pipeline execution completed successfully.")
        print(f"Investment Report: {md_path}")
        print(f"Industry Report: {ind_path}")
        
    except Exception as e:
        print(f"\n[ERROR] Pipeline failed: {e}")

if __name__ == "__main__":
    # 設定 PYTHONPATH 確保模組引用正確
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    asyncio.run(main())
