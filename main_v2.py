import os
import sys
import io
import logging

# 強制設定標準輸出與錯誤輸出為 utf-8，避免 Windows cmd/PowerShell 下 cp950 編碼錯誤
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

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
        from agents.SectorAnalyst.researcher import SectorAnalyst
        from shared.report_generator import generator
        
        # 2. SA 掃描 (使用轉機股策略)
        print("\n[Step 1] StrategyAnalyst scanning market...")
        ts = TurnaroundStrategy()
        candidates = ts.filter(None)
        print(f" -> Found {len(candidates)} candidates.")
        
        # 3. SectorAnalyst 分析 (板塊挖掘)
        print("\n[Step 2] SectorAnalyst mining sector patterns...")
        ir = SectorAnalyst()
        sectors = ir.analyze_candidates(candidates)
        
        # 4. Generator 生成報告 (含 PDF 委派標籤)
        print("\n[Step 3] Assembling final discovery report...")
        delegate_tag = generator.assemble_potential_report(candidates, sectors)
        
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
