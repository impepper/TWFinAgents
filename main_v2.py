import os
import sys
import logging
from typing import List, Dict, Any

# 設定日誌
logging.basicConfig(level=logging.INFO)

def run_v2_discovery_flow():
    """
    執行 V2 發現潛力股完整流水線
    SA (掃描) -> IR (分析) -> Assembler (報告)
    """
    print("\n" + "="*50)
    print("TWFinAgents V2: Potential Discovery Flow")
    print("="*50)
    
    try:
        # 1. 載入組件
        from strategies.turnaround_strategy import TurnaroundStrategy
        from agents.IndustryResearcher.v2.researcher import IndustryResearcherV2
        from shared.report_assembler import assembler
        
        # 2. SA 掃描 (使用轉機股策略)
        print("\n[Step 1] StrategyAnalyst scanning market...")
        ts = TurnaroundStrategy()
        candidates = ts.filter(None)
        print(f" -> Found {len(candidates)} candidates.")
        
        # 3. IR 分析 (板塊挖掘)
        print("\n[Step 2] IndustryResearcher mining sector patterns...")
        ir = IndustryResearcherV2()
        sectors = ir.analyze_candidates(candidates)
        
        # 4. Assembler 生成報告 (含 PDF 委派標籤)
        print("\n[Step 3] Assembling final discovery report...")
        delegate_tag = assembler.assemble_potential_report(candidates, sectors)
        
        print("\n" + "="*50)
        print("[SUCCESS] Discovery flow completed.")
        print(f"Report Delegate Tag:\n{delegate_tag}")
        print("="*50)
        
    except Exception as e:
        print(f"\n[ERROR] Discovery flow failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # 設定環境變數確保路徑正確
    sys.path.append("c:/My/CodeRepo/TWFinAgents/TWFinAgents-Skill")
    run_v2_discovery_flow()
