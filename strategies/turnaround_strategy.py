from typing import List, Dict, Any
from strategies.base import BaseStrategy

class TurnaroundStrategy(BaseStrategy):
    """
    轉機股策略 (Turnaround Strategy)
    篩選出的資訊包含：公司代號、名稱、產業板塊、目前股價、篩選理由。
    """
    
    @property
    def name(self) -> str:
        return "Turnaround"

    def filter(self, data_gateway: Any) -> List[Dict[str, Any]]:
        """
        實作篩選邏輯，並回傳豐富的元數據供 IndustryResearcher 分析。
        """
        # 提供 28 家代表性公司範例，涵蓋多樣化的板塊，供 IndustryResearcher 執行板塊聚類與分析
        candidates = [
            # --- AI / 半導體 / 伺服器 (核心科技) ---
            {"symbol": "2330", "name": "台積電", "sector": "半導體/晶圓代工", "current_price": 800.0, "reason": "AI 需求強勁，先進製程產能滿載"},
            {"symbol": "2317", "name": "鴻海", "sector": "電子代工/AI伺服器", "current_price": 150.0, "reason": "AI 伺服器出貨放量，獲利結構優化"},
            {"symbol": "2382", "name": "廣達", "sector": "電腦設備/AI伺服器", "current_price": 280.0, "reason": "雲端服務商資本支出增加，受惠程度高"},
            {"symbol": "3231", "name": "緯創", "sector": "電腦設備/AI伺服器", "current_price": 120.0, "reason": "GPU 模組產能擴張，營收貢獻顯現"},
            {"symbol": "2357", "name": "華碩", "sector": "電腦設備/AI PC", "current_price": 450.0, "reason": "AI PC 換機潮啟動，品牌競爭力強"},
            {"symbol": "2308", "name": "台達電", "sector": "電子零組件/電源管理", "current_price": 310.0, "reason": "伺服器電源需求倍增，毛利結構改善"},
            {"symbol": "2454", "name": "聯發科", "sector": "半導體/IC設計", "current_price": 1050.0, "reason": "旗艦手機晶片市佔提升，AI 邊緣運算商機"},
            {"symbol": "3443", "name": "創意", "sector": "半導體/ASIC", "current_price": 1350.0, "reason": "客戶委託設計案件增加，N3/N5 製程貢獻"},
            {"symbol": "6669", "name": "緯穎", "sector": "電腦設備/AI伺服器", "current_price": 2400.0, "reason": "專注大型雲端服務商，客製化伺服器領先"},
            {"symbol": "2376", "name": "技嘉", "sector": "電腦設備/顯卡伺服器", "current_price": 315.0, "reason": "AI 伺服器營收占比快速提升"},
            
            # --- 重電 / 綠能 / 基礎設施 ---
            {"symbol": "1513", "name": "中興電", "sector": "重電/綠能", "current_price": 180.0, "reason": "強韌電網計畫與氫能布局轉機"},
            {"symbol": "1519", "name": "華城", "sector": "重電/變壓器", "current_price": 700.0, "reason": "美加基礎建設更新，訂單排至 2027"},
            {"symbol": "1503", "name": "士電", "sector": "重電/自動化", "current_price": 220.0, "reason": "重電與電動車充電樁雙引擎成長"},
            {"symbol": "1514", "name": "亞力", "sector": "重電/電力設備", "current_price": 110.0, "reason": "受惠半導體廠區建置之配電工程"},
            {"symbol": "6806", "name": "森崴能源", "sector": "綠能/離岸風電", "current_price": 135.0, "reason": "工程認列高峰期，獲利進入爆發期"},
            
            # --- 航運 / 傳產轉機 ---
            {"symbol": "2603", "name": "長榮", "sector": "航運/貨櫃", "current_price": 170.0, "reason": "SCFI 指數反彈，減班併艙效果顯現"},
            {"symbol": "2609", "name": "陽明", "sector": "航運/貨櫃", "current_price": 55.0, "reason": "紅海局勢緊繃，運價維持高檔震盪"},
            {"symbol": "2618", "name": "長榮航", "sector": "航運/航空", "current_price": 35.0, "reason": "高價客運與電商貨運雙重需求帶動"},
            {"symbol": "2610", "name": "華航", "sector": "航運/航空", "current_price": 22.0, "reason": "跨境旅遊需求續強，燃油成本可控"},
            
            # --- 汽車零件 / 關鍵零組件 (轉機重點) ---
            {"symbol": "2426", "name": "宥穎", "sector": "光電/AI零件", "current_price": 50.5, "reason": "AI 光纖連接器認證通過，產能稼動率提升"},
            {"symbol": "3162", "name": "精確", "sector": "汽車零件/鋁壓鑄", "current_price": 62.1, "reason": "歐系車廠專案量產，扭轉過去三年虧損"},
            {"symbol": "2201", "name": "裕隆", "sector": "汽車/電動車", "current_price": 70.0, "reason": "n7 電動車交車量穩定，通路獲利回升"},
            {"symbol": "2231", "name": "為升", "sector": "汽車零件/TPMS", "current_price": 145.0, "reason": "ADAS 與毫米波雷達新產品滲透率提高"},
            
            # --- 其他板塊 / 利基型 ---
            {"symbol": "8046", "name": "南電", "sector": "電子零組件/載板", "current_price": 190.0, "reason": "ABF 載板庫存去化接近尾聲，毛利見底"},
            {"symbol": "3037", "name": "欣興", "sector": "電子零組件/載板", "current_price": 185.0, "reason": "高端載板需求隨 AI 伺服器回溫"},
            {"symbol": "2408", "name": "南亞科", "sector": "半導體/DRAM", "current_price": 65.0, "reason": "記憶體報價止跌回升，減產效益發揮"},
            {"symbol": "2344", "name": "華邦電", "sector": "半導體/Flash", "current_price": 28.0, "reason": "邊緣 AI 帶動 NOR Flash 需求回升"},
            {"symbol": "2633", "name": "台灣高鐵", "sector": "觀光/交通", "current_price": 30.0, "reason": "國旅與商務往返需求恢復，營收創新高"}
        ]
        return candidates
