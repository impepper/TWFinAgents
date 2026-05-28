import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

# 設定日誌
logger = logging.getLogger(__name__)

class StorageManager:
    def __init__(self, db_path: str = "storage.db"):
        self.db_path = Path(db_path)
        self._initialize_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _initialize_db(self):
        with self._get_connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS insight_memory (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol VARCHAR(10) NOT NULL, content TEXT NOT NULL, tags TEXT, weight FLOAT DEFAULT 1.0, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)")
            conn.execute("CREATE TABLE IF NOT EXISTS analysis_traces (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id VARCHAR(50) NOT NULL, agent_role VARCHAR(30) NOT NULL, process TEXT, result TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)")
            conn.execute("CREATE TABLE IF NOT EXISTS rate_limit_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, service VARCHAR(20) NOT NULL, endpoint VARCHAR(50), timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)")
            conn.execute("CREATE TABLE IF NOT EXISTS metrics_cache (symbol VARCHAR(10) PRIMARY KEY, data TEXT NOT NULL, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)")
            conn.commit()

    def record_insight(self, symbol: str, content: str, tags: List[str] = None, weight: float = 1.0):
        with self._get_connection() as conn:
            conn.execute("INSERT INTO insight_memory (symbol, content, tags, weight) VALUES (?, ?, ?, ?)", (symbol, content, json.dumps(tags or []), weight))
            conn.commit()

    def log_request(self, service: str, endpoint: str = None):
        with self._get_connection() as conn:
            conn.execute("INSERT INTO rate_limit_logs (service, endpoint) VALUES (?, ?)", (service, endpoint))
            conn.commit()

    def get_request_count(self, service: str, seconds_ago: int = 3600) -> int:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM rate_limit_logs WHERE service = ? AND timestamp > datetime('now', '-' || ? || ' seconds')", (service, seconds_ago))
            return cursor.fetchone()[0]

    def record_trace(self, session_id: str, agent_role: str, process: str, result: str = None):
        with self._get_connection() as conn:
            conn.execute("INSERT INTO analysis_traces (session_id, agent_role, process, result) VALUES (?, ?, ?, ?)", (session_id, agent_role, process, result))
            conn.commit()

# 單例模式供全域使用
storage = StorageManager()
