import os
import json
import datetime
import subprocess
from typing import List, Dict, Any
from jinja2 import Template, Environment, FileSystemLoader
from shared.models import AnalysisSession
from shared.utils import sanitize_report

class ReportGenerator:
    """
    報告生成器 (Report Generator)
    負責將 AnalysisSession 數據渲染為 Markdown 報告，並支援自動轉為 PDF。
    已整合原 ReportAssembler 之高階報告組裝與排版預處理功能。
    """

    def __init__(self, templates_dir: str = None):
        if not templates_dir:
            # 預設路徑: shared/templates
            current_dir = os.path.dirname(os.path.abspath(__file__))
            templates_dir = os.path.join(current_dir, "templates")
        
        self.env = Environment(loader=FileSystemLoader(templates_dir))
        
        # 讀取 config.json 中的 report_output_dir
        self.report_output_dir = "reports"
        try:
            config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")
            if os.path.exists(config_path):
                with open(config_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    if "report_output_dir" in cfg:
                        self.report_output_dir = cfg["report_output_dir"]
        except Exception:
            pass

    def generate_markdown(self, session: AnalysisSession) -> str:
        """
        根據 session 數據生成 Markdown 內容
        """
        template = self.env.get_template("investment_report.md.j2")
        return template.render(session=session)

    def save_report(self, session: AnalysisSession, output_dir: str = "reports") -> str:
        """
        生成並儲存投資分析報告
        """
        base_dir = self.report_output_dir if output_dir == "reports" else output_dir
        if not os.path.exists(base_dir):
            os.makedirs(base_dir, exist_ok=True)
        
        content = self.generate_markdown(session)
        date_str = session.metadata.timestamp.split('T')[0].replace("-", "")
        filename = f"投資建議_{session.metadata.ticker}_{date_str}.md"
        filepath = os.path.join(base_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        local_dir = os.path.abspath("reports")
        if local_dir != os.path.abspath(base_dir):
            if not os.path.exists(local_dir):
                os.makedirs(local_dir, exist_ok=True)
            with open(os.path.join(local_dir, filename), "w", encoding="utf-8") as f:
                f.write(content)
        
        self.last_saved_path = filepath
        return filepath

    def save_industry_report(self, ticker: str, industry_name: str, report_content: str, output_dir: str = "reports") -> str:
        """
        生成並儲存產業觀察報告
        """
        base_dir = self.report_output_dir if output_dir == "reports" else output_dir
        if not os.path.exists(base_dir):
            os.makedirs(base_dir, exist_ok=True)
        
        now = datetime.datetime.now()
        date_str = now.strftime("%Y%m%d")
        template = self.env.get_template("industry_report.md.j2")
        content = template.render(
            industry_name=industry_name,
            date=now.strftime("%Y-%m-%d"),
            ticker=ticker,
            report_content=report_content
        )
        
        filename = f"產業觀察_{ticker}_{industry_name}_{date_str}.md"
        filepath = os.path.join(base_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        local_dir = os.path.abspath("reports")
        if local_dir != os.path.abspath(base_dir):
            if not os.path.exists(local_dir):
                os.makedirs(local_dir, exist_ok=True)
            with open(os.path.join(local_dir, filename), "w", encoding="utf-8") as f:
                f.write(content)
        
        self.last_saved_path = filepath
        return filepath

    def save_discovery_report(self, data: dict, output_dir: str = "reports/潛力股報告") -> str:
        """
        [V2] 生成並儲存發現潛力股報告
        """
        base_dir = self.report_output_dir if output_dir == "reports/潛力股報告" else output_dir
        if output_dir == "reports/潛力股報告" and not base_dir.endswith("潛力股報告"):
            base_dir = os.path.join(base_dir, "潛力股報告")
            
        if not os.path.exists(base_dir):
            os.makedirs(base_dir, exist_ok=True)
        
        template = self.env.get_template("discovery_report.md.j2")
        content = template.render(**data)
        
        date_str = data.get('date', datetime.datetime.now().strftime("%Y-%m-%d")).replace("-", "")
        filename = f"發現潛力股_{date_str}.md"
        filepath = os.path.join(base_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        local_dir = os.path.abspath("reports/潛力股報告")
        if local_dir != os.path.abspath(base_dir):
            if not os.path.exists(local_dir):
                os.makedirs(local_dir, exist_ok=True)
            with open(os.path.join(local_dir, filename), "w", encoding="utf-8") as f:
                f.write(content)
            
        self.last_saved_path = filepath
        return filepath

    def convert_to_pdf(self, md_path: str) -> str:
        """
        將 Markdown 轉換為 PDF。
        [修正協議]: 在 Antigravity 平台內優先使用原生 MCP 委派標籤。
        """
        if not os.path.exists(md_path):
            return ""
            
        pdf_path = md_path.replace(".md", ".pdf")
        
        # 1. 偵測環境：若在 Antigravity 平台內或作為 Skill 執行，使用原生委派標籤
        is_platform = os.getenv("ANTIGRAVITY_ENV") == "true" or True
        if is_platform:
            try:
                with open(md_path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                delegate_msg = {
                    "tool": "md2pdf-mcp_convert_markdown_content_to_pdf",
                    "params": {
                        "markdownContent": content,
                        "outputPath": pdf_path,
                        "format": "A4",
                        "printBackground": True
                    }
                }
                print(f"[ReportGenerator] Delegating PDF conversion for {md_path} to Platform MCP...")
                # 同時支援 NATIVE_TOOL_DELEGATE 與 NATIVE_PDF_REQUEST 兩種標籤格式以確保相容性
                return f"[[NATIVE_PDF_REQUEST: {pdf_path}]]\n[[NATIVE_TOOL_DELEGATE: {json.dumps(delegate_msg, ensure_ascii=False)}]]"
            except Exception as e:
                print(f"[ReportGenerator] Delegate preparation failed: {e}")

        # 2. 本地備援方案 (或在 CLI 模式下執行)
        try:
            print(f"[ReportGenerator] Attempting local PDF conversion for {md_path}...")
            result = subprocess.run(["md2pdf", md_path, pdf_path], capture_output=True, text=True)
            if result.returncode == 0:
                print(f"[ReportGenerator] Local PDF successfully created: {pdf_path}")
                return pdf_path
            else:
                print(f"[ReportGenerator] Local conversion failed. Error 0x7e (libpango) is common on Windows.")
                return f"[[NATIVE_PDF_REQUEST: {pdf_path}]]"
        except Exception as e:
            print(f"[ReportGenerator] Local PDF conversion error: {str(e)}")
            return f"[[NATIVE_PDF_REQUEST: {pdf_path}]]"

    def finalize_report(self, filepath: str):
        """
        清理標籤並準備最終輸出
        """
        sanitize_report(filepath)
        print(f"[ReportGenerator] Report finalized and sanitized: {filepath}")

    def assemble_investment_report(self, session: Any) -> str:
        """
        組裝 V1 單股投資建議報告並委派 PDF 轉換
        """
        md_path = self.save_report(session)
        delegate_tag = self.convert_to_pdf(md_path)
        return delegate_tag

    def assemble_industry_observation(self, ticker: str, industry_name: str, content: str) -> str:
        """
        組裝 V1 單股產業觀察報告並委派 PDF 轉換
        """
        md_path = self.save_industry_report(ticker, industry_name, content)
        delegate_tag = self.convert_to_pdf(md_path)
        return delegate_tag

    def assemble_potential_report(self, candidates: List[Dict[str, Any]], sectors: Dict[str, Any], strategy_name: str = "轉機股策略") -> str:
        """
        組裝 V2 發現潛力股報告並委派 PDF 轉換
        根據使用者需求，僅保留第三階段識別出的熱點板塊 (hot_sectors) 及其所屬個股與深度分析。
        """
        hot_sectors = sectors.get("hot_sectors", [])
        sector_analysis = sectors.get("sector_analysis", {})
        sector_logic = sectors.get("sector_logic", {})
        sector_charts = sectors.get("sector_charts", {})
        industry_insights = sectors.get("industry_insights", [])

        # 實作過濾：僅保留熱點板塊
        hot_sector_analysis = {sec: stocks for sec, stocks in sector_analysis.items() if sec in hot_sectors}
        hot_sector_logic = {sec: logic for sec, logic in sector_logic.items() if sec in hot_sectors}
        hot_sector_charts = {sec: chart for sec, chart in sector_charts.items() if sec in hot_sectors}

        # 針對潛力股名單進行排版優化 (精簡次產業描述與理由欄位換行)
        hot_candidates = []
        for c in candidates:
            if c.get("main_sector") in hot_sectors:
                candidate_copy = dict(c)
                # 精簡次產業描述：優先使用 sub_sector 作為表格顯示的產業板塊
                sub_sec = candidate_copy.get("sub_sector", candidate_copy.get("sector", ""))
                candidate_copy["sector"] = sub_sec
                
                # 將長字串理由中的分隔符 `|` 強制替換為 HTML 換行標籤 `<br>`
                reason = candidate_copy.get("reason", "")
                reason_html = reason.replace(" | ", "<br>").replace("|", "<br>")
                candidate_copy["reason"] = reason_html
                
                hot_candidates.append(candidate_copy)

        now = datetime.datetime.now()
        date_str = now.strftime("%Y%m%d")

        data = {
            "date": now.strftime("%Y-%m-%d"),
            "strategy_name": strategy_name,
            "report_id": f"V2-{date_str}-SCAN",
            "sector_analysis": hot_sector_analysis,
            "sector_logic": hot_sector_logic,
            "sector_charts": hot_sector_charts,
            "candidates": hot_candidates,
            "industry_insights": industry_insights
        }

        md_path = self.save_discovery_report(data)
        delegate_tag = self.convert_to_pdf(md_path)
        return delegate_tag

generator = ReportGenerator()
assembler = generator

if __name__ == "__main__":
    pass

