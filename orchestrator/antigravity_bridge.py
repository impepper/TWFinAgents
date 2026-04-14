import os
import sys
import json
import asyncio
from typing import Dict, Any, List

# Add parent directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../")))
from orchestrator.orchestrator import TWFinAgentsOrchestrator

class AntigravityBridge:
    """
    Bridge between Antigravity Assistant and TWFinAgents Orchestrator.
    Handles data retrieval via MCP tools (simulated in scripts for stand-alone run or passed in).
    """
    def __init__(self):
        self.orch = TWFinAgentsOrchestrator()

    async def run_analysis(self, sid: str, data_bundle: Dict[str, Any]):
        """
        Executes the pipeline with real data passed from Antigravity.
        """
        historical = data_bundle.get("history", [])
        fundamental = data_bundle.get("fundamental", {})
        news = data_bundle.get("news", [])
        
        results = await self.orch.execute_pipeline(sid, historical, fundamental, news)
        return results

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python antigravity_bridge.py <sid> <json_data_file>")
        sys.exit(1)
        
    sid = sys.argv[1]
    data_file = sys.argv[2]
    
    with open(data_file, 'r', encoding='utf-8') as f:
        data_bundle = json.load(f)
        
    bridge = AntigravityBridge()
    results = asyncio.run(bridge.run_analysis(sid, data_bundle))
    
    # Output the final result as JSON for the assistant to parse and display
    print(json.dumps(results, ensure_ascii=False, indent=2))
