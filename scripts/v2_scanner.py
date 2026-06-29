import sys
import io
import json
import logging
import os
import datetime
import math
from collections import defaultdict

# 強制設定標準輸出與錯誤輸出為 utf-8，避免 Windows cmd/PowerShell 下 cp950 編碼錯誤
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 確保可以 import 根目錄的模組
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# 關閉不必要的 logging 以防污染 stdout
logging.basicConfig(level=logging.ERROR)

def calculate_score(reason: str) -> int:
    """計算轉機股的擇優評分權重"""
    score = 0
    if "FCF轉正" in reason or "FCF" in reason:
        score += 3  # 自由現金流為最重要核心
    if "營益率改善" in reason:
        score += 2
    if "ROE提升" in reason:
        score += 2
    if "營收回升" in reason:
        score += 1
    if "EPS轉強" in reason:
        score += 1
    return score

def format_reason_for_table(reason: str) -> str:
    """將過長的 reason 轉換為 HTML <br> 換行格式以縮減表格寬度"""
    if not reason:
        return ""
    # 將分隔符 "|" 替換為 "<br>"，並移除前後多餘空白
    parts = [p.strip() for p in reason.split("|")]
    return " <br> ".join(parts)

def format_sector_for_table(sector: str) -> str:
    """精簡產業板塊名稱以避免表格過寬"""
    if not sector:
        return "其他"
    # 若有斜線，取前兩段或進行適度精簡
    parts = sector.split("/")
    if len(parts) > 1:
        # 保留主產業與簡短次產業，例如 "電子零組件/AI伺服器高階PCB板龍頭" -> "電子零組件 / AI伺服器PCB"
        sub = parts[1]
        for kw in ["龍頭", "大廠", "霸主", "帝國", "全球"]:
            sub = sub.replace(kw, "")
        return f"{parts[0]} / {sub.strip()}"
    return parts[0]

def run_scan():
    try:
        # 1. 讀取 config.json 決定 report_output_dir
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
        report_output_dir = "C:/My/CodeRepo/TWFinAgents/reports"
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                    report_output_dir = cfg.get("report_output_dir", report_output_dir)
            except Exception:
                pass
                
        v2_output_dir = os.path.join(report_output_dir, "潛力股報告")
        
        # 2. 執行 TurnaroundStrategy 掃描
        from strategies.turnaround_strategy import TurnaroundStrategy
        ts = TurnaroundStrategy()
        raw_candidates = ts.filter(None)
        
        # 3. 依據主板塊進行初步歸類與評分
        sector_map = defaultdict(list)
        for c in raw_candidates:
            sym = c.get("code") or c.get("ticker") or c.get("symbol", "Unknown")
            name = c.get("name", "Unknown")
            sec = c.get("sector", "Unknown")
            main_sec = c.get("main_sector") or (sec.split('/')[0].strip() if '/' in sec else sec.strip())
            sub_sec = c.get("sub_sector") or (sec.split('/')[1].strip() if '/' in sec and len(sec.split('/')) > 1 else "相關產業鏈")
            price = c.get("current_price", 0.0)
            reason = c.get("reason", "")
            
            score = calculate_score(reason)
            
            item = {
                "symbol": sym,
                "name": name,
                "raw_sector": sec,
                "sector": format_sector_for_table(sec),
                "main_sector": main_sec,
                "sub_sector": sub_sec,
                "current_price": price,
                "raw_reason": reason,
                "reason": format_reason_for_table(reason),
                "score": score
            }
            sector_map[main_sec].append(item)
            
        # 4. 實作 SCAN_METHODOLOGY 擇優保留 2/3 邏輯
        final_candidates = []
        for main_sec, items in sector_map.items():
            items_sorted = sorted(items, key=lambda x: x["score"], reverse=True)
            if len(items_sorted) > 15:
                keep_count = math.ceil(len(items_sorted) * 2 / 3)
                items_to_keep = items_sorted[:keep_count]
                logging.info(f"板塊 {main_sec} 超過 15 檔 ({len(items_sorted)} 檔)，已擇優保留前 2/3 共 {keep_count} 檔。")
            else:
                items_to_keep = items_sorted
                
            for item in items_to_keep:
                final_candidates.append(item)
                
        # 5. 呼叫 SectorAnalyst 進行板塊聚類分析，識別「熱點板塊」與資金流向
        from agents.SectorAnalyst.researcher import SectorAnalyst
        ir = SectorAnalyst()
        ir_results = ir.analyze_candidates(final_candidates)
        
        # 實作僅保留第三階段識別出的熱點板塊及其所屬個股
        hot_sectors = ir_results["hot_sectors"]
        hot_sector_analysis = {sec: stocks for sec, stocks in ir_results["sector_analysis"].items() if sec in hot_sectors}
        hot_sector_logic = {sec: logic for sec, logic in ir_results["sector_logic"].items() if sec in hot_sectors}
        hot_candidates = [c for c in final_candidates if c["main_sector"] in hot_sectors]
        
        # 6. 呼叫 ReportGenerator 的 assemble_potential_report 進行清洗、儲存與 PDF 委派
        from shared.report_generator import ReportGenerator
        rg = ReportGenerator()
        delegate_tag = rg.assemble_potential_report(final_candidates, ir_results, "轉機股策略 (Turnaround Strategy)")
        report_path = rg.last_saved_path
        
        # 印出最終結果 (保持相容性，既印出 JSON 也印出報告路徑與委派標籤)
        result_output = {
            "status": "success",
            "count": len(hot_candidates),
            "report_path": report_path,
            "candidates": [c["symbol"] for c in hot_candidates]
        }
        print(json.dumps(result_output, ensure_ascii=False))
        print(f"\n[V2 Scanner] 成功生成發現潛力股報告: {report_path}")
        if delegate_tag:
            print(delegate_tag)
        
    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}, ensure_ascii=False))

if __name__ == "__main__":
    run_scan()
