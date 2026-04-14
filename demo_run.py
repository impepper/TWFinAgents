import asyncio
import os
import sys
import json
from datetime import datetime

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))
from orchestrator.orchestrator import TWFinAgentsOrchestrator

async def main():
    print("🚀 啟動 TWFinAgents 台股多智能體系統 - 最終驗證 Demo")
    print("-" * 50)
    
    sid = "2330.TW"
    orchestrator = TWFinAgentsOrchestrator()
    
    # 這裡我們模擬從 MCP 獲取的真實數據 (基於剛才的收集)
    historical_data = [
        {"Date": "2026-04-10", "Close": 1980.0, "Volume": 45000},
        {"Date": "2026-04-13", "Close": 2010.0, "Volume": 42000},
        {"Date": "2026-04-14", "Close": 2055.0, "Volume": 38857}
    ]
    
    fundamental_data = {
        "symbol": "2330.TW",
        "trailingEps": 66.41,
        "trailingPE": 31.0,
        "forwardPE": 18.1,
        "roe": 35.06,
        "revenueGrowth": 0.205,
        "earningsGrowth": 0.35,
        "currentPrice": 2055.0,
        "name": "台灣積體電路製造 (TSMC)"
    }
    
    news_data = [
        {"title": "台積電法說會前夕，大摩上調目標價至 2800 元，重申強烈買進", "sentiment": "Bullish"},
        {"title": "AI 晶片需求進入瘋狂期，CoWoS 產能預計 2026 翻倍", "sentiment": "Bullish"},
        {"title": "3奈米良率大幅超預期，iPhone 18 訂單已提前鎖定", "sentiment": "Bullish"}
    ]
    
    # 執行完整 Pipeline
    results = await orchestrator.execute_pipeline(sid, historical_data, fundamental_data, news_data)
    
    # 偵錯：列印完整結果 (可選)
    # print(json.dumps(results, indent=2, ensure_ascii=False))
    
    decision = results.get('decision', {})
    proposal = results.get('proposal', {})
    
    print("-" * 50)
    print("📈 最終決策結果：")
    print(f"標的：{sid}")
    print(f"狀態：[{decision.get('status', 'N/A')}]")
    if decision.get('rejection_reasons'):
        print(f"風控原因：{', '.join(decision['rejection_reasons'])}")
    
    print(f"建議：{proposal.get('action', 'N/A')} {proposal.get('quantity', 0)} 股")
    print(f"分配比例：{proposal.get('capital_allocation_pct', 0.0)}%")
    print(f"核心邏輯：{proposal.get('rationale', 'N/A')}")
    print(f"詳細理由: {decision.get('final_rationale', 'N/A')}")
    print("-" * 50)
    print("✅ Demo 執行完成")

if __name__ == "__main__":
    asyncio.run(main())
