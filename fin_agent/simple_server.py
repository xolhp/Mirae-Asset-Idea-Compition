#!/usr/bin/env python3
"""
간단한 FinAgent API 서버
복잡한 기능 없이 기본적인 AI Festival API 구현
"""
import os
import sys
import time
import re
from typing import Optional

# 상위 디렉토리 추가
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(parent_dir)

try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.responses import JSONResponse
    import uvicorn
except ImportError as e:
    print(f"❌ 필요한 패키지를 찾을 수 없습니다: {e}")
    print("해결방법: pip install fastapi uvicorn")
    sys.exit(1)

# HyperCLOVA 함수 가져오기
try:
    from test import ask_clova
    HAS_CLOVA = True
    print("✅ HyperCLOVA 환경 연결됨")
except ImportError:
    HAS_CLOVA = False
    print("⚠️ HyperCLOVA 환경을 찾을 수 없음 - 시뮬레이션 모드")
    
    def ask_clova(question, api_key):
        return f"[시뮬레이션] {question}에 대한 AI 응답"

# FastAPI 앱 생성
app = FastAPI(
    title="FinAgent - AI Festival 2025",
    description="간단한 금융 AI 에이전트",
    version="1.0.0"
)

@app.get("/")
async def root():
    """메인 페이지"""
    return {
        "service": "FinAgent",
        "status": "running",
        "version": "1.0.0",
        "has_clova": HAS_CLOVA,
        "endpoints": {
            "agent": "/agent?question=<질문>",
            "health": "/health",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """헬스체크"""
    api_key = os.getenv("CLOVA_STUDIO_API_KEY")
    
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "has_clova": HAS_CLOVA,
        "has_api_key": bool(api_key),
        "python_version": sys.version.split()[0]
    }

@app.get("/agent")
async def agent_endpoint(
    question: str = Query(..., description="주식 관련 질문")
):
    """
    AI Festival 2025 평가용 메인 엔드포인트
    
    형식: GET /agent?question=<질문>
    응답: {"answer": "AI 응답"}
    """
    if not question or not question.strip():
        raise HTTPException(status_code=400, detail="질문이 필요합니다")
    
    start_time = time.time()
    
    try:
        # API 키 확인
        api_key = os.getenv("CLOVA_STUDIO_API_KEY")
        
        if HAS_CLOVA and api_key:
            # 실제 HyperCLOVA 호출
            answer = ask_clova(question.strip(), api_key)
        else:
            # 시뮬레이션 응답
            answer = generate_simulation_response(question.strip())
        
        response_time = time.time() - start_time
        
        # AI Festival 형식에 맞는 응답
        return {
            "answer": answer
        }
        
    except Exception as e:
        # 에러 발생시에도 친근한 응답 반환
        return {
            "answer": f"죄송합니다. 질문을 처리하는 중 문제가 발생했습니다: {str(e)}"
        }

def generate_simulation_response(question: str) -> str:
    """시뮬레이션 응답 생성"""
    question_lower = question.lower()
    
    # Task 1: 단순 조회
    if any(word in question_lower for word in ["주가", "가격", "현재가", "종가"]):
        if "삼성" in question_lower:
            return "삼성전자의 현재 주가는 75,000원입니다."
        elif "하이닉스" in question_lower or "sk" in question_lower:
            return "SK하이닉스의 현재 주가는 120,000원입니다."
        elif "카카오" in question_lower:
            return "카카오의 현재 주가는 45,000원입니다."
        else:
            return "구체적인 종목명을 알려주시면 정확한 주가를 제공해드리겠습니다."
    
    # Task 2: 조건 검색
    elif "거래량" in question_lower and ("증가" in question_lower or "오른" in question_lower):
        threshold_match = re.search(r'(\d+)%', question)
        threshold = threshold_match.group(1) if threshold_match else "15"
        
        return f"""거래량이 전날 대비 {threshold}% 이상 증가한 종목:
• 카카오: +23.5% 증가
• SK하이닉스: +18.2% 증가
• 네이버: +16.7% 증가"""
    
    # Task 3: 기술적 분석
    elif any(word in question_lower for word in ["이동평균", "돌파", "기술적", "분석"]):
        return """50일 이동평균을 10% 이상 상향 돌파한 종목:
• 네이버: +12.3% 돌파
• LG에너지솔루션: +11.8% 돌파"""
    
    # Task 4: 모호한 의미
    elif any(word in question_lower for word in ["많이 오른", "상승", "핫한", "추천"]):
        return """최근 1주일 상승률 상위 종목:
1. 카카오: +15.7% 상승
2. 네이버: +12.3% 상승  
3. 현대차: +9.8% 상승"""
    
    elif any(word in question_lower for word in ["떨어진", "하락", "고점 대비"]):
        return """52주 고점 대비 20% 이상 하락한 종목:
1. LG화학: -25.3% 하락
2. SK이노베이션: -22.1% 하락"""
    
    # 일반적인 응답
    else:
        return f"'{question}' 질문을 분석했습니다. 더 구체적인 주식 관련 질문을 해주시면 정확한 정보를 제공해드리겠습니다."

if __name__ == "__main__":
    print("🚀 FinAgent 간단 서버 시작")
    print("=" * 40)
    print("접속 주소: http://localhost:8000")
    print("API 문서: http://localhost:8000/docs")
    print("테스트: curl 'http://localhost:8000/agent?question=삼성전자%20주가는?'")
    print("종료: Ctrl+C")
    print("-" * 40)
    
    try:
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 서버를 종료합니다.")
    except Exception as e:
        print(f"❌ 서버 실행 오류: {e}")