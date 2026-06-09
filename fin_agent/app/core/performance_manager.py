"""
Integrated Performance Manager - 모든 최적화 기법 통합
"""
import asyncio
import time
from typing import Dict, Any, Optional, List
from enum import Enum

import structlog
from app.services.advanced_nlp_processor import AdvancedNLPProcessor, ResponseMode
from app.services.predictive_cache import PredictiveCache
from app.services.batch_processor import BatchProcessor
from app.services.response_optimizer import ResponseOptimizer
from app.services.cache_manager import CacheManager
from app.services.stock_data_manager import StockDataManager

logger = structlog.get_logger()

class PerformanceMode(Enum):
    """성능 모드"""
    ULTRA_FAST = "ultra_fast"      # 0.5초 목표 - 캐시 + 템플릿
    FAST = "fast"                  # 1.0초 목표 - 빠른 분석
    BALANCED = "balanced"          # 1.5초 목표 - 균형
    ACCURATE = "accurate"          # 2.0초 목표 - 정확도 우선
    COMPREHENSIVE = "comprehensive" # 3.0초 목표 - 상세 분석

class PerformanceManager:
    """
    통합 성능 최적화 매니저
    모든 최적화 기법을 조합하여 최고 성능 달성
    """
    
    def __init__(self, cache_manager: CacheManager, stock_manager: StockDataManager):
        self.cache_manager = cache_manager
        self.stock_manager = stock_manager
        
        # 최적화 컴포넌트들
        self.advanced_nlp = AdvancedNLPProcessor()
        self.predictive_cache = PredictiveCache(cache_manager)
        self.batch_processor = BatchProcessor(stock_manager)
        self.response_optimizer = ResponseOptimizer()
        
        # 성능 설정
        self.current_mode = PerformanceMode.BALANCED
        self.auto_mode_enabled = True
        
        # 성능 임계값
        self.performance_thresholds = {
            PerformanceMode.ULTRA_FAST: 0.5,
            PerformanceMode.FAST: 1.0,
            PerformanceMode.BALANCED: 1.5,
            PerformanceMode.ACCURATE: 2.0,
            PerformanceMode.COMPREHENSIVE: 3.0
        }
        
        # 통합 통계
        self.integrated_stats = {
            "total_requests": 0,
            "mode_distribution": {mode.value: 0 for mode in PerformanceMode},
            "avg_response_times": {mode.value: 0.0 for mode in PerformanceMode},
            "cache_optimization_gains": 0.0,
            "batch_optimization_gains": 0.0,
            "nlp_optimization_gains": 0.0,
            "overall_efficiency": 0.0
        }
        
        # 부하 추적
        self.current_load = 0
        self.max_concurrent_requests = 50
    
    async def initialize(self):
        """성능 매니저 초기화"""
        await self.predictive_cache.initialize()
        await self.batch_processor.initialize()
        
        logger.info("🚀 Performance Manager initialized with all optimizations")
    
    async def process_optimized_request(self, question: str, 
                                      preferred_mode: Optional[PerformanceMode] = None) -> Dict[str, Any]:
        """최적화된 요청 처리"""
        start_time = time.time()
        request_id = f"req_{int(start_time * 1000)}"
        
        try:
            # 부하 확인 및 모드 결정
            processing_mode = await self._determine_processing_mode(preferred_mode)
            
            # 부하 증가
            self.current_load += 1
            
            logger.info("Processing optimized request", 
                       request_id=request_id,
                       question=question,
                       mode=processing_mode.value,
                       current_load=self.current_load)
            
            # 예측적 캐싱 활성화
            predictions = await self.predictive_cache.predict_and_preload(question)
            
            # 모드별 최적화 전략 적용
            result = await self._execute_optimized_processing(
                question, processing_mode, request_id
            )
            
            # 패턴 기록
            self.predictive_cache.record_query(question, result.get('analysis'))
            
            # 통계 업데이트
            response_time = time.time() - start_time
            await self._update_integrated_stats(processing_mode, response_time, result)
            
            # 응답 최적화
            optimized_response = await self._optimize_final_response(
                result, processing_mode, response_time
            )
            
            return {
                "answer": optimized_response,
                "metadata": {
                    "processing_mode": processing_mode.value,
                    "response_time": response_time,
                    "request_id": request_id,
                    "predictions": predictions,
                    "optimizations_applied": result.get('optimizations', [])
                }
            }
            
        except Exception as e:
            logger.error("Optimized processing failed", 
                        request_id=request_id, error=str(e))
            
            # 폴백: 기본 처리
            fallback_response = await self._fallback_processing(question)
            return {
                "answer": fallback_response,
                "metadata": {
                    "processing_mode": "fallback",
                    "response_time": time.time() - start_time,
                    "request_id": request_id,
                    "error": str(e)
                }
            }
        
        finally:
            # 부하 감소
            self.current_load = max(0, self.current_load - 1)
    
    async def _determine_processing_mode(self, preferred_mode: Optional[PerformanceMode]) -> PerformanceMode:
        """처리 모드 결정"""
        
        if preferred_mode:
            return preferred_mode
        
        if not self.auto_mode_enabled:
            return self.current_mode
        
        # 자동 모드: 현재 부하에 따른 모드 결정
        load_ratio = self.current_load / self.max_concurrent_requests
        
        if load_ratio > 0.8:  # 높은 부하
            return PerformanceMode.ULTRA_FAST
        elif load_ratio > 0.6:  # 중간 부하
            return PerformanceMode.FAST
        elif load_ratio > 0.3:  # 낮은 부하
            return PerformanceMode.BALANCED
        else:  # 여유 있음
            return PerformanceMode.ACCURATE
    
    async def _execute_optimized_processing(self, question: str, 
                                          mode: PerformanceMode, 
                                          request_id: str) -> Dict[str, Any]:
        """모드별 최적화 처리 실행"""
        
        optimizations_applied = []
        
        if mode == PerformanceMode.ULTRA_FAST:
            return await self._ultra_fast_processing(question, optimizations_applied)
        
        elif mode == PerformanceMode.FAST:
            return await self._fast_processing(question, optimizations_applied)
        
        elif mode == PerformanceMode.BALANCED:
            return await self._balanced_processing(question, optimizations_applied)
        
        elif mode == PerformanceMode.ACCURATE:
            return await self._accurate_processing(question, optimizations_applied)
        
        else:  # COMPREHENSIVE
            return await self._comprehensive_processing(question, optimizations_applied)
    
    async def _ultra_fast_processing(self, question: str, optimizations: List[str]) -> Dict[str, Any]:
        """초고속 처리 (0.5초 목표)"""
        
        # 1. 캐시 최우선 확인
        cache_key = self.cache_manager.get_cache_key("ultra_fast", question=question)
        cached_result = await self.cache_manager.get(cache_key)
        
        if cached_result:
            optimizations.append("cache_hit")
            return {
                "answer": cached_result,
                "analysis": {"type": "CACHED", "confidence": 0.9},
                "optimizations": optimizations
            }
        
        # 2. 빠른 분류 + 템플릿 응답
        analysis = await self.advanced_nlp.analyze_question_advanced(question, fast_mode=True)
        optimizations.append("fast_nlp")
        
        # 3. 최소한의 데이터만 조회
        if analysis.symbol:
            # 개별 조회 (배치 처리 없이)
            basic_data = await self.stock_manager.get_stock_info(analysis.symbol)
            data = [basic_data] if basic_data else []
        else:
            # 캐시된 인기 종목 데이터 사용
            data = await self._get_cached_popular_data()
        
        optimizations.append("minimal_data")
        
        # 4. 빠른 응답 생성
        response = await self.response_optimizer.generate_optimized_response(
            analysis, data, ResponseMode.FAST
        )
        optimizations.append("template_response")
        
        # 5. 결과 캐시
        await self.cache_manager.set(cache_key, response, tier="l1")
        
        return {
            "answer": response,
            "analysis": analysis,
            "data": data,
            "optimizations": optimizations
        }
    
    async def _fast_processing(self, question: str, optimizations: List[str]) -> Dict[str, Any]:
        """빠른 처리 (1.0초 목표)"""
        
        # 1. L2 캐시 확인
        cache_key = self.cache_manager.get_cache_key("fast", question=question)
        cached_result = await self.cache_manager.get(cache_key)
        
        if cached_result:
            optimizations.append("cache_hit")
            return cached_result
        
        # 2. 빠른 NLP 분석
        analysis = await self.advanced_nlp.analyze_question_advanced(question, fast_mode=True)
        optimizations.append("fast_nlp")
        
        # 3. 배치 처리로 데이터 조회
        if analysis.symbol:
            data = await self.batch_processor.process_request(
                analysis.symbol, "info", priority=1, timeout=2.0
            )
            data = [data] if data else []
        else:
            # 인기 종목 배치 조회
            data = await self._batch_get_popular_stocks(5)
        
        optimizations.append("batch_processing")
        
        # 4. 표준 응답 생성
        response = await self.response_optimizer.generate_optimized_response(
            analysis, data, ResponseMode.STANDARD
        )
        
        result = {
            "answer": response,
            "analysis": analysis,
            "data": data,
            "optimizations": optimizations
        }
        
        # 5. 캐시 저장
        await self.cache_manager.set(cache_key, result, tier="l2")
        
        return result
    
    async def _balanced_processing(self, question: str, optimizations: List[str]) -> Dict[str, Any]:
        """균형 처리 (1.5초 목표)"""
        
        # 1. 상세 NLP 분석
        analysis = await self.advanced_nlp.analyze_question_advanced(question, fast_mode=False)
        optimizations.append("detailed_nlp")
        
        # 2. 조건에 따른 데이터 수집
        if analysis.type == "CONDITION_SEARCH":
            data = await self.stock_manager.find_volume_surge_stocks(
                analysis.threshold or 15.0
            )
        elif analysis.type == "SIGNAL_DETECTION":
            from app.services.technical_analyzer import TechnicalAnalyzer
            analyzer = TechnicalAnalyzer()
            analyzer.set_stock_manager(self.stock_manager)
            data = await analyzer.find_ma_breakout_stocks(
                period=analysis.period or 50,
                threshold=analysis.threshold or 10.0
            )
        else:
            # 배치 처리
            data = await self._batch_get_relevant_data(analysis)
        
        optimizations.append("targeted_data_collection")
        
        # 3. 표준 응답 생성
        response = await self.response_optimizer.generate_optimized_response(
            analysis, data, ResponseMode.STANDARD
        )
        
        return {
            "answer": response,
            "analysis": analysis,
            "data": data,
            "optimizations": optimizations
        }
    
    async def _accurate_processing(self, question: str, optimizations: List[str]) -> Dict[str, Any]:
        """정확 처리 (2.0초 목표)"""
        
        # 1. 최고 품질 NLP 분석
        analysis = await self.advanced_nlp.analyze_question_advanced(question, fast_mode=False)
        optimizations.append("high_quality_nlp")
        
        # 2. 포괄적 데이터 수집
        data = await self._comprehensive_data_collection(analysis)
        optimizations.append("comprehensive_data")
        
        # 3. 교차 검증
        validated_data = await self._validate_results(analysis, data)
        optimizations.append("data_validation")
        
        # 4. 상세 응답 생성
        response = await self.response_optimizer.generate_optimized_response(
            analysis, validated_data, ResponseMode.DETAILED
        )
        
        return {
            "answer": response,
            "analysis": analysis,
            "data": validated_data,
            "optimizations": optimizations
        }
    
    async def _comprehensive_processing(self, question: str, optimizations: List[str]) -> Dict[str, Any]:
        """종합 처리 (3.0초 목표)"""
        
        # 모든 최적화 기법 활용한 최고 품질 분석
        # (실제 구현에서는 더 상세한 분석 로직 필요)
        
        analysis = await self.advanced_nlp.analyze_question_advanced(question, fast_mode=False)
        data = await self._comprehensive_data_collection(analysis)
        validated_data = await self._validate_results(analysis, data)
        
        response = await self.response_optimizer.generate_optimized_response(
            analysis, validated_data, ResponseMode.DETAILED
        )
        
        optimizations.extend([
            "comprehensive_nlp", "full_data_collection", 
            "advanced_validation", "detailed_response"
        ])
        
        return {
            "answer": response,
            "analysis": analysis,
            "data": validated_data,
            "optimizations": optimizations
        }
    
    async def _get_cached_popular_data(self) -> List[Dict[str, Any]]:
        """캐시된 인기 종목 데이터 조회"""
        cache_key = "popular_stocks_basic"
        cached = await self.cache_manager.get(cache_key)
        
        if cached:
            return cached
        
        # 기본 인기 종목 데이터
        default_data = [
            {"name": "삼성전자", "symbol": "005930.KS", "current_price": 75000},
            {"name": "SK하이닉스", "symbol": "000660.KS", "current_price": 120000},
            {"name": "카카오", "symbol": "035720.KS", "current_price": 45000}
        ]
        
        await self.cache_manager.set(cache_key, default_data, tier="l2")
        return default_data
    
    async def _batch_get_popular_stocks(self, count: int = 5) -> List[Dict[str, Any]]:
        """인기 종목 배치 조회"""
        popular_symbols = ["005930.KS", "000660.KS", "035720.KS", "035420.KS", "005380.KS"]
        
        tasks = []
        for symbol in popular_symbols[:count]:
            task = self.batch_processor.process_request(symbol, "info", priority=2)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        valid_results = []
        for result in results:
            if isinstance(result, dict):
                valid_results.append(result)
        
        return valid_results
    
    async def _batch_get_relevant_data(self, analysis) -> List[Dict[str, Any]]:
        """분석 결과에 따른 관련 데이터 배치 조회"""
        # 분석 타입에 따른 관련 데이터 수집 로직
        if analysis.symbol:
            data = await self.batch_processor.process_request(analysis.symbol, "info")
            return [data] if data else []
        else:
            return await self._batch_get_popular_stocks()
    
    async def _comprehensive_data_collection(self, analysis) -> List[Dict[str, Any]]:
        """포괄적 데이터 수집"""
        # 모든 관련 데이터 수집
        return await self._batch_get_relevant_data(analysis)
    
    async def _validate_results(self, analysis, data) -> List[Dict[str, Any]]:
        """결과 검증"""
        # 데이터 품질 검증 로직
        if not data:
            return []
        
        # 기본 검증: 필수 필드 확인
        validated = []
        for item in data:
            if isinstance(item, dict) and item.get('name'):
                validated.append(item)
        
        return validated
    
    async def _optimize_final_response(self, result: Dict[str, Any], 
                                     mode: PerformanceMode, 
                                     response_time: float) -> str:
        """최종 응답 최적화"""
        
        response = result.get("answer", "응답을 생성할 수 없습니다.")
        
        # 응답 시간이 목표를 초과하면 압축 응답 고려
        target_time = self.performance_thresholds[mode]
        if response_time > target_time * 1.2:  # 20% 초과시
            # 다음번에는 더 빠른 모드 사용 권장
            response += f"\n\n(응답 시간: {response_time:.2f}초)"
        
        return response
    
    async def _fallback_processing(self, question: str) -> str:
        """폴백 처리"""
        return "죄송합니다. 시스템 부하로 인해 요청을 처리할 수 없습니다. 잠시 후 다시 시도해주세요."
    
    async def _update_integrated_stats(self, mode: PerformanceMode, 
                                     response_time: float, 
                                     result: Dict[str, Any]):
        """통합 통계 업데이트"""
        self.integrated_stats["total_requests"] += 1
        self.integrated_stats["mode_distribution"][mode.value] += 1
        
        # 모드별 평균 응답시간 업데이트
        alpha = 0.1
        current_avg = self.integrated_stats["avg_response_times"][mode.value]
        self.integrated_stats["avg_response_times"][mode.value] = (
            alpha * response_time + (1 - alpha) * current_avg
        )
        
        # 최적화 효과 계산
        optimizations = result.get("optimizations", [])
        if "cache_hit" in optimizations:
            self.integrated_stats["cache_optimization_gains"] += 0.1
        if "batch_processing" in optimizations:
            self.integrated_stats["batch_optimization_gains"] += 0.1
        if "fast_nlp" in optimizations:
            self.integrated_stats["nlp_optimization_gains"] += 0.1
    
    def get_performance_report(self) -> Dict[str, Any]:
        """성능 리포트 생성"""
        
        # 개별 컴포넌트 통계
        nlp_stats = self.advanced_nlp.get_performance_stats()
        cache_stats = self.predictive_cache.get_prediction_stats()
        batch_stats = self.batch_processor.get_stats()
        response_stats = self.response_optimizer.get_stats()
        
        # 전체 효율성 계산
        total_optimizations = sum([
            self.integrated_stats["cache_optimization_gains"],
            self.integrated_stats["batch_optimization_gains"],
            self.integrated_stats["nlp_optimization_gains"]
        ])
        
        total_requests = max(self.integrated_stats["total_requests"], 1)
        overall_efficiency = (total_optimizations / total_requests) * 100
        
        return {
            "summary": {
                "total_requests": self.integrated_stats["total_requests"],
                "current_load": self.current_load,
                "current_mode": self.current_mode.value,
                "overall_efficiency": overall_efficiency
            },
            "mode_performance": {
                "distribution": self.integrated_stats["mode_distribution"],
                "avg_response_times": self.integrated_stats["avg_response_times"]
            },
            "component_stats": {
                "nlp": nlp_stats,
                "predictive_cache": cache_stats,
                "batch_processor": batch_stats,
                "response_optimizer": response_stats
            },
            "optimization_gains": {
                "cache": self.integrated_stats["cache_optimization_gains"],
                "batch": self.integrated_stats["batch_optimization_gains"],
                "nlp": self.integrated_stats["nlp_optimization_gains"]
            }
        }
    
    async def cleanup(self):
        """정리 작업"""
        await self.predictive_cache.cleanup()
        await self.batch_processor.cleanup()
        
        logger.info("Performance Manager cleanup completed")