"""
Core FinAgent - Main AI Agent for Financial Analysis
"""
import asyncio
import time
from typing import Dict, Any, Optional

import structlog
from app.core.config import settings
from app.services.nlp_processor import NLPProcessor
from app.services.stock_data_manager import StockDataManager
from app.services.technical_analyzer import TechnicalAnalyzer
from app.services.cache_manager import CacheManager

logger = structlog.get_logger()

class FinAgent:
    """
    Main Financial AI Agent
    
    Handles question processing, data analysis, and response generation
    for the AI Festival 2025 competition.
    """
    
    def __init__(self):
        self.nlp_processor: Optional[NLPProcessor] = None
        self.stock_manager: Optional[StockDataManager] = None
        self.technical_analyzer: Optional[TechnicalAnalyzer] = None
        self.cache_manager: Optional[CacheManager] = None
        self.initialized = False
    
    async def initialize(self):
        """Initialize all components"""
        try:
            logger.info("Initializing FinAgent components...")
            
            # Initialize cache manager first
            self.cache_manager = CacheManager()
            await self.cache_manager.initialize()
            
            # Initialize core services
            self.nlp_processor = NLPProcessor()
            await self.nlp_processor.initialize()
            
            self.stock_manager = StockDataManager(self.cache_manager)
            await self.stock_manager.initialize()
            
            self.technical_analyzer = TechnicalAnalyzer()
            self.technical_analyzer.set_stock_manager(self.stock_manager)
            await self.technical_analyzer.initialize()
            
            self.initialized = True
            logger.info("✅ FinAgent initialization complete")
            
        except Exception as e:
            logger.error("❌ Failed to initialize FinAgent", error=str(e))
            raise
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for all components"""
        if not self.initialized:
            return {"status": "not_initialized", "healthy": False}
        
        health_status = {
            "status": "healthy",
            "healthy": True,
            "timestamp": time.time(),
            "components": {}
        }
        
        try:
            # Check each component
            health_status["components"]["nlp"] = await self.nlp_processor.health_check()
            health_status["components"]["stock_data"] = await self.stock_manager.health_check()
            health_status["components"]["technical_analysis"] = await self.technical_analyzer.health_check()
            health_status["components"]["cache"] = await self.cache_manager.health_check()
            
            # Overall health
            component_health = all(
                comp.get("healthy", False) 
                for comp in health_status["components"].values()
            )
            
            health_status["healthy"] = component_health
            if not component_health:
                health_status["status"] = "degraded"
                
        except Exception as e:
            health_status["status"] = "error"
            health_status["healthy"] = False
            health_status["error"] = str(e)
        
        return health_status
    
    async def process_question(self, question: str) -> str:
        """
        Main question processing pipeline
        
        1. Analyze question with NLP
        2. Fetch required data
        3. Perform analysis
        4. Generate response
        """
        if not self.initialized:
            raise RuntimeError("Agent not initialized")
        
        try:
            start_time = time.time()
            
            # Step 1: Analyze question
            logger.info("🔍 Analyzing question", question=question)
            query_analysis = await self.nlp_processor.analyze_question(question)
            
            # Step 2: Route to appropriate handler
            if query_analysis.type == "SIMPLE_QUERY":
                answer = await self._handle_simple_query(query_analysis)
            elif query_analysis.type == "CONDITION_SEARCH":
                answer = await self._handle_condition_search(query_analysis)
            elif query_analysis.type == "SIGNAL_DETECTION":
                answer = await self._handle_signal_detection(query_analysis)
            elif query_analysis.type == "AMBIGUOUS_INTERPRETATION":
                answer = await self._handle_ambiguous_query(query_analysis)
            else:
                answer = "죄송합니다. 질문의 의도를 파악할 수 없습니다. 다시 질문해주세요."
            
            processing_time = time.time() - start_time
            logger.info(
                "✅ Question processed",
                question=question,
                query_type=query_analysis.type,
                processing_time=processing_time
            )
            
            return answer
            
        except Exception as e:
            logger.error("❌ Error processing question", question=question, error=str(e))
            return f"질문을 처리하는 중 오류가 발생했습니다: {str(e)}"
    
    async def _handle_simple_query(self, query_analysis) -> str:
        """Handle Task 1: Simple stock queries"""
        try:
            if query_analysis.symbol:
                # Single stock query
                stock_data = await self.stock_manager.get_stock_info(query_analysis.symbol)
                
                if query_analysis.data_type == "price":
                    return f"{query_analysis.symbol}의 현재 주가는 {stock_data['current_price']}원입니다."
                elif query_analysis.data_type == "volume":
                    return f"{query_analysis.symbol}의 현재 거래량은 {stock_data['volume']:,}주입니다."
                else:
                    return f"{query_analysis.symbol}: 현재가 {stock_data['current_price']}원, 거래량 {stock_data['volume']:,}주"
            
            elif query_analysis.category:
                # Category-based query
                top_stocks = await self.stock_manager.get_top_stocks_by_volume(
                    category=query_analysis.category,
                    limit=10
                )
                
                result = f"{query_analysis.category} 분야 거래량 상위 10개 종목:\n"
                for i, stock in enumerate(top_stocks, 1):
                    result += f"{i}. {stock['name']}: {stock['volume']:,}주\n"
                
                return result.strip()
            
        except Exception as e:
            return f"단순 조회 처리 중 오류: {str(e)}"
    
    async def _handle_condition_search(self, query_analysis) -> str:
        """Handle Task 2: Conditional stock search"""
        try:
            # Volume surge detection
            if query_analysis.condition == "volume_surge":
                threshold = query_analysis.threshold or 15  # Default 15%
                
                surge_stocks = await self.stock_manager.find_volume_surge_stocks(threshold)
                
                if not surge_stocks:
                    return f"거래량이 전날 대비 {threshold}% 이상 증가한 종목이 없습니다."
                
                result = f"거래량이 전날 대비 {threshold}% 이상 증가한 종목:\n"
                for stock in surge_stocks[:10]:  # Limit to top 10
                    result += f"• {stock['name']}: {stock['volume_change']:.1f}% 증가\n"
                
                return result.strip()
                
        except Exception as e:
            return f"조건 검색 처리 중 오류: {str(e)}"
    
    async def _handle_signal_detection(self, query_analysis) -> str:
        """Handle Task 3: Technical signal detection"""
        try:
            if query_analysis.signal_type == "ma_breakout":
                period = query_analysis.period or 50  # Default 50-day MA
                threshold = query_analysis.threshold or 10  # Default 10%
                
                breakout_stocks = await self.technical_analyzer.find_ma_breakout_stocks(
                    period=period,
                    threshold=threshold
                )
                
                if not breakout_stocks:
                    return f"{period}일 이동평균을 {threshold}% 이상 상향 돌파한 종목이 없습니다."
                
                result = f"{period}일 이동평균을 {threshold}% 이상 상향 돌파한 종목:\n"
                for stock in breakout_stocks[:10]:
                    result += f"• {stock['name']}: {stock['breakout_percentage']:.1f}% 돌파\n"
                
                return result.strip()
                
        except Exception as e:
            return f"시그널 감지 처리 중 오류: {str(e)}"
    
    async def _handle_ambiguous_query(self, query_analysis) -> str:
        """Handle Task 4: Ambiguous meaning interpretation"""
        try:
            if query_analysis.intent == "recent_gainers":
                # "최근 많이 오른 주식"
                period = query_analysis.timeframe or "1w"  # Default 1 week
                
                gainers = await self.technical_analyzer.get_top_gainers(period=period, limit=10)
                
                result = f"최근 {period} 상승률 상위 종목:\n"
                for i, stock in enumerate(gainers, 1):
                    result += f"{i}. {stock['name']}: {stock['return_rate']:.1f}% 상승\n"
                
                return result.strip()
                
            elif query_analysis.intent == "fallen_stocks":
                # "고점 대비 많이 떨어진 주식"
                threshold = query_analysis.threshold or 20  # Default 20% down
                
                fallen_stocks = await self.technical_analyzer.get_fallen_from_high(
                    threshold=threshold,
                    limit=10
                )
                
                result = f"52주 고점 대비 {threshold}% 이상 하락한 종목:\n"
                for i, stock in enumerate(fallen_stocks, 1):
                    result += f"{i}. {stock['name']}: {stock['drop_percentage']:.1f}% 하락\n"
                
                return result.strip()
                
        except Exception as e:
            return f"모호한 질문 처리 중 오류: {str(e)}"
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.cache_manager:
            await self.cache_manager.cleanup()
        
        logger.info("FinAgent cleanup completed")