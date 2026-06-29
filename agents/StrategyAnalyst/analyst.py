import logging
import time
import importlib
import sys
from pathlib import Path

# 強制將專案根目錄加入路徑
ROOT = Path("c:/My/CodeRepo/TWFinAgents/TWFinAgents-Skill")
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

# 繞過 shared.__init__ 的導包衝突，直接導入具體模組
from shared.storage import storage
from shared.data_gateway import gateway

logger = logging.getLogger(__name__)

class StrategyAnalyst:
    def __init__(self):
        self.gateway = gateway
        self.storage = storage

    def load_strategy(self, strategy_module: str, class_name: str):
        # 動態載入
        module = importlib.import_module(f"strategies.{strategy_module}")
        strategy_class = getattr(module, class_name)
        return strategy_class()

    def run_scan(self, strategy) -> list:
        print(f"[*] Starting scan with strategy: {strategy.name}")
        candidates = strategy.filter(self.gateway)
        
        # 記錄至 SQLite
        session_id = f"SCAN_{strategy.name}_{int(time.time())}"
        self.storage.record_trace(session_id, "StrategyAnalyst", f"Executed {strategy.name}", str(candidates))
        
        for symbol in candidates:
            self.storage.record_insight(symbol, f"Selected by {strategy.name}", ["SA_SCAN", strategy.name])
            
        return candidates

if __name__ == '__main__':
    sa = StrategyAnalyst()
    # 載入獨立檔案中的策略
    turnaround = sa.load_strategy("turnaround_strategy", "TurnaroundStrategy")
    results = sa.run_scan(turnaround)
    print(f"\n[OK] Scan complete! Candidates found: {results}")
