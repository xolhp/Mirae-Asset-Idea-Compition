"""
Enhanced FinAgent with all performance optimizations integrated
"""
import asyncio
import time
from typing import Dict, Any, Optional

import structlog
from app.core.config import settings
from app.core.performance_manager import PerformanceManager, PerformanceMode
from app.services.cache_manager import CacheManager
from app.services.stock_data_manager import StockDataManager
from app.services.technical_analyzer import TechnicalAnalyzer

logger = structlog.get_logger()

class EnhancedFinAgent:
    """
    성능 최적화가 적용된 고도화된 FinAgent
    
    주요 개선사항:
    - 5단계 성능 모드 (Ultra Fast ~ Comprehensive)
    - 예측적 캐싱 시스템
    - 배치 처리 최적화
    - 고도화된 프롬프트 엔지니어링
    - 응답 압축 및 스트리밍
    """
    
    def __init__(self):
        # 기본 컴포넌트
        self.cache_manager: Optional[CacheManager] = None
        self.stock_manager: Optional[StockDataManager] = None
        self.technical_analyzer: Optional[TechnicalAnalyzer] = None
        
        # 성능 최적화 매니저
        self.performance_manager: Optional[PerformanceManager] = None
        
        # 상태
        self.initialized = False
        self.enhanced_mode = True  # 고도화 모드 활성화
        
        # 성능 통계
        self.agent_stats = {
            "total_requests": 0,
            "enhanced_requests": 0,
            "fallback_requests": 0,
            "avg_response_time": 0.0,
            "performance_gains": 0.0
        }
    
    async def initialize(self):
        """Enhanced FinAgent 초기화"""
        try:
            logger.info("Initializing Enhanced FinAgent with performance optimizations...")
            
            # 1. 기본 컴포넌트 초기화
            self.cache_manager = CacheManager()
            await self.cache_manager.initialize()
            
            self.stock_manager = StockDataManager(self.cache_manager)
            await self.stock_manager.initialize()
            
            self.technical_analyzer = TechnicalAnalyzer()
            self.technical_analyzer.set_stock_manager(self.stock_manager)
            await self.technical_analyzer.initialize()
            
            # 2. 성능 최적화 매니저 초기화
            self.performance_manager = PerformanceManager(
                self.cache_manager, 
                self.stock_manager
            )
            await self.performance_manager.initialize()
            
            self.initialized = True
            logger.info("✅ Enhanced FinAgent initialization complete with all optimizations")
            
        except Exception as e:
            logger.error("❌ Failed to initialize Enhanced FinAgent", error=str(e))
            # 기본 모드로 폴백
            self.enhanced_mode = False
            await self._initialize_basic_mode()
    
    async def _initialize_basic_mode(self):
        """기본 모드 초기화 (폴백)"""
        try:
            if not self.cache_manager:
                self.cache_manager = CacheManager()
                await self.cache_manager.initialize()
            
            if not self.stock_manager:
                self.stock_manager = StockDataManager(self.cache_manager)
                await self.stock_manager.initialize()
            
            self.initialized = True
            logger.info("✅ Basic mode initialization complete")
            
        except Exception as e:
            logger.error("❌ Basic mode initialization failed", error=str(e))
            raise
    
    async def health_check(self) -> Dict[str, Any]:
        """Enhanced health check"""
        if not self.initialized:
            return {"status": "not_initialized", "healthy": False}
        
        health_status = {
            "status": "healthy",
            "healthy": True,
            "enhanced_mode": self.enhanced_mode,
            "timestamp": time.time(),
            "components": {}
        }
        
        try:
            # 기본 컴포넌트 체크
            if self.cache_manager:
                health_status["components"]["cache"] = await self.cache_manager.health_check()
            
            if self.stock_manager:
                health_status["components"]["stock_data"] = await self.stock_manager.health_check()
            
            if self.technical_analyzer:
                health_status["components"]["technical_analysis"] = await self.technical_analyzer.health_check()
            
            # 성능 최적화 컴포넌트 체크
            if self.enhanced_mode and self.performance_manager:
                health_status["components"]["performance_manager"] = {
                    "healthy": True,
                    "status": "operational"
                }
                
                # 성능 리포트 포함
                health_status["performance_report"] = self.performance_manager.get_performance_report()
            
            # 전체 건강 상태 결정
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
    
    async def process_question(self, question: str, 
                             performance_mode: Optional[str] = None) -> str:
        """
        Enhanced question processing with performance optimization
        
        Args:
            question: 사용자 질문
            performance_mode: 성능 모드 ("ultra_fast", "fast", "balanced", "accurate", "comprehensive")
        
        Returns:
            최적화된 응답
        """
        if not self.initialized:
            raise RuntimeError("Enhanced Agent not initialized")
        
        start_time = time.time()
        self.agent_stats["total_requests"] += 1
        
        try:
            # 성능 모드 파싱
            mode = None
            if performance_mode:
                try:
                    mode = PerformanceMode(performance_mode)
                except ValueError:
                    logger.warning("Invalid performance mode", mode=performance_mode)
            
            # Enhanced 모드 처리
            if self.enhanced_mode and self.performance_manager:
                result = await self.performance_manager.process_optimized_request(
                    question, preferred_mode=mode
                )
                
                self.agent_stats["enhanced_requests"] += 1
                
                # 메타데이터 로깅
                metadata = result.get("metadata", {})
                logger.info(
                    "Enhanced processing completed",
                    question=question,
                    mode=metadata.get("processing_mode"),
                    response_time=metadata.get("response_time"),
                    optimizations=metadata.get("optimizations_applied", [])
                )
                
                return result["answer"]
            
            else:
                # 기본 모드 폴백
                answer = await self._basic_processing(question)
                self.agent_stats["fallback_requests"] += 1
                
                logger.info(
                    "Basic processing completed",
                    question=question,
                    mode="basic_fallback"
                )
                
                return answer
            
        except Exception as e:
            logger.error("Enhanced processing failed", question=question, error=str(e))
            
            # 최종 폴백
            try:
                return await self._basic_processing(question)
            except Exception as fallback_error:
                logger.error("Fallback processing failed", error=str(fallback_error))
                return f"죄송합니다. 시스템 오류로 질문을 처리할 수 없습니다: {str(e)}"
        
        finally:
            # 성능 통계 업데이트
            response_time = time.time() - start_time
            self._update_agent_stats(response_time)
    
    async def _basic_processing(self, question: str) -> str:
        """기본 처리 모드 (원래 로직)"""
        
        # 간단한 규칙 기반 분석
        question_lower = question.lower()
        
        if any(word in question_lower for word in ["주가", "가격", "현재가"]):
            # 가격 조회
            if "삼성" in question_lower:
                stock_data = await self.stock_manager.get_stock_info("005930.KS")
                if stock_data:
                    return f"삼성전자의 현재 주가는 {stock_data['current_price']:,}원입니다."
            
            return "종목명을 명확히 알려주세요."
        
        elif "거래량" in question_lower and ("증가" in question_lower or "오른" in question_lower):
            # 거래량 급증 검색
            threshold = 15.0
            surge_stocks = await self.stock_manager.find_volume_surge_stocks(threshold)
            
            if surge_stocks:
                result = f"거래량이 전날 대비 {threshold}% 이상 증가한 종목:\n"
                for stock in surge_stocks[:5]:
                    result += f"• {stock['name']}: {stock['volume_change']:.1f}% 증가\n"
                return result.strip()
            else:
                return f"거래량이 전날 대비 {threshold}% 이상 증가한 종목이 없습니다."
        
        elif any(word in question_lower for word in ["이동평균", "돌파"]):
            # 기술적 분석
            breakout_stocks = await self.technical_analyzer.find_ma_breakout_stocks(
                period=50, threshold=10.0
            )
            
            if breakout_stocks:
                result = "50일 이동평균을 10% 이상 상향 돌파한 종목:\n"
                for stock in breakout_stocks[:5]:
                    result += f"• {stock['name']}: {stock['breakout_percentage']:.1f}% 돌파\n"
                return result.strip()
            else:
                return "50일 이동평균을 10% 이상 상향 돌파한 종목이 없습니다."
        
        elif any(word in question_lower for word in ["많이 오른", "상승", "급등"]):
            # 상승 종목
            gainers = await self.technical_analyzer.get_top_gainers(period="1w", limit=5)
            
            if gainers:
                result = "최근 1주일 상승률 상위 종목:\n"
                for i, stock in enumerate(gainers, 1):
                    result += f"{i}. {stock['name']}: {stock['return_rate']:.1f}% 상승\n"
                return result.strip()
            else:
                return "최근 상승 종목 정보를 조회할 수 없습니다."
        
        elif any(word in question_lower for word in ["떨어진", "하락", "고점 대비"]):
            # 하락 종목
            fallen_stocks = await self.technical_analyzer.get_fallen_from_high(threshold=20.0, limit=5)
            
            if fallen_stocks:
                result = "52주 고점 대비 20% 이상 하락한 종목:\n"
                for i, stock in enumerate(fallen_stocks, 1):
                    result += f"{i}. {stock['name']}: {stock['drop_percentage']:.1f}% 하락\n"
                return result.strip()
            else:
                return "해당 조건의 종목이 없습니다."
        
        else:
            return "죄송합니다. 질문의 의도를 파악할 수 없습니다. 다시 질문해주세요."
    
    def _update_agent_stats(self, response_time: float):
        """에이전트 통계 업데이트"""
        alpha = 0.1
        self.agent_stats["avg_response_time"] = (
            alpha * response_time + 
            (1 - alpha) * self.agent_stats["avg_response_time"]
        )
        
        # 성능 향상 계산
        if self.enhanced_mode:
            baseline_time = 2.0  # 기본 모드 예상 시간
            if response_time < baseline_time:
                gain = ((baseline_time - response_time) / baseline_time) * 100
                self.agent_stats["performance_gains"] = (
                    alpha * gain + 
                    (1 - alpha) * self.agent_stats["performance_gains"]
                )
    
    def get_agent_performance_summary(self) -> Dict[str, Any]:
        """에이전트 성능 요약"""
        total_requests = self.agent_stats["total_requests"]
        
        summary = {
            "agent_stats": self.agent_stats,
            "enhanced_usage_rate": (
                self.agent_stats["enhanced_requests"] / max(total_requests, 1)
            ) * 100,
            "fallback_rate": (
                self.agent_stats["fallback_requests"] / max(total_requests, 1)  
            ) * 100,
            "enhanced_mode_active": self.enhanced_mode
        }
        
        # 성능 매니저 리포트 포함
        if self.enhanced_mode and self.performance_manager:
            summary["performance_manager_report"] = self.performance_manager.get_performance_report()
        
        return summary
    
    async def cleanup(self):
        """Enhanced cleanup"""
        if self.performance_manager:
            await self.performance_manager.cleanup()
        
        if self.cache_manager:
            await self.cache_manager.cleanup()
        
        logger.info("Enhanced FinAgent cleanup completed")