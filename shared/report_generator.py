import os
import re
import json
import datetime
import subprocess
from typing import List, Dict, Any
from jinja2 import Template, Environment, FileSystemLoader
from shared.models import AnalysisSession
from shared.utils import sanitize_report
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

def clean_text(text: str) -> str:
    """清理文字中的 HTML 標籤與不必要換行，以防 Excel 損壞"""
    if not text:
        return ""
    # 去除 HTML 標籤
    text = re.sub(r'<[^>]+>', '', text)
    # 去除多餘換行
    text = text.replace('\r', '').replace('\n', ' ')
    return text.strip()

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
        filename = f"投資策略_{session.metadata.ticker}_{session.metadata.company_name}_{date_str}.md"
        filepath = os.path.join(base_dir, filename)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        local_dir = os.path.abspath("reports")
        if local_dir != os.path.abspath(base_dir):
            if not os.path.exists(local_dir):
                os.makedirs(local_dir, exist_ok=True)
            with open(os.path.join(local_dir, filename), "w", encoding="utf-8") as f:
                f.write(content)
        
        # 自動將策略報告資訊填入彙整 Excel 之中
        try:
            self.append_to_excel_report(session)
        except Exception as e:
            print(f"[ReportGenerator] Failed to log report to Excel: {e}")
        
        self.last_saved_path = filepath
        return filepath

    def append_to_excel_report(self, session: AnalysisSession):
        """
        自動將 AnalysisSession 重要數據追加到投資策略報告清點彙整.xlsx 之中
        """
        excel_path = os.path.join(self.report_output_dir, "投資策略報告清點彙整.xlsx")
        
        # 確保 reports 目錄存在
        os.makedirs(os.path.dirname(excel_path), exist_ok=True)
        
        # 若 Excel 檔案不存在，建立新的一個並加入表頭
        headers = [
            "股票代號", "公司名稱", "市場別", "報告日期", 
            "投資建議摘要（100字內）", "投資評分", "最新價格", 
            "建議進場價", "目標價 TP1", "目標價 TP2", "停損價 (SL) ", 
            "投資建議", "風險等級", "報告製作日期"
        ]
        
        if not os.path.exists(excel_path):
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "投資策略報告彙整"
            ws.views.sheetView[0].showGridLines = True
            
            # 設定表頭
            font_header = Font(name="微軟正黑體", size=11, bold=True, color="FFFFFF")
            fill_header = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
            align_center = Alignment(horizontal="center", vertical="center")
            border_thin = Border(
                left=Side(style='thin', color='D9D9D9'),
                right=Side(style='thin', color='D9D9D9'),
                top=Side(style='thin', color='D9D9D9'),
                bottom=Side(style='thin', color='D9D9D9')
            )
            ws.append(headers)
            for col_num in range(1, len(headers) + 1):
                cell = ws.cell(row=1, column=col_num)
                cell.font = font_header
                cell.fill = fill_header
                cell.alignment = align_center
                cell.border = border_thin
            ws.row_dimensions[1].height = 28
            
            # 設定欄寬
            column_widths = {
                1: 12, 2: 15, 3: 14, 4: 16, 5: 50, 6: 12, 
                7: 18, 8: 18, 9: 18, 10: 18, 11: 16, 12: 18, 13: 16, 14: 26
            }
            for col_idx, width in column_widths.items():
                from openpyxl.utils import get_column_letter
                ws.column_dimensions[get_column_letter(col_idx)].width = width
            wb.save(excel_path)
        
        # 載入 Excel 進行追加
        wb = openpyxl.load_workbook(excel_path)
        ws = wb.active
        
        # 欄位資料擷取與防呆處理
        trader = session.tier3_synthesis.trader
        risk = session.tier3_synthesis.risk_manager
        
        ticker = session.metadata.ticker
        company_name = session.metadata.company_name
        market = "US" if not ticker.isdigit() else "TW"
        
        # 報告日期
        report_date = session.metadata.price_date
        if not report_date:
            report_date = session.metadata.timestamp.split('T')[0]
            
        # 摘要
        summary = trader.logic_summary
        if not summary:
            summary = "無"
        summary = clean_text(summary)
        if len(summary) > 95:
            summary = summary[:95] + "..."
            
        score = trader.investment_score
        current_price = session.metadata.current_price
        entry_price = trader.entry_price
        tp1 = trader.target_price
        tp2 = "無" # 預設無，後續若 session 支援再升級
        sl = trader.stop_loss
        recommendation = trader.recommendation
        risk_level = risk.risk_level
        created_date = session.metadata.timestamp
        
        rec_data = {
            "股票代號": ticker,
            "公司名稱": company_name,
            "市場別": market,
            "報告日期": report_date,
            "投資建議摘要（100字內）": summary,
            "投資評分": score,
            "最新價格": current_price,
            "建議進場價": entry_price,
            "目標價 TP1": tp1,
            "目標價 TP2": tp2,
            "停損價 (SL) ": sl,
            "投資建議": recommendation,
            "風險等級": risk_level,
            "報告製作日期": created_date
        }
        
        curr_row = 2
        while ws.cell(row=curr_row, column=1).value is not None:
            curr_row += 1
        ws.row_dimensions[curr_row].height = 45
        
        font_body = Font(name="微軟正黑體", size=10)
        align_center = Alignment(horizontal="center", vertical="center")
        align_left = Alignment(horizontal="left", vertical="center", wrap_text=True)
        align_right = Alignment(horizontal="right", vertical="center")
        border_thin = Border(
            left=Side(style='thin', color='D9D9D9'),
            right=Side(style='thin', color='D9D9D9'),
            top=Side(style='thin', color='D9D9D9'),
            bottom=Side(style='thin', color='D9D9D9')
        )
        
        for col_idx, key in enumerate(headers, start=1):
            val = rec_data.get(key, "")
            cell = ws.cell(row=curr_row, column=col_idx, value=val)
            cell.border = border_thin
            cell.font = font_body
            
            # 根據欄位設定對齊
            if key in ["股票代號", "公司名稱", "市場別", "報告日期", "投資建議", "風險等級", "報告製作日期"]:
                cell.alignment = align_center
            elif key in ["投資建議摘要（100字內）"]:
                cell.alignment = align_left
            elif key in ["最新價格", "建議進場價", "目標價 TP1", "目標價 TP2", "停損價 (SL) "]:
                if isinstance(val, (int, float)):
                    cell.alignment = align_right
                    cell.number_format = '#,##0.00'
                else:
                    cell.alignment = align_center
            elif key in ["投資評分"]:
                cell.alignment = align_center
                
        wb.save(excel_path)
        print(f"[ReportGenerator] Logged session for {ticker} ({company_name}) to Excel at row {curr_row}.")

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
        [修正協議]: 優先使用本地 md2pdf-mermaid 轉換以支援 Mermaid 渲染，失敗時 Fallback 至平台委派標籤。
        """
        if not os.path.exists(md_path):
            return ""
            
        pdf_path = md_path.replace(".md", ".pdf")
        
        # 1. 優先使用本地 md2pdf (HTML/Chromium 引擎) 以完美支援 Mermaid 繪圖
        try:
            print(f"[ReportGenerator] Attempting local PDF conversion with md2pdf-mermaid for {md_path}...")
            # windows 下路徑標準化，避免路徑斜線問題
            norm_md = os.path.normpath(md_path)
            norm_pdf = os.path.normpath(pdf_path)
            cmd = ["md2pdf", norm_md, "-o", norm_pdf, "--engine", "html"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                print(f"[ReportGenerator] Local PDF successfully created with Mermaid support: {pdf_path}")
                return f"[[NATIVE_PDF_REQUEST: {pdf_path}]]"
            else:
                print(f"[ReportGenerator] Local md2pdf failed. Return code: {result.returncode}")
                print(f"Stdout: {result.stdout}\nStderr: {result.stderr}")
        except Exception as e:
            print(f"[ReportGenerator] Local md2pdf execution error: {str(e)}")

        # 2. 備援方案：使用 Antigravity 平台原生 MCP 委派標籤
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

