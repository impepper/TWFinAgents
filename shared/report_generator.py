import os
import json
import datetime
import subprocess
from jinja2 import Template, Environment, FileSystemLoader
from shared.models import AnalysisSession
from shared.utils import sanitize_report

class ReportGenerator:
    """
    報告生成器 (Report Generator)
    負責將 AnalysisSession 數據渲染為 Markdown 報告，並支援自動轉為 PDF。
    """

    def __init__(self, templates_dir: str = None):
        if not templates_dir:
            # 預設路徑: shared/templates
            current_dir = os.path.dirname(os.path.abspath(__file__))
            templates_dir = os.path.join(current_dir, "templates")
        
        self.env = Environment(loader=FileSystemLoader(templates_dir))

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
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        content = self.generate_markdown(session)
        date_str = session.metadata.timestamp.split('T')[0].replace("-", "")
        filename = f"投資建議_{session.metadata.ticker}_{date_str}.md"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        
        return filepath

    def save_industry_report(self, ticker: str, industry_name: str, report_content: str, output_dir: str = "reports") -> str:
        """
        生成並儲存產業觀察報告
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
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
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        
        return filepath

    def convert_to_pdf(self, md_path: str) -> str:
        """
        將 Markdown 轉換為 PDF。
        [修正協議]: 在 Antigravity 平台內優先使用原生 MCP 委派標籤。
        """
        if not os.path.exists(md_path):
            return ""
            
        pdf_path = md_path.replace(".md", ".pdf")
        
        # 1. 偵測環境：若在 Antigravity 平台內，使用原生委派標籤
        is_platform = os.getenv("ANTIGRAVITY_ENV") == "true"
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
                # 返回特定格式的標籤，Orchestrator 會將其輸出至終端觸發平台攔截
                return f"[[NATIVE_TOOL_DELEGATE: {json.dumps(delegate_msg, ensure_ascii=False)}]]"
            except Exception as e:
                print(f"[ReportGenerator] Delegate preparation failed: {e}")

        # 2. 本地備援方案 (或在 CLI 模式下執行)
        try:
            print(f"[ReportGenerator] Attempting local PDF conversion for {md_path}...")
            # 優先嘗試執行本地 md2pdf 命令
            result = subprocess.run(["md2pdf", md_path, pdf_path], capture_output=True, text=True)
            if result.returncode == 0:
                print(f"[ReportGenerator] Local PDF successfully created: {pdf_path}")
                return pdf_path
            else:
                # 提示使用者安裝或環境問題
                print(f"[ReportGenerator] Local conversion failed. Error 0x7e (libpango) is common on Windows.")
                print(f"[ReportGenerator] Suggestion: Use Antigravity platform or install GTK+ runtime.")
                return f"[[ERROR: Local PDF conversion failed. Please use Platform mode.]]"
        except Exception as e:
            print(f"[ReportGenerator] Local PDF conversion error: {str(e)}")
            return ""

    def finalize_report(self, filepath: str):
        """
        清理標籤並準備最終輸出
        """
        sanitize_report(filepath)
        print(f"[ReportGenerator] Report finalized and sanitized: {filepath}")

if __name__ == "__main__":
    # 測試代碼略
    pass
