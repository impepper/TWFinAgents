import os
import sys
import json
from datetime import datetime
from typing import List, Dict, Any

# 加入共享模組路徑
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../")))
from shared.data_models import SentimentReport, Stance

def analyze_sentiment(sid: str, news_list: List[Dict[str, Any]]) -> SentimentReport:
    """
    新聞與情緒分析 (模擬 NLP 解析)
    """
    total_score = 0.0
    bullish_factors = []
    bearish_factors = []
    headlines = []
    
    # 擴展關鍵字清單
    BULL_KEYWORDS = {
        "成長": 1.0, "看好": 0.8, "擴廠": 1.2, "突破": 0.5, "漲價": 0.7, 
        "創新高": 1.5, "AI需求": 1.2, "訂單滿載": 1.5, "優於預期": 1.0,
        "毛利提升": 0.8, "獲利創倍": 1.5, "殖利率": 0.5
    }
    BEAR_KEYWORDS = {
        "保守": -0.8, "下修": -1.2, "衰退": -1.5, "砍單": -1.5, "利空": -1.0, 
        "出貨放緩": -0.7, "低於預期": -1.0, "毛利受壓": -0.8, "競爭加劇": -0.5,
        "庫存去化慢": -0.8, "匯損": -0.5
    }
    
    for news in news_list:
        title = news.get("title", "")
        summary = news.get("summary", "")
        content = title + " " + summary
        headlines.append(title)
        
        score = 0.0
        for kw, weight in BULL_KEYWORDS.items():
            if kw in content:
                score += weight
                if kw not in bullish_factors: bullish_factors.append(kw)
        for kw, weight in BEAR_KEYWORDS.items():
            if kw in content:
                score += weight
                if kw not in bearish_factors: bearish_factors.append(kw)
        
        total_score += score

    avg_score = 0.0
    if news_list:
        avg_score = total_score / len(news_list)

    stance = Stance.HOLD
    if avg_score > 0.3:
        stance = Stance.BUY
    elif avg_score < -0.3:
        stance = Stance.SELL

    thoughts = (
        f"1. 情緒識別：分析 {len(news_list)} 則新聞標題與內容。主要利多因子={bullish_factors[:3]}, 主要利空因子={bearish_factors[:3]}。\n"
        f"2. 量化評估：平均情緒分數為 {avg_score:.2f}。分數區間屬性：{stance.value}。\n"
        f"3. 結論：市場情緒目前顯示為 {stance.value}，在決策中應佔 15-20% 的權重參考。"
    )

    report = SentimentReport(
        sid=sid,
        analysis_date=datetime.now().isoformat(),
        overall_sentiment_score=float(avg_score),
        bullish_factors=bullish_factors[:5],
        bearish_factors=bearish_factors[:5],
        key_news_headlines=headlines[:3],
        stance=stance,
        summary=f"新聞情緒分析：共分析 {len(news_list)} 則新聞，平均情緒分數 {avg_score:.2f}。市場目前偏向 {stance}。",
        thoughts=thoughts
    )
    
    return report

if __name__ == "__main__":
    try:
        input_data = json.load(sys.stdin)
        sid = input_data.get("sid", "UNKNOWN")
        news = input_data.get("news", [])
        
        result = analyze_sentiment(sid, news)
        print(json.dumps(result.__dict__, default=str, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
