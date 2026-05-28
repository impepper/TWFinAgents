import os
import sys
import re
import uuid
import queue
import logging
import threading
import subprocess
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException, status, BackgroundTasks
from pydantic import BaseModel, Field

# 強制設定標準輸出與錯誤輸出為 utf-8
import io
if sys.platform.startswith("win"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("server")

# 建立 FastAPI 實例
app = FastAPI(
    title="TWFinAgents Webhook Server",
    description="V3 任務監聽與沙盒隔離執行服務",
    version="3.0"
)

# 任務狀態資料庫 (記憶體儲存)
tasks_db: Dict[str, Dict[str, Any]] = {}
task_queue: queue.Queue = queue.Queue()

# 定義請求模型
class AnalyzeRequest(BaseModel):
    ticker: str = Field(..., description="股票代號，例如 2330 或 AAPL", min_length=1)

class TaskStatusResponse(BaseModel):
    task_id: str
    ticker: str
    status: str
    log_file: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None

# 正則表達式防注入：僅允許英文字母、數字、以及點
TICKER_PATTERN = re.compile(r"^[A-Za-z0-9\.]+$")

# 建立必要的目錄
LOGS_DIR = os.path.join("reports", "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

def worker_loop():
    """
    背景任務消費者：確保串行（併發數 = 1）執行子進程任務
    """
    logger.info("Background Worker Thread started.")
    while True:
        try:
            task_id = task_queue.get()
            if task_id is None:
                break
                
            task = tasks_db.get(task_id)
            if not task:
                task_queue.task_done()
                continue
                
            ticker = task["ticker"]
            task["status"] = "running"
            logger.info(f"Task {task_id} ({ticker}) starts execution.")
            
            # 建立日誌檔案
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_filename = f"{ticker}_{timestamp_str}.log"
            log_filepath = os.path.join(LOGS_DIR, log_filename)
            task["log_file"] = log_filepath
            
            try:
                # 使用 subprocess.Popen 啟動沙盒，禁止 shell=True 以防注入
                # 使用 sys.executable 呼叫目前的 Python 解釋器，執行 main.py
                with open(log_filepath, "w", encoding="utf-8") as log_f:
                    process = subprocess.Popen(
                        [sys.executable, "main.py", ticker],
                        shell=False,
                        stdout=log_f,
                        stderr=log_f,
                        text=True
                    )
                    
                    # 同步等待子進程結束
                    process.wait()
                    
                    if process.returncode == 0:
                        task["status"] = "completed"
                        logger.info(f"Task {task_id} ({ticker}) completed successfully.")
                    else:
                        task["status"] = "failed"
                        logger.error(f"Task {task_id} ({ticker}) failed with return code {process.returncode}.")
            except Exception as ex:
                task["status"] = "failed"
                logger.error(f"Error executing subprocess for task {task_id}: {ex}")
                # 寫入異常訊息至日誌
                with open(log_filepath, "a", encoding="utf-8") as log_f:
                    log_f.write(f"\n[Execution Exception]\n{ex}\n")
            finally:
                task["completed_at"] = datetime.now().isoformat()
                task_queue.task_done()
                
        except Exception as e:
            logger.error(f"Error in worker loop: {e}")

# 啟動背景 Worker 執行緒
worker_thread = threading.Thread(target=worker_loop, daemon=True)
worker_thread.start()

@app.post("/webhook/analyze", status_code=status.HTTP_202_ACCEPTED)
async def analyze_stock(request: AnalyzeRequest):
    """
    接收分析請求並排入任務佇列。
    驗證輸入 ticker 安全性，防範命令注入。
    """
    ticker = request.ticker.strip()
    
    # 防注入安全性檢查
    if not TICKER_PATTERN.match(ticker):
        logger.warning(f"Rejected malicious ticker attempt: {ticker}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="無效的股票代碼格式。僅允許大小寫英文字母、數字以及點號(.)，禁止特殊字元或空格。"
        )
    
    # 產生唯一的任務 ID
    task_id = str(uuid.uuid4())
    
    task_info = {
        "task_id": task_id,
        "ticker": ticker,
        "status": "pending",
        "log_file": None,
        "created_at": datetime.now().isoformat(),
        "completed_at": None
    }
    
    # 儲存至記憶體資料庫
    tasks_db[task_id] = task_info
    
    # 排入佇列
    task_queue.put(task_id)
    logger.info(f"Queued task {task_id} for ticker {ticker}.")
    
    return {
        "task_id": task_id,
        "ticker": ticker,
        "status": "pending",
        "message": "任務已成功接收並排入序列，將循序非同步執行。"
    }

@app.get("/webhook/status", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """
    查詢特定任務的執行狀態。
    """
    task = tasks_db.get(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"找不到指定的任務 ID: {task_id}"
        )
    return task

@app.get("/health")
async def health_check():
    """
    健康檢查端點。
    """
    return {
        "status": "healthy",
        "queue_size": task_queue.qsize(),
        "active_tasks_tracked": len(tasks_db)
    }

if __name__ == "__main__":
    import uvicorn
    # 預設在本機 8000 埠運行
    uvicorn.run(app, host="127.0.0.1", port=8000)
