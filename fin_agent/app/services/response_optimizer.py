"""
Response Optimization System - Compression & Streaming
"""
import asyncio
import json
import gzip
import time
from typing import Dict, Any, List, AsyncGenerator, Optional
from dataclasses import dataclass
from enum import Enum

import structlog

logger = structlog.get_logger()

class ResponseMode(Enum):
    """응답 모드"""
    FAST = "fast"          # 빠른 응답 (압축된 핵심 정보)
    STANDARD = "standard"  # 표준 응답
    DETAILED = "detailed"  # 상세 응답
    STREAMING = "streaming" # 스트리밍 응답

@dataclass
class ResponseTemplate:
    """응답 템플릿"""
    template_id: str
    pattern: str
    variables: List[str]
    max_length: int
    
class ResponseOptimizer:
    """
    응답 최적화 시스템
    - 압축된 응답 생성
    - 스트리밍 응답
    - 템플릿 기반 빠른 응답
    """
    
    def __init__(self):
        # 응답 템플릿
        self.templates = {}
        
        # 압축 설정
        self.compression_threshold = 1000  # 1KB 이상일 때 압축
        
        # 성능 통계
        self.stats = {
            "responses_generated": 0,
            "compressed_responses": 0,
            "streaming_responses": 0,
            "avg_compression_ratio": 0.0,
            "avg_response_time": 0.0
        }
        
        self._initialize_templates()
    
    def _initialize_templates(self):
        """응답 템플릿 초기화"""
        
        # Task 1: 단순 조회 템플릿
        self.templates["simple_price"] = ResponseTemplate(
            template_id="simple_price",
            pattern="{symbol}의 현재 주가는 {price:,}원입니다.",
            variables=["symbol", "price"],
            max_length=50
        )
        
        self.templates["simple_volume"] = ResponseTemplate(
            template_id="simple_volume",
            pattern="{symbol}의 현재 거래량은 {volume:,}주입니다.",
            variables=["symbol", "volume"],
            max_length=50
        )
        
        # Task 2: 조건 검색 템플릿
        self.templates["volume_surge"] = ResponseTemplate(
            template_id="volume_surge",
            pattern="거래량이 전날 대비 {threshold}% 이상 증가한 종목:\n{stock_list}",
            variables=["threshold", "stock_list"],
            max_length=300
        )
        
        # Task 3: 시그널 감지 템플릿
        self.templates["ma_breakout"] = ResponseTemplate(
            template_id="ma_breakout", 
            pattern="{period}일 이동평균을 {threshold}% 이상 상향 돌파한 종목:\n{stock_list}",
            variables=["period", "threshold", "stock_list"],
            max_length=300
        )
        
        # Task 4: 모호한 의미 템플릿
        self.templates["recent_gainers"] = ResponseTemplate(
            template_id="recent_gainers",
            pattern="최근 {timeframe} 상승률 상위 종목:\n{stock_list}",
            variables=["timeframe", "stock_list"],
            max_length=300
        )
        
        # 오류 템플릿
        self.templates["error"] = ResponseTemplate(
            template_id="error",
            pattern="죄송합니다. {error_type}: {message}",
            variables=["error_type", "message"],
            max_length=100
        )
    
    async def generate_optimized_response(self, query_analysis: Any, data: Any, 
                                        mode: ResponseMode = ResponseMode.STANDARD) -> str:
        """최적화된 응답 생성"""
        start_time = time.time()
        
        try:
            if mode == ResponseMode.FAST:
                response = await self._generate_fast_response(query_analysis, data)
            elif mode == ResponseMode.DETAILED:
                response = await self._generate_detailed_response(query_analysis, data)
            elif mode == ResponseMode.STREAMING:
                # 스트리밍은 별도 메서드
                response = "스트리밍 모드는 stream_response() 메서드를 사용하세요."
            else:
                response = await self._generate_standard_response(query_analysis, data)
            
            # 압축 고려
            if len(response) > self.compression_threshold:
                compressed = await self._compress_response(response)
                if len(compressed) < len(response) * 0.8:  # 20% 이상 압축되면 사용
                    self.stats["compressed_responses"] += 1
                    response = compressed
            
            # 통계 업데이트
            response_time = time.time() - start_time
            self._update_stats(response_time)
            
            return response
            
        except Exception as e:
            logger.error("Response generation failed", error=str(e))
            return self._generate_error_response("처리 오류", str(e))
    
    async def _generate_fast_response(self, query_analysis: Any, data: Any) -> str:
        """빠른 응답 생성 (핵심 정보만)"""
        
        query_type = getattr(query_analysis, 'type', 'unknown')
        
        if query_type == "SIMPLE_QUERY":
            data_type = getattr(query_analysis, 'data_type', 'price')
            symbol_name = getattr(query_analysis, 'symbol', '종목')
            
            if data_type == "price" and data:
                template = self.templates["simple_price"]
                return template.pattern.format(
                    symbol=symbol_name,
                    price=int(data.get('current_price', 0))
                )
            elif data_type == "volume" and data:
                template = self.templates["simple_volume"]
                return template.pattern.format(
                    symbol=symbol_name,
                    volume=int(data.get('volume', 0))
                )
        
        elif query_type == "CONDITION_SEARCH" and data:
            threshold = getattr(query_analysis, 'threshold', 15)
            stock_list = self._format_stock_list_fast(data[:3])  # 상위 3개만
            
            template = self.templates["volume_surge"]
            return template.pattern.format(
                threshold=threshold,
                stock_list=stock_list
            )
        
        elif query_type == "SIGNAL_DETECTION" and data:
            period = getattr(query_analysis, 'period', 50)
            threshold = getattr(query_analysis, 'threshold', 10)
            stock_list = self._format_stock_list_fast(data[:3])
            
            template = self.templates["ma_breakout"]
            return template.pattern.format(
                period=period,
                threshold=threshold,
                stock_list=stock_list
            )
        
        elif query_type == "AMBIGUOUS_INTERPRETATION" and data:
            timeframe = getattr(query_analysis, 'timeframe', '1w')
            stock_list = self._format_stock_list_fast(data[:3])
            
            template = self.templates["recent_gainers"]
            return template.pattern.format(
                timeframe=timeframe,
                stock_list=stock_list
            )
        
        return "요청하신 정보를 처리할 수 없습니다."
    
    async def _generate_standard_response(self, query_analysis: Any, data: Any) -> str:
        """표준 응답 생성"""
        
        # 빠른 응답을 기반으로 하되 더 많은 정보 포함
        fast_response = await self._generate_fast_response(query_analysis, data)
        
        # 추가 정보가 있으면 포함
        if data and isinstance(data, (list, dict)):
            if isinstance(data, list) and len(data) > 3:
                additional_info = f"\n\n전체 {len(data)}개 종목 중 상위 결과입니다."
                fast_response += additional_info
        
        return fast_response
    
    async def _generate_detailed_response(self, query_analysis: Any, data: Any) -> str:
        """상세 응답 생성"""
        
        standard_response = await self._generate_standard_response(query_analysis, data)
        
        # 상세 정보 추가
        query_type = getattr(query_analysis, 'type', 'unknown')
        
        if query_type == "SIMPLE_QUERY" and data:
            additional_details = self._add_price_details(data)
            standard_response += additional_details
        
        elif query_type in ["CONDITION_SEARCH", "SIGNAL_DETECTION"] and data:
            if len(data) > 3:
                extended_list = self._format_stock_list_detailed(data[3:7])  # 4-7위
                standard_response += f"\n\n추가 종목:\n{extended_list}"
        
        # 분석 신뢰도 정보
        confidence = getattr(query_analysis, 'confidence', 0)
        if confidence > 0:
            standard_response += f"\n\n(분석 신뢰도: {confidence:.1%})"
        
        return standard_response
    
    def _format_stock_list_fast(self, stocks: List[Dict]) -> str:
        """빠른 종목 리스트 포맷"""
        if not stocks:
            return "해당 종목이 없습니다."
        
        lines = []
        for stock in stocks:
            name = stock.get('name', '알 수 없음')
            value = stock.get('volume_change') or stock.get('return_rate') or stock.get('breakout_percentage')
            
            if value is not None:
                lines.append(f"• {name}: {value:.1f}%")
            else:
                lines.append(f"• {name}")
        
        return "\n".join(lines)
    
    def _format_stock_list_detailed(self, stocks: List[Dict]) -> str:
        """상세 종목 리스트 포맷"""
        if not stocks:
            return ""
        
        lines = []
        for i, stock in enumerate(stocks, 1):
            name = stock.get('name', '알 수 없음')
            symbol = stock.get('symbol', '')
            value = stock.get('volume_change') or stock.get('return_rate') or stock.get('breakout_percentage')
            
            if value is not None:
                lines.append(f"{i}. {name}({symbol}): {value:.1f}%")
            else:
                lines.append(f"{i}. {name}({symbol})")
        
        return "\n".join(lines)
    
    def _add_price_details(self, data: Dict) -> str:
        """가격 정보 상세 내용 추가"""
        details = []
        
        if 'price_change' in data:
            change = data['price_change']
            if change > 0:
                details.append(f"전일 대비 +{change:.2f}% 상승")
            elif change < 0:
                details.append(f"전일 대비 {change:.2f}% 하락")
        
        if 'volume' in data:
            volume = data['volume']
            details.append(f"거래량: {volume:,}주")
        
        if 'high' in data and 'low' in data:
            high = data['high']
            low = data['low']
            details.append(f"일중 최고가: {high:,}원, 최저가: {low:,}원")
        
        if details:
            return "\n\n" + " | ".join(details)
        
        return ""
    
    async def stream_response(self, query_analysis: Any, data: Any) -> AsyncGenerator[str, None]:
        """스트리밍 응답 생성"""
        
        self.stats["streaming_responses"] += 1
        
        try:
            # 즉시 응답 시작
            yield "분석 중..."
            await asyncio.sleep(0.1)
            
            # 단계별 응답
            query_type = getattr(query_analysis, 'type', 'unknown')
            
            if query_type == "SIMPLE_QUERY":
                yield "\r종목 정보를 조회했습니다."
                await asyncio.sleep(0.1)
                
                final_response = await self._generate_fast_response(query_analysis, data)
                yield f"\r{final_response}"
            
            elif query_type in ["CONDITION_SEARCH", "SIGNAL_DETECTION"]:
                yield "\r조건에 맞는 종목을 검색 중..."
                await asyncio.sleep(0.2)
                
                if data:
                    yield f"\r{len(data)}개 종목을 발견했습니다."
                    await asyncio.sleep(0.1)
                    
                    # 점진적으로 결과 출력
                    for i, stock in enumerate(data[:5], 1):
                        name = stock.get('name', '알 수 없음')
                        yield f"\n{i}. {name}"
                        await asyncio.sleep(0.05)
                else:
                    yield "\r조건에 맞는 종목이 없습니다."
            
            elif query_type == "AMBIGUOUS_INTERPRETATION":
                yield "\r의미를 분석하고 있습니다..."
                await asyncio.sleep(0.2)
                
                yield "\r관련 종목을 검색했습니다."
                await asyncio.sleep(0.1)
                
                final_response = await self._generate_fast_response(query_analysis, data)
                yield f"\r{final_response}"
            
        except Exception as e:
            yield f"\r오류가 발생했습니다: {str(e)}"
    
    async def _compress_response(self, response: str) -> str:
        """응답 압축"""
        try:
            # 간단한 텍스트 압축 (실제로는 gzip 등 사용)
            # 여기서는 중복 제거와 단축형 사용
            compressed = response
            
            # 중복 구문 제거
            replacements = {
                "거래량이 전날 대비": "거래량↑",
                "이동평균을 상향 돌파한": "MA돌파",
                "상승률 상위": "상승↑",
                "하락률 상위": "하락↓"
            }
            
            for original, shortened in replacements.items():
                compressed = compressed.replace(original, shortened)
            
            return compressed
            
        except Exception as e:
            logger.error("Response compression failed", error=str(e))
            return response
    
    def _generate_error_response(self, error_type: str, message: str) -> str:
        """오류 응답 생성"""
        template = self.templates["error"]
        return template.pattern.format(
            error_type=error_type,
            message=message[:50]  # 메시지 길이 제한
        )
    
    def _update_stats(self, response_time: float):
        """통계 업데이트"""
        self.stats["responses_generated"] += 1
        
        # 이동 평균 업데이트
        alpha = 0.1
        self.stats["avg_response_time"] = (
            alpha * response_time + 
            (1 - alpha) * self.stats["avg_response_time"]
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """통계 반환"""
        total_responses = self.stats["responses_generated"]
        
        return {
            **self.stats,
            "compression_rate": (
                self.stats["compressed_responses"] / max(total_responses, 1)
            ) * 100,
            "streaming_rate": (
                self.stats["streaming_responses"] / max(total_responses, 1)
            ) * 100,
            "template_count": len(self.templates)
        }