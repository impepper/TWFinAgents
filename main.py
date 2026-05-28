import sys
import asyncio

# Fix Windows console encoding issues for unicode and emojis
if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

from agents.Orchestrator.agent import Orchestrator

async def main():
    """
    TWFinAgents 統一入口
    用法: 
    - python main.py 2330 (V1 個股研究)
    - python main.py scan (V2 市場掃描)
    """
    orc = Orchestrator()
    
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg.lower() == "scan":
            await orc.dispatch(mode="scan")
        else:
            # 假設為股票代號
            await orc.dispatch(ticker=arg)
    else:
        # 預設執行 V2 掃描
        await orc.dispatch(mode="scan")

if __name__ == "__main__":
    asyncio.run(main())
