import os
import json
import logging
from datetime import datetime
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from filelock import FileLock

logger = logging.getLogger(__name__)

# 定義 Excel 檔案路徑與鎖路徑
EXCEL_PATH = "reports/投資策略報告清點彙整.xlsx"
LOCK_PATH = EXCEL_PATH + ".lock"

# 定義欄位標頭與映射關係
HEADERS = [
    "股票代號",
    "公司名稱",
    "市場",
    "分析日期",
    "投資策略摘要",
    "評等",
    "最新價格",
    "進場價",
    "目標價1 (TP1)",
    "目標價2 (TP2)",
    "停損價",
    "風險狀態",
    "風險等級",
    "更新時間"
]

def consolidate_synthesis_report(json_filepath: str):
    """
    載入 V1 決策產出的 json 檔案，並安全地彙整寫入 Excel 中。
    使用 filelock 確保併發環境下的線程與進程安全。
    """
    json_path = Path(json_filepath)
    if not json_path.exists():
        logger.error(f"Structured JSON not found: {json_filepath}")
        return
        
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        logger.error(f"Failed to read structured JSON: {e}")
        return

    # 提取所需欄位
    ticker = data.get("ticker", "")
    company_name = data.get("company_name", "")
    market = data.get("market", "TW")
    analysis_date = data.get("analysis_date", datetime.now().strftime("%Y-%m-%d"))
    
    # 確保策略摘要不超過 100 字
    strategy_summary = data.get("strategy_summary", "")
    if len(strategy_summary) > 100:
        strategy_summary = strategy_summary[:97] + "..."
        
    rating = data.get("rating", "NEUTRAL")
    current_price = data.get("current_price", 0.0)
    entry_price = data.get("entry_price", 0.0)
    target_price_1 = data.get("target_price_1", 0.0)
    target_price_2 = data.get("target_price_2", 0.0)
    stop_loss = data.get("stop_loss", 0.0)
    risk_status = data.get("risk_status", "REJECTED")
    risk_level = data.get("risk_level", "HIGH")
    update_time = datetime.now().isoformat()

    row_data = [
        ticker,
        company_name,
        market,
        analysis_date,
        strategy_summary,
        rating,
        current_price,
        entry_price,
        target_price_1,
        target_price_2,
        stop_loss,
        risk_status,
        risk_level,
        update_time
    ]

    # 確保父目錄存在
    os.makedirs(os.path.dirname(EXCEL_PATH), exist_ok=True)

    # 執行檔案鎖定
    lock = FileLock(LOCK_PATH, timeout=10)
    with lock:
        wb = None
        if os.path.exists(EXCEL_PATH):
            try:
                wb = openpyxl.load_workbook(EXCEL_PATH)
            except Exception as e:
                logger.warning(f"Failed to load existing workbook, recreating... {e}")
                
        if wb is None:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "投資策略彙整"
            # 寫入標頭
            ws.append(HEADERS)
            # 格式化標頭
            header_font = Font(name="Microsoft JhengHei", size=11, bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
            for col_idx in range(1, len(HEADERS) + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 25
        else:
            ws = wb.active

        # 搜尋是否已有今日相同股票的紀錄 (股票代號在第1欄，分析日期在第4欄)
        matched_row_idx = None
        # 標頭佔用第 1 行，故從第 2 行開始尋找
        for row_idx in range(2, ws.max_row + 1):
            cell_ticker = ws.cell(row=row_idx, column=1).value
            cell_date = ws.cell(row=row_idx, column=4).value
            
            # 轉化為字串比較
            if str(cell_ticker).strip() == str(ticker).strip() and str(cell_date).strip() == str(analysis_date).strip():
                matched_row_idx = row_idx
                break

        # 常用字型設定
        cell_font = Font(name="Microsoft JhengHei", size=10)
        center_align = Alignment(horizontal="center", vertical="center")
        left_align = Alignment(horizontal="left", vertical="center")
        right_align = Alignment(horizontal="right", vertical="center")

        if matched_row_idx is not None:
            # 覆寫已有資料
            logger.info(f"Overwriting existing record for {ticker} on date {analysis_date} at row {matched_row_idx}.")
            for col_idx, val in enumerate(row_data, start=1):
                cell = ws.cell(row=matched_row_idx, column=col_idx, value=val)
                cell.font = cell_font
        else:
            # 追加新資料
            logger.info(f"Appending new record for {ticker} on date {analysis_date}.")
            ws.append(row_data)
            new_row_idx = ws.max_row
            # 對新追加的行進行格式化
            for col_idx in range(1, len(HEADERS) + 1):
                cell = ws.cell(row=new_row_idx, column=col_idx)
                cell.font = cell_font

        # 調整列對齊與數字格式
        for r_idx in range(2, ws.max_row + 1):
            # 文字型欄位 (Ticker, Name, Market, Date, Summary, Rating, RiskStatus, RiskLevel, UpdateTime)
            for c_idx in [1, 2, 3, 4, 6, 12, 13, 14]:
                ws.cell(row=r_idx, column=c_idx).alignment = center_align
            # 策略摘要靠左對齊
            ws.cell(row=r_idx, column=5).alignment = left_align
            # 數字型欄位 (Price, Entry, TP1, TP2, SL) 靠右對齊並格式化為貨幣/小數
            for c_idx in [7, 8, 9, 10, 11]:
                cell = ws.cell(row=r_idx, column=c_idx)
                cell.alignment = right_align
                cell.number_format = "$#,##0.00"

        # 自動調整欄寬
        for col in ws.columns:
            max_len = 0
            for cell in col:
                val = str(cell.value or '')
                # 中文字元長度修正
                length = sum(2 if ord(char) > 256 else 1 for char in val)
                if length > max_len:
                    max_len = length
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            # 給予一些 padding
            ws.column_dimensions[col_letter].width = max(max_len + 3, 10)

        # 儲存
        try:
            wb.save(EXCEL_PATH)
            logger.info(f"Excel summary successfully updated: {EXCEL_PATH}")
        except Exception as e:
            logger.error(f"Failed to save Excel file: {e}")
            raise e
