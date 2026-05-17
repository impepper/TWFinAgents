import os
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
from jinja2 import Template
from shared.storage import storage

logger = logging.getLogger(__name__)

class PotentialReportGenerator:
    """
    V2 專屬報告生成器：使用 Jinja2 模板產出《發現潛力股_YYYYMMDD》
    """
    
    def __init__(self, output_dir: str = "reports", template_path: str = "shared/templates/discovery_report.md.j2"):
        self.output_dir = Path(output_dir)
        self.template_path = Path(template_path)
        if not self.output_dir.exists():
            self.output_dir.mkdir(parents=True)

    def generate(self, candidates: List[Dict[str, Any]], sector_analysis: Dict[str, List[str]], strategy_name: str = "轉機股策略"):
        """
        使用 Jinja2 模板生成 Markdown 報告
        """
        date_str = datetime.now().strftime("%Y%m%d")
        file_name = f"發現潛力股_{date_str}.md"
        file_path = self.output_dir / file_name
        
        # 準備模板數據
        data = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "strategy_name": strategy_name,
            "report_id": f"V2-{date_str}-SCAN",
            "sector_analysis": sector_analysis,
            "sector_logic": {
                "電腦設備/AI伺服器": "CSP 資本支出維持高檔，GPU 模組與散熱元件需求持續擴張。",
                "航運/貨櫃": "紅海局勢導致繞道成本增加，支撐運價高位震盪。",
                "電子零組件/載板": "AI 晶片封裝帶動高階載板需求觸底回升。"
            },
            "candidates": candidates,
            "industry_insights": [
                {
                    "title": "AI 基礎設施板塊的群聚效應",
                    "driver": "大語言模型訓練需求轉向邊緣運算 (Edge AI)",
                    "observation": "代工廠與零件廠同步出現量價齊揚，顯示下游拉貨動能強勁。",
                    "risk": "零組件缺料可能導致出貨時程遞延。"
                }
            ]
        }
        
        # 讀取並渲染模板
        if not self.template_path.exists():
            raise FileNotFoundError(f"Template not found at {self.template_path}")
            
        with open(self.template_path, "r", encoding="utf-8") as f:
            template = Template(f.read())
            
        rendered_content = template.render(**data)
        
        # 寫入檔案
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(rendered_content)
            
        # 記錄至 SQLite
        storage.record_trace(
            session_id=f"REPORT_{date_str}",
            agent_role="PotentialReportGenerator",
            process=f"Generated templated report for {len(candidates)} stocks.",
            result=str(file_path)
        )
        
        return file_path

if __name__ == '__main__':
    import sys
    sys.path.append("c:/My/CodeRepo/TWFinAgents/TWFinAgents-Skill")
    
    from strategies.turnaround_strategy import TurnaroundStrategy
    from agents.IndustryResearcher.v2.researcher import IndustryResearcherV2
    
    ts = TurnaroundStrategy()
    candidates = ts.filter(None)
    ir = IndustryResearcherV2()
    sectors = ir.analyze_candidates(candidates)
    
    gen = PotentialReportGenerator()
    md_path = gen.generate(candidates, sectors)
    print(f"\n[OK] Templated report generated at: {md_path}")
