"""
Predictive Caching System for Performance Optimization
"""
import asyncio
import time
from typing import Dict, Any, List, Set, Optional
from collections import defaultdict, deque
from datetime import datetime, timedelta

import structlog
from app.services.cache_manager import CacheManager

logger = structlog.get_logger()

class PredictiveCache:
    """
    지능형 예측 캐싱 시스템
    사용 패턴을 학습하여 미리 데이터를 준비
    """
    
    def __init__(self, cache_manager: CacheManager):
        self.cache = cache_manager
        
        # 사용 패턴 추적
        self.query_patterns = defaultdict(int)  # 질문 패턴별 빈도
        self.time_patterns = defaultdict(list)  # 시간대별 패턴
        self.sequence_patterns = deque(maxlen=100)  # 질문 순서 패턴
        self.symbol_popularity = defaultdict(int)  # 종목별 인기도
        
        # 예측 대상
        self.popular_symbols = set()
        self.hot_keywords = set()
        self.predicted_queries = set()
        
        # 배경 작업
        self.preload_task: Optional[asyncio.Task] = None
        self.pattern_update_task: Optional[asyncio.Task] = None
        
        # 통계
        self.stats = {
            "predictions_made": 0,
            "prediction_hits": 0,
            "preload_operations": 0,
            "pattern_updates": 0
        }
    
    async def initialize(self):
        """예측 캐싱 시스템 초기화"""
        await self._load_initial_patterns()
        
        # 배경 작업 시작
        self.preload_task = asyncio.create_task(self._preload_loop())
        self.pattern_update_task = asyncio.create_task(self._pattern_update_loop())
        
        logger.info("✅ Predictive Cache initialized")
    
    def record_query(self, question: str, analysis_result: Any):
        """질문 패턴 기록"""
        current_time = datetime.now()
        hour = current_time.hour
        
        # 질문 패턴 업데이트
        query_type = getattr(analysis_result, 'type', 'unknown')
        self.query_patterns[query_type] += 1
        
        # 시간대별 패턴
        self.time_patterns[hour].append(query_type)
        
        # 시퀀스 패턴
        self.sequence_patterns.append((query_type, time.time()))
        
        # 종목 인기도
        symbol = getattr(analysis_result, 'symbol', None)
        if symbol:
            self.symbol_popularity[symbol] += 1
        
        # 키워드 추출
        keywords = self._extract_keywords(question)
        for keyword in keywords:
            self.hot_keywords.add(keyword)
    
    async def predict_and_preload(self, question: str) -> List[str]:
        """질문 기반 예측 및 사전 로딩"""
        predictions = []
        
        try:
            # 1. 관련 종목 예측
            related_symbols = self._predict_related_symbols(question)
            
            # 2. 후속 질문 예측
            next_queries = self._predict_next_queries(question)
            
            # 3. 사전 로딩 작업
            preload_tasks = []
            
            for symbol in related_symbols[:3]:  # 상위 3개만
                preload_tasks.append(self._preload_symbol_data(symbol))
            
            for query in next_queries[:2]:  # 상위 2개만
                preload_tasks.append(self._preload_query_result(query))
            
            # 병렬 사전 로딩
            if preload_tasks:
                await asyncio.gather(*preload_tasks, return_exceptions=True)
                self.stats["preload_operations"] += len(preload_tasks)
            
            predictions = related_symbols + next_queries
            self.stats["predictions_made"] += len(predictions)
            
        except Exception as e:
            logger.error("Prediction failed", error=str(e))
        
        return predictions
    
    def _predict_related_symbols(self, question: str) -> List[str]:
        """관련 종목 예측"""
        question_lower = question.lower()
        related = []
        
        # 직접 언급된 종목
        symbol_keywords = {
            "삼성": "005930.KS",
            "하이닉스": "000660.KS",
            "카카오": "035720.KS",
            "네이버": "035420.KS",
            "현대": "005380.KS"
        }
        
        # 분야별 연관 종목
        sector_keywords = {
            "반도체": ["005930.KS", "000660.KS", "006400.KS"],
            "자동차": ["005380.KS", "000270.KS"],
            "it": ["035720.KS", "035420.KS"],
            "게임": ["035720.KS", "251270.KS"],
            "금융": ["055550.KS", "105560.KS"]
        }
        
        # 직접 매칭
        for keyword, symbol in symbol_keywords.items():
            if keyword in question_lower:
                related.append(symbol)
        
        # 분야별 매칭
        for sector, symbols in sector_keywords.items():
            if sector in question_lower:
                related.extend(symbols[:2])  # 분야당 상위 2개
        
        # 인기도 기반 추가
        if not related:
            popular = sorted(
                self.symbol_popularity.items(),
                key=lambda x: x[1],
                reverse=True
            )
            related.extend([symbol for symbol, _ in popular[:3]])
        
        return list(set(related))  # 중복 제거
    
    def _predict_next_queries(self, current_question: str) -> List[str]:
        """후속 질문 예측"""
        next_queries = []
        
        question_lower = current_question.lower()
        
        # 패턴 기반 예측
        if "주가" in question_lower:
            next_queries.extend([
                "거래량은?",
                "전일 대비 변화율은?",
                "52주 최고가는?"
            ])
        
        elif "거래량" in question_lower:
            next_queries.extend([
                "가격 변화는?",
                "다른 종목은?",
                "원인 분석"
            ])
        
        elif "급등" in question_lower or "상승" in question_lower:
            next_queries.extend([
                "하락 종목은?",
                "섹터별 현황은?",
                "원인은?"
            ])
        
        # 시간 기반 패턴
        current_hour = datetime.now().hour
        if current_hour in self.time_patterns:
            frequent_patterns = set(self.time_patterns[current_hour])
            for pattern in frequent_patterns:
                if pattern != self._classify_question(current_question):
                    next_queries.append(f"{pattern} 관련 질문")
        
        return next_queries[:5]  # 상위 5개만
    
    async def _preload_symbol_data(self, symbol: str):
        """종목 데이터 사전 로딩"""
        try:
            cache_keys = [
                f"stock_info:{symbol}",
                f"historical:{symbol}:1mo",
                f"volume_analysis:{symbol}"
            ]
            
            # 캐시에 없는 데이터만 로딩
            for key in cache_keys:
                cached = await self.cache.get(key)
                if cached is None:
                    # 실제 데이터 페칭은 StockDataManager를 통해
                    logger.debug("Preloading data", symbol=symbol, cache_key=key)
        
        except Exception as e:
            logger.debug("Preload failed", symbol=symbol, error=str(e))
    
    async def _preload_query_result(self, query: str):
        """질문 결과 사전 로딩"""
        try:
            # 자주 요청되는 질문들의 결과를 미리 준비
            cache_key = f"query_result:{hash(query)}"
            cached = await self.cache.get(cache_key)
            
            if cached is None:
                logger.debug("Preloading query result", query=query)
        
        except Exception as e:
            logger.debug("Query preload failed", query=query, error=str(e))
    
    async def _preload_loop(self):
        """배경 사전 로딩 루프"""
        while True:
            try:
                await asyncio.sleep(30)  # 30초마다
                
                # 인기 종목 데이터 사전 로딩
                popular_symbols = sorted(
                    self.symbol_popularity.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
                
                tasks = []
                for symbol, _ in popular_symbols:
                    tasks.append(self._preload_symbol_data(symbol))
                
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Preload loop error", error=str(e))
    
    async def _pattern_update_loop(self):
        """패턴 업데이트 루프"""
        while True:
            try:
                await asyncio.sleep(300)  # 5분마다
                
                # 패턴 정리 및 최적화
                self._cleanup_old_patterns()
                self._update_popular_symbols()
                self._update_hot_keywords()
                
                self.stats["pattern_updates"] += 1
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Pattern update error", error=str(e))
    
    def _cleanup_old_patterns(self):
        """오래된 패턴 정리"""
        current_time = time.time()
        cutoff_time = current_time - 3600  # 1시간 이전
        
        # 시퀀스 패턴에서 오래된 항목 제거
        while (self.sequence_patterns and 
               self.sequence_patterns[0][1] < cutoff_time):
            self.sequence_patterns.popleft()
    
    def _update_popular_symbols(self):
        """인기 종목 업데이트"""
        popular = sorted(
            self.symbol_popularity.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        self.popular_symbols = {symbol for symbol, _ in popular[:10]}
    
    def _update_hot_keywords(self):
        """핫 키워드 정리"""
        # 최대 20개 키워드만 유지
        if len(self.hot_keywords) > 20:
            # 실제로는 사용 빈도 기반으로 정리해야 함
            self.hot_keywords = set(list(self.hot_keywords)[:20])
    
    def _extract_keywords(self, question: str) -> List[str]:
        """질문에서 키워드 추출"""
        keywords = []
        
        # 간단한 키워드 추출
        important_words = [
            "급등", "급락", "상승", "하락", "돌파", "이탈",
            "거래량", "주가", "가격", "수익률", "배당"
        ]
        
        question_lower = question.lower()
        for word in important_words:
            if word in question_lower:
                keywords.append(word)
        
        return keywords
    
    def _classify_question(self, question: str) -> str:
        """질문 간단 분류"""
        question_lower = question.lower()
        
        if any(word in question_lower for word in ["주가", "가격"]):
            return "SIMPLE_QUERY"
        elif "거래량" in question_lower and "증가" in question_lower:
            return "CONDITION_SEARCH"
        elif any(word in question_lower for word in ["이동평균", "돌파"]):
            return "SIGNAL_DETECTION"
        else:
            return "AMBIGUOUS_INTERPRETATION"
    
    async def _load_initial_patterns(self):
        """초기 패턴 로딩"""
        # 일반적인 패턴 초기화
        common_patterns = {
            "SIMPLE_QUERY": 40,
            "CONDITION_SEARCH": 25,
            "AMBIGUOUS_INTERPRETATION": 20,
            "SIGNAL_DETECTION": 15
        }
        
        self.query_patterns.update(common_patterns)
        
        # 인기 종목 초기화
        popular_stocks = {
            "005930.KS": 100,  # 삼성전자
            "000660.KS": 80,   # SK하이닉스
            "035720.KS": 70,   # 카카오
            "035420.KS": 65,   # 네이버
            "005380.KS": 60    # 현대차
        }
        
        self.symbol_popularity.update(popular_stocks)
    
    def get_prediction_stats(self) -> Dict[str, Any]:
        """예측 성능 통계"""
        hit_rate = 0.0
        if self.stats["predictions_made"] > 0:
            hit_rate = (self.stats["prediction_hits"] / 
                       self.stats["predictions_made"]) * 100
        
        return {
            **self.stats,
            "prediction_hit_rate": hit_rate,
            "popular_symbols_count": len(self.popular_symbols),
            "hot_keywords_count": len(self.hot_keywords),
            "query_patterns_count": len(self.query_patterns)
        }
    
    async def cleanup(self):
        """정리 작업"""
        if self.preload_task:
            self.preload_task.cancel()
        if self.pattern_update_task:
            self.pattern_update_task.cancel()
        
        logger.info("Predictive Cache cleanup completed")