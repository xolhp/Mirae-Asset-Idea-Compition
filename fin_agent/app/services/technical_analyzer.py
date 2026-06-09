"""
Technical Analysis Engine for stock signals and patterns
"""
import asyncio
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

import structlog
from app.services.stock_data_manager import StockDataManager

logger = structlog.get_logger()

class TechnicalAnalyzer:
    """
    Technical analysis engine for detecting trading signals and patterns
    """
    
    def __init__(self):
        self.stock_manager: Optional[StockDataManager] = None
    
    async def initialize(self):
        """Initialize technical analyzer"""
        logger.info("✅ Technical Analyzer initialized")
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for technical analyzer"""
        return {
            "healthy": True,
            "status": "operational",
            "supported_indicators": [
                "moving_average",
                "rsi",
                "macd", 
                "bollinger_bands",
                "volume_analysis"
            ]
        }
    
    def set_stock_manager(self, stock_manager: StockDataManager):
        """Set stock data manager reference"""
        self.stock_manager = stock_manager
    
    async def find_ma_breakout_stocks(self, period: int = 50, threshold: float = 10.0) -> List[Dict[str, Any]]:
        """
        Find stocks that broke above their moving average by threshold percentage
        Task 3: Signal Detection
        """
        try:
            if not self.stock_manager:
                raise RuntimeError("Stock manager not set")
            
            symbols = list(self.stock_manager.korean_stocks.keys())
            breakout_stocks = []
            
            # Analyze each stock concurrently
            tasks = [
                self._analyze_ma_breakout(symbol, period, threshold)
                for symbol in symbols[:10]  # Limit for performance
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if isinstance(result, dict) and result.get("is_breakout"):
                    breakout_stocks.append(result)
            
            # Sort by breakout percentage (strongest signals first)
            return sorted(breakout_stocks, key=lambda x: x["breakout_percentage"], reverse=True)
            
        except Exception as e:
            logger.error("Failed to find MA breakout stocks", error=str(e))
            return []
    
    async def _analyze_ma_breakout(self, symbol: str, period: int, threshold: float) -> Dict[str, Any]:
        """Analyze single stock for moving average breakout"""
        try:
            # Get historical data
            hist_data = await self.stock_manager.get_historical_data(symbol, period="3mo")
            
            if hist_data is None or len(hist_data) < period + 5:
                return {"is_breakout": False}
            
            # Calculate moving average
            hist_data[f'MA_{period}'] = hist_data['Close'].rolling(window=period).mean()
            
            # Get latest data
            latest_price = hist_data['Close'].iloc[-1]
            latest_ma = hist_data[f'MA_{period}'].iloc[-1]
            
            if pd.isna(latest_ma):
                return {"is_breakout": False}
            
            # Calculate breakout percentage
            breakout_pct = ((latest_price - latest_ma) / latest_ma) * 100
            
            # Check if breakout meets threshold
            is_breakout = breakout_pct >= threshold
            
            if is_breakout:
                return {
                    "is_breakout": True,
                    "symbol": symbol,
                    "name": self.stock_manager.korean_stocks.get(symbol, symbol),
                    "current_price": float(latest_price),
                    "ma_value": float(latest_ma),
                    "breakout_percentage": round(breakout_pct, 2),
                    "period": period,
                    "timestamp": datetime.now().isoformat()
                }
            
            return {"is_breakout": False}
            
        except Exception as e:
            logger.error("Failed to analyze MA breakout", symbol=symbol, error=str(e))
            return {"is_breakout": False}
    
    async def get_top_gainers(self, period: str = "1w", limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get top gaining stocks for specified period
        Task 4: Ambiguous interpretation - "최근 많이 오른 주식"
        """
        try:
            if not self.stock_manager:
                raise RuntimeError("Stock manager not set")
            
            symbols = list(self.stock_manager.korean_stocks.keys())
            
            # Map period to yfinance format
            yf_period = self._map_period(period)
            
            # Analyze each stock for returns
            tasks = [
                self._calculate_returns(symbol, yf_period)
                for symbol in symbols[:15]  # Limit for performance
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter valid results and sort by return
            gainers = []
            for result in results:
                if isinstance(result, dict) and "return_rate" in result:
                    gainers.append(result)
            
            # Sort by return rate (descending) and return top N
            sorted_gainers = sorted(gainers, key=lambda x: x["return_rate"], reverse=True)
            return sorted_gainers[:limit]
            
        except Exception as e:
            logger.error("Failed to get top gainers", error=str(e))
            return []
    
    async def _calculate_returns(self, symbol: str, period: str) -> Dict[str, Any]:
        """Calculate return rate for given period"""
        try:
            hist_data = await self.stock_manager.get_historical_data(symbol, period)
            
            if hist_data is None or len(hist_data) < 2:
                return {}
            
            start_price = hist_data['Close'].iloc[0]
            end_price = hist_data['Close'].iloc[-1]
            
            return_rate = ((end_price - start_price) / start_price) * 100
            
            return {
                "symbol": symbol,
                "name": self.stock_manager.korean_stocks.get(symbol, symbol),
                "return_rate": round(return_rate, 2),
                "start_price": float(start_price),
                "current_price": float(end_price),
                "period": period
            }
            
        except Exception as e:
            logger.error("Failed to calculate returns", symbol=symbol, error=str(e))
            return {}
    
    async def get_fallen_from_high(self, threshold: float = 20.0, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get stocks that have fallen significantly from their 52-week high
        Task 4: Ambiguous interpretation - "고점 대비 많이 떨어진 주식"
        """
        try:
            if not self.stock_manager:
                raise RuntimeError("Stock manager not set")
            
            symbols = list(self.stock_manager.korean_stocks.keys())
            
            # Analyze each stock for drawdown from high
            tasks = [
                self._calculate_drawdown_from_high(symbol, threshold)
                for symbol in symbols[:15]  # Limit for performance
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter stocks meeting criteria
            fallen_stocks = []
            for result in results:
                if isinstance(result, dict) and result.get("meets_criteria"):
                    fallen_stocks.append(result)
            
            # Sort by drop percentage (largest drops first)
            sorted_fallen = sorted(fallen_stocks, key=lambda x: x["drop_percentage"], reverse=True)
            return sorted_fallen[:limit]
            
        except Exception as e:
            logger.error("Failed to get fallen stocks", error=str(e))
            return []
    
    async def _calculate_drawdown_from_high(self, symbol: str, threshold: float) -> Dict[str, Any]:
        """Calculate drawdown from 52-week high"""
        try:
            # Get 1 year of data
            hist_data = await self.stock_manager.get_historical_data(symbol, period="1y")
            
            if hist_data is None or len(hist_data) < 10:
                return {"meets_criteria": False}
            
            # Find 52-week high
            high_52w = hist_data['High'].max()
            current_price = hist_data['Close'].iloc[-1]
            
            # Calculate drop percentage
            drop_pct = ((high_52w - current_price) / high_52w) * 100
            
            # Check if meets threshold
            meets_criteria = drop_pct >= threshold
            
            if meets_criteria:
                # Find when the high occurred
                high_date = hist_data[hist_data['High'] == high_52w].index[0]
                
                return {
                    "meets_criteria": True,
                    "symbol": symbol,
                    "name": self.stock_manager.korean_stocks.get(symbol, symbol),
                    "current_price": float(current_price),
                    "high_52w": float(high_52w),
                    "drop_percentage": round(drop_pct, 2),
                    "high_date": high_date.strftime("%Y-%m-%d"),
                    "days_from_high": (datetime.now() - high_date.to_pydatetime()).days
                }
            
            return {"meets_criteria": False}
            
        except Exception as e:
            logger.error("Failed to calculate drawdown", symbol=symbol, error=str(e))
            return {"meets_criteria": False}
    
    async def calculate_rsi(self, symbol: str, period: int = 14) -> Optional[float]:
        """Calculate Relative Strength Index"""
        try:
            hist_data = await self.stock_manager.get_historical_data(symbol, period="2mo")
            
            if hist_data is None or len(hist_data) < period + 5:
                return None
            
            # Calculate price changes
            delta = hist_data['Close'].diff()
            
            # Separate gains and losses
            gains = delta.where(delta > 0, 0)
            losses = -delta.where(delta < 0, 0)
            
            # Calculate average gains and losses
            avg_gains = gains.rolling(window=period).mean()
            avg_losses = losses.rolling(window=period).mean()
            
            # Calculate RSI
            rs = avg_gains / avg_losses
            rsi = 100 - (100 / (1 + rs))
            
            return float(rsi.iloc[-1])
            
        except Exception as e:
            logger.error("Failed to calculate RSI", symbol=symbol, error=str(e))
            return None
    
    async def detect_volume_spike(self, symbol: str, lookback_days: int = 20) -> Dict[str, Any]:
        """Detect unusual volume spikes"""
        try:
            hist_data = await self.stock_manager.get_historical_data(symbol, period="2mo")
            
            if hist_data is None or len(hist_data) < lookback_days + 5:
                return {"has_spike": False}
            
            # Calculate average volume for lookback period
            recent_data = hist_data.tail(lookback_days + 1)
            current_volume = recent_data['Volume'].iloc[-1]
            avg_volume = recent_data['Volume'].iloc[:-1].mean()
            
            # Calculate volume ratio
            volume_ratio = current_volume / avg_volume
            
            # Consider spike if volume is 2x or more than average
            has_spike = volume_ratio >= 2.0
            
            return {
                "has_spike": has_spike,
                "symbol": symbol,
                "current_volume": int(current_volume),
                "average_volume": int(avg_volume),
                "volume_ratio": round(volume_ratio, 2),
                "spike_percentage": round((volume_ratio - 1) * 100, 2)
            }
            
        except Exception as e:
            logger.error("Failed to detect volume spike", symbol=symbol, error=str(e))
            return {"has_spike": False}
    
    def _map_period(self, period: str) -> str:
        """Map period string to yfinance format"""
        mapping = {
            "1d": "1d",
            "1w": "5d", 
            "1m": "1mo",
            "3m": "3mo",
            "6m": "6mo",
            "1y": "1y"
        }
        return mapping.get(period, "5d")
    
    def _calculate_bollinger_bands(self, prices: pd.Series, period: int = 20, std_dev: int = 2) -> Dict[str, pd.Series]:
        """Calculate Bollinger Bands"""
        sma = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()
        
        upper_band = sma + (std * std_dev)
        lower_band = sma - (std * std_dev)
        
        return {
            "upper": upper_band,
            "middle": sma,
            "lower": lower_band
        }