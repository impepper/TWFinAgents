from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseStrategy(ABC):
    """
    選股策略基類
    """
    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def filter(self, data_gateway: Any) -> List[Dict[str, Any]]:
        """
        執行篩選邏輯，返回符合條件的股票詳細資訊列表
        回傳格式範例:
        [
            {
                "symbol": "2426",
                "name": "宥穎",
                "sector": "光電",
                "current_price": 50.5,
                "reason": "營收由負轉正"
            },
            ...
        ]
        """
        pass
