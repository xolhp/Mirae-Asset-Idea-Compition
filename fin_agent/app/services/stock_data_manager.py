"""
Real-time Stock Data Manager using yfinance API
"""
import asyncio
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

import yfinance as yf
import pandas as pd
import structlog

from app.services.cache_manager import CacheManager

logger = structlog.get_logger()

class StockDataManager:
    """
    Real-time stock data management with intelligent caching
    """
    
    def __init__(self, cache_manager: CacheManager):
        self.cache = cache_manager
        
        # Korean stock symbols for major companies
        self.korean_stocks = {
            "005930.KS": "삼성전자",
            "000660.KS": "SK하이닉스", 
            "373220.KS": "LG에너지솔루션",
            "035720.KS": "카카오",
            "035420.KS": "네이버",
            "005380.KS": "현대차",
            "000270.KS": "기아",
            "005490.KS": "포스코홀딩스",
            "051910.KS": "LG화학",
            "028260.KS": "삼성물산",
            "068270.KS": "셀트리온",
            "207940.KS": "삼성바이오로직스",
            "006400.KS": "삼성SDI",
            "096770.KS": "SK이노베이션",
            "003550.KS": "LG",
            "055550.KS": "신한지주",
            "105560.KS": "KB금융",
            "316140.KS": "우리금융지주",
            "086790.KS": "하나금융지주",
            "017670.KS": "SK텔레콤"
        }
        
        # Category mappings
        self.category_stocks = {
            "semiconductor": ["005930.KS", "000660.KS", "006400.KS"],
            "automotive": ["005380.KS", "000270.KS"],
            "chemical": ["051910.KS", "096770.KS"],
            "financial": ["055550.KS", "105560.KS", "316140.KS", "086790.KS"],
            "technology": ["035720.KS", "035420.KS"],
            "bio": ["068270.KS", "207940.KS"],
        }
        
        self.market_open_hours = {
            "start": 9,  # 9:00 AM
            "end": 15    # 3:00 PM
        }
    
    async def initialize(self):
        """Initialize stock data manager"""
        try:
            # Warm up cache with major stocks
            await self._warm_up_cache()
            logger.info("✅ Stock Data Manager initialized")
        except Exception as e:
            logger.error("Failed to initialize Stock Data Manager", error=str(e))
            raise
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for stock data manager"""
        try:
            # Test data fetch for Samsung Electronics
            test_data = await self.get_stock_info("005930.KS")
            
            return {
                "healthy": True,
                "status": "operational",
                "test_symbol": "005930.KS",
                "test_passed": test_data is not None,
                "market_status": self._get_market_status(),
                "cached_symbols": len(self.korean_stocks)
            }
        except Exception as e:
            return {
                "healthy": False,
                "status": "error",
                "error": str(e)
            }
    
    async def get_stock_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive stock information"""
        cache_key = self.cache.get_cache_key("stock_info", symbol=symbol)
        
        return await self.cache.get_or_set(
            cache_key,
            self._fetch_stock_info,
            tier="l2",
            symbol=symbol
        )
    
    async def _fetch_stock_info(self, symbol: str) -> Dict[str, Any]:
        """Fetch stock information from yfinance"""
        try:
            ticker = yf.Ticker(symbol)
            
            # Get basic info
            info = ticker.info
            
            # Get recent price data (2 days for comparison)
            hist = ticker.history(period="2d")
            
            if hist.empty:
                raise ValueError(f"No data available for {symbol}")
            
            current_data = hist.iloc[-1]
            prev_data = hist.iloc[-2] if len(hist) > 1 else current_data
            
            return {
                "symbol": symbol,
                "name": self.korean_stocks.get(symbol, info.get("longName", symbol)),
                "current_price": float(current_data["Close"]),
                "volume": int(current_data["Volume"]),
                "prev_volume": int(prev_data["Volume"]),
                "volume_change": ((current_data["Volume"] - prev_data["Volume"]) / prev_data["Volume"]) * 100,
                "price_change": ((current_data["Close"] - prev_data["Close"]) / prev_data["Close"]) * 100,
                "high": float(current_data["High"]),
                "low": float(current_data["Low"]),
                "open": float(current_data["Open"]),
                "market_cap": info.get("marketCap"),
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error("Failed to fetch stock info", symbol=symbol, error=str(e))
            raise
    
    async def get_top_stocks_by_volume(self, category: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top stocks by trading volume"""
        cache_key = self.cache.get_cache_key("top_volume", category=category, limit=limit)
        
        return await self.cache.get_or_set(
            cache_key,
            self._fetch_top_stocks_by_volume,
            tier="l2",
            category=category,
            limit=limit
        )
    
    async def _fetch_top_stocks_by_volume(self, category: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Fetch top stocks by volume"""
        try:
            # Determine symbols to check
            if category and category in self.category_stocks:
                symbols = self.category_stocks[category]
            else:
                symbols = list(self.korean_stocks.keys())
            
            # Fetch data for all symbols concurrently
            tasks = [self._fetch_stock_info(symbol) for symbol in symbols]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter successful results and sort by volume
            valid_results = []
            for result in results:
                if isinstance(result, dict) and "volume" in result:
                    valid_results.append(result)
            
            # Sort by volume (descending) and return top N
            sorted_stocks = sorted(valid_results, key=lambda x: x["volume"], reverse=True)
            return sorted_stocks[:limit]
            
        except Exception as e:
            logger.error("Failed to fetch top volume stocks", category=category, error=str(e))
            return []
    
    async def find_volume_surge_stocks(self, threshold: float = 15.0) -> List[Dict[str, Any]]:
        """Find stocks with volume surge above threshold"""
        cache_key = self.cache.get_cache_key("volume_surge", threshold=threshold)
        
        return await self.cache.get_or_set(
            cache_key,
            self._fetch_volume_surge_stocks,
            tier="l1",  # Short cache for volume surge detection
            threshold=threshold
        )
    
    async def _fetch_volume_surge_stocks(self, threshold: float) -> List[Dict[str, Any]]:
        """Fetch stocks with volume surge"""
        try:
            symbols = list(self.korean_stocks.keys())
            
            # Fetch data for all symbols
            tasks = [self._fetch_stock_info(symbol) for symbol in symbols]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter stocks with volume surge above threshold
            surge_stocks = []
            for result in results:
                if isinstance(result, dict) and "volume_change" in result:
                    if result["volume_change"] >= threshold:
                        surge_stocks.append({
                            "name": result["name"],
                            "symbol": result["symbol"],
                            "volume_change": result["volume_change"],
                            "current_volume": result["volume"],
                            "prev_volume": result["prev_volume"]
                        })
            
            # Sort by volume change percentage (descending)
            return sorted(surge_stocks, key=lambda x: x["volume_change"], reverse=True)
            
        except Exception as e:
            logger.error("Failed to find volume surge stocks", threshold=threshold, error=str(e))
            return []
    
    async def get_historical_data(self, symbol: str, period: str = "3mo") -> Optional[pd.DataFrame]:
        """Get historical data for technical analysis"""
        cache_key = self.cache.get_cache_key("historical", symbol=symbol, period=period)
        
        cached_data = await self.cache.get(cache_key)
        if cached_data is not None:
            return pd.DataFrame(cached_data)
        
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)
            
            if not hist.empty:
                # Cache as dict for JSON serialization
                data_dict = hist.to_dict('records')
                await self.cache.set(cache_key, data_dict, tier="l3")
                return hist
            
            return None
            
        except Exception as e:
            logger.error("Failed to fetch historical data", symbol=symbol, error=str(e))
            return None
    
    def _get_market_status(self) -> str:
        """Get current market status"""
        now = datetime.now()
        current_hour = now.hour
        
        # Check if weekend
        if now.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return "closed_weekend"
        
        # Check market hours (9 AM - 3 PM KST)
        if self.market_open_hours["start"] <= current_hour < self.market_open_hours["end"]:
            return "open"
        else:
            return "closed"
    
    async def _warm_up_cache(self):
        """Pre-load cache with frequently requested data"""
        try:
            # Warm up major stocks
            major_symbols = ["005930.KS", "000660.KS", "035720.KS"]  # Samsung, SK Hynix, Kakao
            
            tasks = [self.get_stock_info(symbol) for symbol in major_symbols]
            await asyncio.gather(*tasks, return_exceptions=True)
            
            logger.info("Cache warmed up with major stocks")
            
        except Exception as e:
            logger.warning("Failed to warm up cache", error=str(e))