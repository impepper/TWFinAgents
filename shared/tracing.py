import os
from datetime import datetime
from typing import Optional
from .models import AnalysisSession

class TracingLogger:
    """
    執行追蹤日誌 (Tracing Logger)
    負責將系統內部的執行過程轉換為人類可讀的 Markdown 軌跡報告。
    """

    def __init__(self, base_dir: str = "reports/Tracing"):
        self.base_dir = base_dir

    def _get_trace_file(self, session_id: str) -> str:
        session_dir = os.path.join(self.base_dir, session_id)
        os.makedirs(session_dir, exist_ok=True)
        return os.path.join(session_dir, "trace_report.md")

    def initialize_trace(self, session: AnalysisSession):
        """
        初始化追蹤報告文件
        """
        if not session.metadata.config.trace:
            return

        path = self._get_trace_file(session.metadata.session_id)
        content = f"""# Tracing Report - Session {session.metadata.session_id}
- **股票代號**: {session.metadata.ticker}
- **開始時間**: {session.metadata.timestamp}
- **執行模型**: {session.metadata.config.model}
- **降級模式**: {'YES' if session.metadata.config.is_fallback else 'NO'}

---

## 執行過程軌跡 (Execution Log)

"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[TracingLogger] Trace initialized: {path}")

    def log_event(self, session_id: str, agent: str, event: str, detail: str = ""):
        """
        記錄一條執行事件
        """
        path = self._get_trace_file(session_id)
        if not os.path.exists(path):
            return

        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"### [{timestamp}] {agent}: {event}\n"
        if detail:
            log_entry += f"```text\n{detail}\n```\n"
        log_entry += "\n"

        with open(path, "a", encoding="utf-8") as f:
            f.write(log_entry)

    def finalize_trace(self, session_id: str, summary: str):
        """
        結束追蹤報告並加入摘要
        """
        path = self._get_trace_file(session_id)
        if not os.path.exists(path):
            return

        content = f"""---
## 執行摘要 (Summary)
{summary}

- **結束時間**: {datetime.now().isoformat()}
"""
        with open(path, "a", encoding="utf-8") as f:
            f.write(content)
        print(f"[TracingLogger] Trace finalized: {path}")
