"""
Advanced NLP Processor with optimized prompts and performance
"""
import asyncio
import json
import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

import structlog
import requests
from app.core.config import settings

logger = structlog.get_logger()

@dataclass 
class AdvancedQueryAnalysis:
    """Enhanced query analysis with confidence and reasoning"""
    type: str
    symbol: Optional[str] = None
    category: Optional[str] = None
    data_type: Optional[str] = None
    condition: Optional[str] = None
    threshold: Optional[float] = None
    period: Optional[int] = None
    timeframe: Optional[str] = None
    signal_type: Optional[str] = None
    intent: Optional[str] = None
    confidence: float = 0.0
    reasoning_chain: List[str] = None
    context_hints: List[str] = None

class AdvancedNLPProcessor:
    """
    Advanced NLP processor with optimized prompts and performance
    """
    
    def __init__(self):
        self.api_key = settings.CLOVA_STUDIO_API_KEY
        self.apigw_key = settings.CLOVA_APIGW_KEY
        self.url = "https://clovastudio.stream.ntruss.com/testapp/v1/chat-completions/HCX-003"
        
        # 성능 최적화를 위한 설정
        self.max_tokens_fast = 128  # 빠른 응답용
        self.max_tokens_detailed = 512  # 상세 분석용
        self.temperature_analysis = 0.1  # 분석용 (일관성)
        self.temperature_creative = 0.3  # 해석용 (창의성)
        
        # 프롬프트 캐시
        self.prompt_cache = {}
        
        # 성능 통계
        self.stats = {
            "total_requests": 0,
            "fast_requests": 0,
            "detailed_requests": 0,
            "avg_response_time": 0.0,
            "cache_hits": 0
        }
        
        self._initialize_prompts()
    
    def _initialize_prompts(self):
        """고도화된 프롬프트 템플릿 초기화"""
        
        # 1. Chain-of-Thought 프롬프트
        self.cot_system_prompt = """당신은 한국 주식시장 전문 AI 분석가입니다. 

분석 과정:
1. 질문 이해: 사용자가 무엇을 원하는지 파악
2. 데이터 분류: 필요한 정보 유형 결정  
3. 조건 추출: 구체적인 수치나 조건 식별
4. 응답 구조화: 명확하고 실용적인 답변 형태 결정

분류 체계:
- SIMPLE_QUERY: 특정 종목의 직접적 정보 (가격, 거래량 등)
- CONDITION_SEARCH: 조건을 만족하는 종목 검색
- SIGNAL_DETECTION: 기술적 분석 기반 매매 신호
- AMBIGUOUS_INTERPRETATION: 모호한 표현의 의미 해석

응답 형식 (JSON):
{
  "reasoning": ["분석단계1", "분석단계2", "결론"],
  "type": "분류",
  "symbol": "종목코드(해당시)",
  "parameters": {"key": "value"},
  "confidence": 0.95
}"""

        # 2. Few-shot Examples 프롬프트
        self.few_shot_examples = [
            {
                "user": "삼성전자 주가가 얼마야?",
                "assistant": """{
  "reasoning": ["사용자가 특정 종목의 현재 가격을 질문", "삼성전자 = 005930.KS", "단순 조회 유형"],
  "type": "SIMPLE_QUERY", 
  "symbol": "005930.KS",
  "parameters": {"data_type": "price"},
  "confidence": 0.98
}"""
            },
            {
                "user": "거래량이 평소보다 2배 이상 증가한 종목 찾아줘",
                "assistant": """{
  "reasoning": ["거래량 증가 조건 검색", "2배 = 100% 증가", "조건 검색 유형"],
  "type": "CONDITION_SEARCH",
  "parameters": {"condition": "volume_surge", "threshold": 100.0},
  "confidence": 0.95
}"""
            },
            {
                "user": "최근에 많이 오른 주식 추천해줘",
                "assistant": """{
  "reasoning": ["모호한 표현 해석 필요", "최근 = 1주일로 가정", "상승 종목 검색"],
  "type": "AMBIGUOUS_INTERPRETATION",
  "parameters": {"intent": "recent_gainers", "timeframe": "1w"},
  "confidence": 0.85
}"""
            }
        ]
        
        # 3. 도메인 특화 프롬프트
        self.domain_context = """
한국 주식시장 컨텍스트:
- 주요 종목: 삼성전자, SK하이닉스, 카카오, 네이버, 현대차 등
- 거래시간: 09:00-15:30 (한국시간)
- 주요 지수: KOSPI, KOSDAQ
- 분야별 대표종목 정보 활용

금융 용어 매핑:
- "급등" = 일일 5%+ 상승
- "급락" = 일일 5%+ 하락  
- "거래량 급증" = 평균 대비 200%+ 증가
- "고점 돌파" = 52주 최고가 갱신
- "지지선 이탈" = 주요 지지가격대 하향 돌파
"""

        # 4. 빠른 분류용 경량 프롬프트
        self.fast_classification_prompt = """주식 질문 분류기. 다음 중 하나로 분류:
1: 가격/거래량 조회 
2: 조건 검색
3: 기술적 신호
4: 모호한 질문

응답: 숫자만"""

    async def analyze_question_advanced(self, question: str, fast_mode: bool = False) -> AdvancedQueryAnalysis:
        """고도화된 질문 분석"""
        start_time = time.time()
        
        try:
            if fast_mode:
                # 빠른 분류 모드 (성능 우선)
                result = await self._fast_classification(question)
            else:
                # 상세 분석 모드 (정확도 우선)
                result = await self._detailed_analysis(question)
            
            # 성능 통계 업데이트
            response_time = time.time() - start_time
            self._update_stats(response_time, fast_mode)
            
            return result
            
        except Exception as e:
            logger.error("Advanced analysis failed", error=str(e))
            return self._fallback_analysis(question)
    
    async def _fast_classification(self, question: str) -> AdvancedQueryAnalysis:
        """빠른 분류 (100ms 목표)"""
        
        # 캐시 확인
        cache_key = f"fast_class:{hash(question)}"
        if cache_key in self.prompt_cache:
            self.stats["cache_hits"] += 1
            return self.prompt_cache[cache_key]
        
        try:
            # 경량 프롬프트로 빠른 분류
            response = await self._call_clova_api(
                system_prompt=self.fast_classification_prompt,
                user_message=question,
                max_tokens=32,
                temperature=0.1
            )
            
            if response and response.strip().isdigit():
                class_num = int(response.strip())
                result = self._map_classification_to_analysis(class_num, question)
                
                # 캐시 저장
                self.prompt_cache[cache_key] = result
                return result
        
        except Exception as e:
            logger.warning("Fast classification failed", error=str(e))
        
        # 폴백: 규칙 기반 분석
        return self._rule_based_analysis(question)
    
    async def _detailed_analysis(self, question: str) -> AdvancedQueryAnalysis:
        """상세 분석 (정확도 우선, 500ms 목표)"""
        
        try:
            # Few-shot 예시를 포함한 상세 프롬프트
            full_prompt = self._build_detailed_prompt()
            
            response = await self._call_clova_api(
                system_prompt=full_prompt,
                user_message=question,
                max_tokens=self.max_tokens_detailed,
                temperature=self.temperature_analysis
            )
            
            if response:
                parsed = self._parse_detailed_response(response)
                if parsed:
                    return parsed
        
        except Exception as e:
            logger.warning("Detailed analysis failed", error=str(e))
        
        # 폴백: 빠른 분류로 시도
        return await self._fast_classification(question)
    
    def _build_detailed_prompt(self) -> str:
        """상세 분석용 프롬프트 구성"""
        
        # Few-shot 예시 추가
        examples_text = "\n\n예시 분석:\n"
        for example in self.few_shot_examples:
            examples_text += f"질문: {example['user']}\n"
            examples_text += f"분석: {example['assistant']}\n\n"
        
        return (
            self.cot_system_prompt + 
            "\n\n" + self.domain_context + 
            examples_text
        )
    
    async def _call_clova_api(self, system_prompt: str, user_message: str, 
                             max_tokens: int, temperature: float) -> Optional[str]:
        """최적화된 CLOVA API 호출"""
        
        if not self.api_key:
            return None
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json"
        }
        
        data = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            "topP": 0.8,
            "topK": 0,
            "maxTokens": max_tokens,
            "temperature": temperature,
            "repeatPenalty": 1.0,
            "stopBefore": [],
            "includeAiFilters": True,
            "seed": 0
        }
        
        try:
            # 타임아웃 최적화
            timeout = 3.0 if max_tokens <= 128 else 8.0
            
            response = requests.post(
                self.url,
                headers=headers,
                json=data,
                timeout=timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                if "result" in result and "message" in result["result"]:
                    return result["result"]["message"]["content"]
            
            return None
            
        except Exception as e:
            logger.error("CLOVA API call failed", error=str(e))
            return None
    
    def _map_classification_to_analysis(self, class_num: int, question: str) -> AdvancedQueryAnalysis:
        """분류 번호를 분석 결과로 매핑"""
        
        type_mapping = {
            1: "SIMPLE_QUERY",
            2: "CONDITION_SEARCH", 
            3: "SIGNAL_DETECTION",
            4: "AMBIGUOUS_INTERPRETATION"
        }
        
        query_type = type_mapping.get(class_num, "SIMPLE_QUERY")
        
        # 빠른 파라미터 추출
        return AdvancedQueryAnalysis(
            type=query_type,
            symbol=self._quick_extract_symbol(question),
            confidence=0.8,
            reasoning_chain=[f"빠른 분류: {query_type}"],
            context_hints=["fast_mode"]
        )
    
    def _parse_detailed_response(self, response: str) -> Optional[AdvancedQueryAnalysis]:
        """상세 응답 파싱"""
        try:
            # JSON 추출
            import re
            json_match = re.search(r'\{[^}]+\}', response)
            if json_match:
                parsed = json.loads(json_match.group())
                
                return AdvancedQueryAnalysis(
                    type=parsed.get("type", "SIMPLE_QUERY"),
                    symbol=parsed.get("symbol"),
                    confidence=parsed.get("confidence", 0.8),
                    reasoning_chain=parsed.get("reasoning", []),
                    **parsed.get("parameters", {})
                )
            
            return None
            
        except Exception as e:
            logger.error("Failed to parse detailed response", error=str(e))
            return None
    
    def _rule_based_analysis(self, question: str) -> AdvancedQueryAnalysis:
        """규칙 기반 폴백 분석"""
        # 기존 규칙 기반 로직을 AdvancedQueryAnalysis로 변환
        question_lower = question.lower()
        
        if any(word in question_lower for word in ["주가", "가격", "현재가"]):
            return AdvancedQueryAnalysis(
                type="SIMPLE_QUERY",
                data_type="price",
                confidence=0.7,
                reasoning_chain=["규칙 기반: 가격 질문 감지"],
                context_hints=["fallback_mode"]
            )
        
        # 기타 규칙들...
        return AdvancedQueryAnalysis(
            type="SIMPLE_QUERY",
            confidence=0.5,
            reasoning_chain=["기본 분류"],
            context_hints=["default"]
        )
    
    def _quick_extract_symbol(self, question: str) -> Optional[str]:
        """빠른 종목 추출"""
        symbol_keywords = {
            "삼성": "005930.KS",
            "하이닉스": "000660.KS", 
            "카카오": "035720.KS",
            "네이버": "035420.KS"
        }
        
        for keyword, symbol in symbol_keywords.items():
            if keyword in question:
                return symbol
        
        return None
    
    def _fallback_analysis(self, question: str) -> AdvancedQueryAnalysis:
        """최종 폴백"""
        return AdvancedQueryAnalysis(
            type="SIMPLE_QUERY",
            confidence=0.3,
            reasoning_chain=["전체 실패 - 기본 응답"],
            context_hints=["error_fallback"]
        )
    
    def _update_stats(self, response_time: float, fast_mode: bool):
        """성능 통계 업데이트"""
        self.stats["total_requests"] += 1
        
        if fast_mode:
            self.stats["fast_requests"] += 1
        else:
            self.stats["detailed_requests"] += 1
        
        # 이동 평균으로 응답시간 업데이트
        alpha = 0.1  # 가중치
        self.stats["avg_response_time"] = (
            alpha * response_time + 
            (1 - alpha) * self.stats["avg_response_time"]
        )
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """성능 통계 반환"""
        return {
            **self.stats,
            "cache_hit_rate": (
                self.stats["cache_hits"] / max(self.stats["total_requests"], 1)
            ) * 100,
            "fast_mode_usage": (
                self.stats["fast_requests"] / max(self.stats["total_requests"], 1)
            ) * 100
        }