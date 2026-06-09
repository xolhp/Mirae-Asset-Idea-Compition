"""
NLP Processor for question analysis using HyperCLOVA
"""
import asyncio
import json
import re
from typing import Dict, Any, Optional
from dataclasses import dataclass

import structlog
import requests
from app.core.config import settings

logger = structlog.get_logger()

@dataclass
class QueryAnalysis:
    """Query analysis result"""
    type: str  # SIMPLE_QUERY, CONDITION_SEARCH, SIGNAL_DETECTION, AMBIGUOUS_INTERPRETATION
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

class NLPProcessor:
    """HyperCLOVA-based NLP processor for financial queries"""
    
    def __init__(self):
        self.api_key = settings.CLOVA_STUDIO_API_KEY
        self.apigw_key = settings.CLOVA_APIGW_KEY
        self.request_id = settings.CLOVA_REQUEST_ID
        self.url = "https://clovastudio.stream.ntruss.com/testapp/v1/chat-completions/HCX-003"
        
        # Stock symbol mapping for common Korean names
        self.symbol_mapping = {
            "삼성전자": "005930.KS",
            "삼성": "005930.KS", 
            "SK하이닉스": "000660.KS",
            "하이닉스": "000660.KS",
            "LG에너지솔루션": "373220.KS",
            "LG에너지": "373220.KS",
            "카카오": "035720.KS",
            "네이버": "035420.KS",
            "현대차": "005380.KS",
            "현대자동차": "005380.KS",
            "기아": "000270.KS",
            "포스코홀딩스": "005490.KS",
            "포스코": "005490.KS",
        }
        
        # Category mapping
        self.category_mapping = {
            "반도체": "semiconductor",
            "자동차": "automotive", 
            "화학": "chemical",
            "금융": "financial",
            "IT": "technology",
            "게임": "game",
            "바이오": "bio",
            "건설": "construction",
        }
    
    async def initialize(self):
        """Initialize NLP processor"""
        if not self.api_key:
            logger.warning("⚠️ CLOVA API key not found, using fallback analysis")
        else:
            logger.info("✅ NLP Processor initialized with HyperCLOVA")
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for NLP processor"""
        try:
            # Simple test query
            test_result = await self.analyze_question("삼성전자 주가")
            return {
                "healthy": True,
                "status": "operational",
                "has_api_key": bool(self.api_key),
                "test_passed": test_result is not None
            }
        except Exception as e:
            return {
                "healthy": False,
                "status": "error", 
                "error": str(e)
            }
    
    async def analyze_question(self, question: str) -> QueryAnalysis:
        """Analyze user question and extract intent"""
        try:
            # Try HyperCLOVA analysis first
            if self.api_key:
                clova_result = await self._analyze_with_clova(question)
                if clova_result:
                    return clova_result
            
            # Fallback to rule-based analysis
            logger.info("Using fallback rule-based analysis")
            return self._analyze_with_rules(question)
            
        except Exception as e:
            logger.error("Error in question analysis", error=str(e))
            # Return basic analysis as fallback
            return QueryAnalysis(
                type="SIMPLE_QUERY",
                confidence=0.3
            )
    
    async def _analyze_with_clova(self, question: str) -> Optional[QueryAnalysis]:
        """Analyze question using HyperCLOVA API"""
        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json"
            }
            
            # Structured prompt for query classification
            system_prompt = '''당신은 주식 질문 분석 전문가입니다. 다음 질문을 분석하여 JSON 형태로 응답해주세요.

분류 기준:
1. SIMPLE_QUERY: 특정 종목의 가격, 거래량 등 단순 조회
2. CONDITION_SEARCH: 특정 조건을 만족하는 종목 검색
3. SIGNAL_DETECTION: 기술적 지표 기반 신호 감지
4. AMBIGUOUS_INTERPRETATION: "많이 오른", "떨어진" 같은 모호한 표현

응답 형식:
{
  "type": "분류",
  "symbol": "종목명(있을 경우)",
  "threshold": 숫자(있을 경우),
  "confidence": 0.0-1.0
}'''
            
            data = {
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"질문: {question}"}
                ],
                "topP": 0.8,
                "topK": 0,
                "maxTokens": 256,
                "temperature": 0.1,  # Low temperature for consistent analysis
                "repeatPenalty": 1.0,
                "stopBefore": [],
                "includeAiFilters": True,
                "seed": 0
            }
            
            response = requests.post(
                self.url, 
                headers=headers, 
                json=data, 
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if "result" in result and "message" in result["result"]:
                    content = result["result"]["message"]["content"]
                    return self._parse_clova_response(content, question)
            
            return None
            
        except Exception as e:
            logger.error("HyperCLOVA analysis failed", error=str(e))
            return None
    
    def _parse_clova_response(self, content: str, question: str) -> Optional[QueryAnalysis]:
        """Parse HyperCLOVA response into QueryAnalysis"""
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{[^}]+\}', content)
            if json_match:
                parsed = json.loads(json_match.group())
                
                return QueryAnalysis(
                    type=parsed.get("type", "SIMPLE_QUERY"),
                    symbol=self._extract_symbol(parsed.get("symbol") or question),
                    threshold=parsed.get("threshold"),
                    confidence=parsed.get("confidence", 0.8)
                )
            
            # If JSON parsing fails, use fallback
            return self._analyze_with_rules(question)
            
        except Exception as e:
            logger.error("Failed to parse CLOVA response", error=str(e))
            return self._analyze_with_rules(question)
    
    def _analyze_with_rules(self, question: str) -> QueryAnalysis:
        """Fallback rule-based question analysis"""
        question_lower = question.lower()
        
        # Extract symbol
        symbol = self._extract_symbol(question)
        
        # Task 1: Simple queries
        if any(word in question_lower for word in ["주가", "가격", "현재가", "종가"]):
            return QueryAnalysis(
                type="SIMPLE_QUERY",
                symbol=symbol,
                data_type="price",
                confidence=0.9
            )
        
        if any(word in question_lower for word in ["거래량", "volume"]):
            if "증가" in question_lower or "오른" in question_lower:
                # Task 2: Volume surge condition
                threshold = self._extract_percentage(question)
                return QueryAnalysis(
                    type="CONDITION_SEARCH",
                    condition="volume_surge",
                    threshold=threshold,
                    confidence=0.8
                )
            else:
                # Simple volume query
                return QueryAnalysis(
                    type="SIMPLE_QUERY",
                    symbol=symbol,
                    data_type="volume",
                    confidence=0.9
                )
        
        # Task 3: Technical signals
        if any(word in question_lower for word in ["이동평균", "돌파", "breakout"]):
            period = self._extract_period(question)
            threshold = self._extract_percentage(question)
            return QueryAnalysis(
                type="SIGNAL_DETECTION",
                signal_type="ma_breakout",
                period=period,
                threshold=threshold,
                confidence=0.8
            )
        
        # Task 4: Ambiguous interpretation
        if any(word in question_lower for word in ["많이 오른", "상승", "급등"]):
            return QueryAnalysis(
                type="AMBIGUOUS_INTERPRETATION",
                intent="recent_gainers",
                timeframe=self._extract_timeframe(question),
                confidence=0.7
            )
        
        if any(word in question_lower for word in ["떨어진", "하락", "급락", "고점 대비"]):
            threshold = self._extract_percentage(question) or 20
            return QueryAnalysis(
                type="AMBIGUOUS_INTERPRETATION", 
                intent="fallen_stocks",
                threshold=threshold,
                confidence=0.7
            )
        
        # Category queries
        category = self._extract_category(question)
        if category:
            return QueryAnalysis(
                type="SIMPLE_QUERY",
                category=category,
                data_type="volume" if "거래량" in question_lower else "list",
                confidence=0.8
            )
        
        # Default fallback
        return QueryAnalysis(
            type="SIMPLE_QUERY",
            symbol=symbol,
            confidence=0.5
        )
    
    def _extract_symbol(self, text: str) -> Optional[str]:
        """Extract stock symbol from text"""
        for korean_name, symbol in self.symbol_mapping.items():
            if korean_name in text:
                return symbol
        return None
    
    def _extract_category(self, text: str) -> Optional[str]:
        """Extract category from text"""
        for korean_cat, eng_cat in self.category_mapping.items():
            if korean_cat in text:
                return eng_cat
        return None
    
    def _extract_percentage(self, text: str) -> Optional[float]:
        """Extract percentage from text"""
        matches = re.findall(r'(\d+(?:\.\d+)?)%', text)
        if matches:
            return float(matches[0])
        
        # Look for number + "퍼센트"
        matches = re.findall(r'(\d+(?:\.\d+)?)\s*퍼센트', text)
        if matches:
            return float(matches[0])
            
        return None
    
    def _extract_period(self, text: str) -> Optional[int]:
        """Extract period (days) from text"""
        matches = re.findall(r'(\d+)일', text)
        if matches:
            return int(matches[0])
        return 50  # Default 50-day
    
    def _extract_timeframe(self, text: str) -> str:
        """Extract timeframe from text"""
        if "오늘" in text or "당일" in text:
            return "1d"
        elif "일주일" in text or "주간" in text:
            return "1w"
        elif "한달" in text or "월간" in text:
            return "1m"
        elif "최근" in text:
            return "1w"  # Default to 1 week for "recent"
        
        return "1w"  # Default timeframe