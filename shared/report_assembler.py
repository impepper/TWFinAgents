import os
import json
import logging
import re
import datetime
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class ReportAssembler:
    """
    V2 統一報告組裝器 (ReportAssembler)
    負責管理所有報告類型的 Markdown 生成與 PDF 轉換。
    符合 SKILL.md 嚴格命名與篇幅規範。
    """
    
    def __init__(self, reports_dir: str = "reports", css_path: str = ".pdf_report_style.css"):
        self.reports_dir = Path(reports_dir)
        self.css_path = Path(css_path)
        if not self.reports_dir.exists():
            self.reports_dir.mkdir(parents=True)

    def _sanitize_content(self, text: str) -> str:
        """
        清理 LLM 輸出中的內部標籤與冗餘字元
        例如移除 [Decision Synth] 或 <thought> 類型的標籤
        """
        if not text: return ""
        # 移除 [...] 類型的標籤
        text = re.sub(r'\[.*?\]', '', text)
        # 移除 <...> 類型的標籤
        text = re.sub(r'<.*?>', '', text)
        return text.strip()

    def assemble_investment_report(self, session) -> str:
        """
        [V1] 組裝並生成《投資建議報告》
        """
        from shared.report_generator import ReportGenerator
        gen = ReportGenerator() # 使用 Jinja2 模板
        
        # 清理各 Agent 輸出
        session.tier2_debate.round_1.bull_thesis = self._sanitize_content(session.tier2_debate.round_1.bull_thesis)
        session.tier2_debate.round_1.bear_antithesis = self._sanitize_content(session.tier2_debate.round_1.bear_antithesis)
        session.tier2_debate.round_2.bull_rebuttal = self._sanitize_content(session.tier2_debate.round_2.bull_rebuttal)
        session.tier2_debate.round_2.bear_rebuttal = self._sanitize_content(session.tier2_debate.round_2.bear_rebuttal)
        session.tier3_synthesis.final_decision = self._sanitize_content(session.tier3_synthesis.final_decision)

        md_content = gen.generate_markdown(session)
        
        date_str = datetime.datetime.now().strftime("%Y%m%d")
        filename = f"投資建議_{session.metadata.ticker}_{date_str}.md"
        filepath = self.reports_dir / filename
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(md_content)
            
        return self._prepare_pdf_delegate(filepath)

    def assemble_industry_observation(self, ticker: str, industry_name: str, content: str) -> str:
        """
        [V1] 組裝並生成《產業觀察報告》
        """
        date_str = datetime.datetime.now().strftime("%Y%m%d")
        clean_content = self._sanitize_content(content)
        
        # 簡單模板
        md_content = f"""# 產業觀察報告：{industry_name}
日期：{datetime.datetime.now().strftime("%Y-%m-%d")}
標的代碼：{ticker}

---

## 產業趨勢與動態分析
{clean_content}

---
*本報告由 TWFinAgents 自動生成，僅供參考，不構成投資建議。*
"""
        filename = f"產業觀察_{ticker}_{industry_name}_{date_str}.md"
        filepath = self.reports_dir / filename
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(md_content)
            
        return self._prepare_pdf_delegate(filepath)

    def assemble_potential_report(self, candidates: List[Dict[str, Any]], sectors: Dict[str, List[str]]):
        """
        [V2] 組裝並生成《發現潛力股》報告
        """
        from agents.StrategyAnalyst.report_gen import PotentialReportGenerator
        gen = PotentialReportGenerator(output_dir=str(self.reports_dir))
        md_path = gen.generate(candidates, sectors)
        return self._prepare_pdf_delegate(Path(md_path))

    def _prepare_pdf_delegate(self, md_path: Path) -> str:
        """
        準備 PDF 轉換委派標籤，注入統一 CSS
        """
        if not md_path.exists():
            return ""
            
        pdf_path = md_path.with_suffix(".pdf")
        
        try:
            with open(md_path, "r", encoding="utf-8") as f:
                content = f.read()
            
            # 讀取統一 CSS
            css_content = ""
            if self.css_path.exists():
                with open(self.css_path, "r", encoding="utf-8") as f:
                    css_content = f.read()
            
            delegate_msg = {
                "tool": "md2pdf-mcp_convert_markdown_content_to_pdf",
                "params": {
                    "markdownContent": content,
                    "outputPath": str(pdf_path),
                    "customCss": css_content,
                    "format": "A4",
                    "printBackground": True
                }
            }
            # 返回平台識別標籤
            return f"[[NATIVE_TOOL_DELEGATE: {json.dumps(delegate_msg, ensure_ascii=False)}]]"
        except Exception as e:
            logger.error(f"Failed to prepare PDF delegate: {e}")
            return str(md_path)

# 全域單例
assembler = ReportAssembler()
