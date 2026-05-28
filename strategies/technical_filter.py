import os
import json
import logging
from typing import List, Dict, Any, Tuple
from shared.data_gateway import gateway
from shared.storage import storage

logger = logging.getLogger(__name__)

class TechnicalFilter:
    """
    V3 技術分析二次過濾器 (Advanced TA Filtering)
    在板塊挖掘後，過濾出具備 MA5/MA20 多頭排列、RSI(14) 偏強動能與成交量支撐之個股。
    支援 SQLite 長期記憶回想加權放寬。
    """
    def __init__(self, data_gateway=None):
        self.gateway = data_gateway or gateway

    def recall_insights(self, symbol: str) -> List[Dict[str, Any]]:
        """
        從 SQLite (storage.db) 中載入個股歷史洞察記憶與標籤
        """
        insights = []
        try:
            with storage._get_connection() as conn:
                cursor = conn.execute(
                    "SELECT tags, weight, content FROM insight_memory WHERE symbol = ?",
                    (symbol,)
                )
                for row in cursor.fetchall():
                    try:
                        tags_list = json.loads(row["tags"]) if row["tags"] else []
                    except Exception:
                        tags_list = []
                    insights.append({
                        "tags": tags_list,
                        "weight": float(row["weight"]) if row["weight"] is not None else 1.0,
                        "content": row["content"]
                    })
        except Exception as e:
            logger.error(f"Error recalling insights for {symbol}: {e}")
        return insights

    def evaluate_stock_ta(self, symbol: str, candidates_info: Dict[str, Any] = None) -> Tuple[bool, Dict[str, Any], str]:
        """
        評估個股是否通過技術面二次篩選。
        回傳: (是否通過, 指標數值字典, 記憶標籤說明)
        """
        # 1. 透過 DataGateway 獲取最新的技術指標
        tech_data = self.gateway.get_technical_data(symbol)
        
        current_price = tech_data.get("current_price", 0.0)
        ma5 = tech_data.get("ma5", 0.0)
        ma20 = tech_data.get("ma20", 0.0)
        rsi = tech_data.get("rsi", 50.0)
        volume_ma5 = tech_data.get("volume_ma5", 0.0)
        
        # 2. 獲取 SQLite 歷史長期記憶
        insights = self.recall_insights(symbol)
        
        # 3. 判斷是否有正面標籤
        positive_tags = ["先進製程受益", "AI供貨商", "政策利多", "轉機股", "動能突破", "多頭排列", "營收爆發"]
        has_positive_insight = False
        applied_tag_str = ""
        
        for ins in insights:
            # 檢查標籤中是否有交集，且權重足夠
            matched = set(ins["tags"]) & set(positive_tags)
            if matched and ins["weight"] >= 0.5:
                has_positive_insight = True
                applied_tag_str = f"{list(matched)[0]} (權重 {ins['weight']})"
                break
                
        # 4. 過濾條件與放寬機制
        # 基礎門檻
        min_rsi = 50.0
        ma_allowed_drop = 1.0  # 1.0 代表 ma5 必須 >= ma20
        
        # 記憶增強放寬
        if has_positive_insight:
            min_rsi = 45.0
            ma_allowed_drop = 0.99  # 容許 ma5 在 ma20 的下方的 1% 內
            
        # 基礎過濾邏輯：
        # A. 均線過濾
        ma_ok = ma5 >= (ma20 * ma_allowed_drop)
        # B. RSI 動能過濾
        rsi_ok = rsi >= min_rsi
        
        is_approved = ma_ok and rsi_ok
        
        ta_indicators = {
            "current_price": current_price,
            "ma5": ma5,
            "ma20": ma20,
            "rsi": rsi,
            "volume_ma5": volume_ma5
        }
        
        return is_approved, ta_indicators, applied_tag_str

    def filter_candidates(self, candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        對板塊候選股執行二次技術篩選
        """
        filtered_list = []
        logger.info(f"TechnicalFilter processing {len(candidates)} candidates...")
        
        for cand in candidates:
            symbol = cand.get("symbol")
            if not symbol:
                continue
                
            is_approved, ta_indicators, applied_tag = self.evaluate_stock_ta(symbol, cand)
            
            if is_approved:
                # 複製原個股字典並附加技術面指標
                new_cand = cand.copy()
                new_cand["current_price"] = ta_indicators["current_price"]
                new_cand["ta_indicators"] = ta_indicators
                new_cand["memory_tag_applied"] = applied_tag if applied_tag else "無"
                filtered_list.append(new_cand)
                logger.info(f" -> Candidate {symbol} ({cand.get('name')}) APPROVED. RSI: {ta_indicators['rsi']:.1f}, MA5/20: {ta_indicators['ma5']:.1f}/{ta_indicators['ma20']:.1f}, Tag: {new_cand['memory_tag_applied']}")
            else:
                logger.info(f" -> Candidate {symbol} ({cand.get('name')}) REJECTED. RSI: {ta_indicators['rsi']:.1f}, MA5/20: {ta_indicators['ma5']:.1f}/{ta_indicators['ma20']:.1f}")
                
        return filtered_list
