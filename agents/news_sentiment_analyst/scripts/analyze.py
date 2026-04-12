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
    
    # 關鍵字清單
    BULL_KEYWORDS = ["成長", "看好", "擴廠", "突破", "漲價", "創新高", "AI需求"]
    BEAR_KEYWORDS = ["保守", "下修", "衰退", "砍單", "利空", "出貨放緩"]
    
    for news in news_list:
        title = news.get("title", "")
        headlines.append(title)
        
        score = 0.0
        for kw in BULL_KEYWORDS:
            if kw in title:
                score += 0.2
                if kw not in bullish_factors: bullish_factors.append(kw)
        for kw in BEAR_KEYWORDS:
            if kw in title:
                score -= 0.2
                if kw not in bearish_factors: bearish_factors.append(kw)
        
        total_score += max(-1.0, min(1.0, score))

    avg_score = 0.0
    if news_list:
        avg_score = total_score / len(news_list)

    stance = Stance.HOLD
    if avg_score > 0.3:
        stance = Stance.BUY
    elif avg_score < -0.3:
        stance = Stance.SELL

    report = SentimentReport(
        sid=sid,
        analysis_date=datetime.now().isoformat(),
        overall_sentiment_score=float(avg_score),
        bullish_factors=bullish_factors[:5],
        bearish_factors=bearish_factors[:5],
        key_news_headlines=headlines[:3],
        stance=stance,
        summary=f"新聞情緒分析：共分析 {len(news_list)} 則新聞，平均情緒分數 {avg_score:.2f}。市場目前偏向 {stance}。"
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
