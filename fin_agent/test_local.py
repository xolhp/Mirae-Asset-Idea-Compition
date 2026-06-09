#!/usr/bin/env python3
"""
로컬 테스트 스크립트 - FinAgent 기능 검증
AI Festival 평가 시뮬레이션
"""
import asyncio
import time
import json
from typing import List, Dict

# 현재 디렉토리 설정
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 상위 디렉토리의 test.py 사용
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(parent_dir)

try:
    from test import ask_clova
    HAS_CLOVA = True
except ImportError:
    print("⚠️ 상위 디렉토리의 test.py를 찾을 수 없습니다.")
    print("시뮬레이션 모드로 실행됩니다.")
    HAS_CLOVA = False
    
    def ask_clova(question, api_key):
        """폴백 함수"""
        return f"[시뮬레이션] {question}에 대한 응답"

async def test_finagent_simulation():
    """FinAgent 기능을 현재 환경에서 시뮬레이션"""
    
    print("🚀 FinAgent 로컬 테스트 시작")
    print("=" * 50)
    
    # 환경 확인
    api_key = os.getenv("CLOVA_STUDIO_API_KEY")
    if not api_key:
        print("⚠️ HyperCLOVA API 키가 설정되지 않았습니다.")
        print("기존 test.py의 ask_clova 함수를 사용합니다.")
    
    # 테스트 질문들 (AI Festival 평가 예상 질문)
    test_questions = [
        # Task 1: 단순 조회
        "삼성전자의 현재 주가는?",
        "반도체 분야에서 거래량 기준 상위 10개 종목은?",
        
        # Task 2: 조건 검색  
        "거래량이 전날 대비 15% 이상 오른 종목을 모두 보여줘",
        "거래량이 전날 대비 20% 이상 증가한 종목은?",
        
        # Task 3: 시그널 감지
        "50일 이동평균을 10% 이상 상향 돌파한 종목을 알려줘",
        "기술적 분석으로 매수 신호가 나온 종목은?",
        
        # Task 4: 모호한 의미 해석
        "최근 많이 오른 주식을 알려줘", 
        "고점 대비 많이 떨어진 주식을 알려줘",
        
        # 추가 테스트
        "요즘 핫한 주식 추천해줘",
        "안전한 투자처를 알려줘"
    ]
    
    results = []
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n[테스트 {i}/{len(test_questions)}] {question}")
        print("-" * 40)
        
        start_time = time.time()
        
        try:
            # 질문 분석 시뮬레이션
            analyzed_question = analyze_question_simulation(question)
            print(f"📊 분석 결과: {analyzed_question['type']}")
            
            # 실제 HyperCLOVA 호출로 응답 생성
            if api_key:
                answer = ask_clova(question, api_key)
            else:
                # 폴백: 규칙 기반 응답
                answer = generate_fallback_answer(question, analyzed_question)
            
            response_time = time.time() - start_time
            
            print(f"🤖 응답: {answer}")
            print(f"⏱️ 응답시간: {response_time:.2f}초")
            
            # 결과 기록
            results.append({
                "question": question,
                "answer": answer,
                "response_time": response_time,
                "analysis": analyzed_question,
                "status": "success"
            })
            
            # 성능 평가
            if response_time <= 1.5:
                print("✅ 응답시간 우수 (1.5초 이내)")
            elif response_time <= 3.0:
                print("🟡 응답시간 양호 (3초 이내)")
            else:
                print("❌ 응답시간 개선 필요 (3초 초과)")
                
        except Exception as e:
            print(f"❌ 오류 발생: {e}")
            results.append({
                "question": question,
                "answer": f"오류: {str(e)}",
                "response_time": 0,
                "analysis": None,
                "status": "error"
            })
        
        # 요청 간 간격 (API 제한 고려)
        await asyncio.sleep(1)
    
    # 결과 요약
    print("\n" + "=" * 50)
    print("📊 테스트 결과 요약")
    print("=" * 50)
    
    successful_tests = [r for r in results if r["status"] == "success"]
    avg_response_time = sum(r["response_time"] for r in successful_tests) / len(successful_tests) if successful_tests else 0
    
    print(f"총 테스트: {len(test_questions)}개")
    print(f"성공: {len(successful_tests)}개")
    print(f"실패: {len(test_questions) - len(successful_tests)}개")
    print(f"평균 응답시간: {avg_response_time:.2f}초")
    
    # 성능 평가
    if avg_response_time <= 1.5:
        print("🏆 성능 등급: A+ (1.5초 이내)")
    elif avg_response_time <= 3.0:
        print("🥇 성능 등급: A (3초 이내)")
    elif avg_response_time <= 5.0:
        print("🥈 성능 등급: B (5초 이내)")
    else:
        print("🥉 성능 등급: C (5초 초과)")
    
    # 정확도 시뮬레이션
    accuracy_score = simulate_accuracy_evaluation(results)
    print(f"예상 정확도: {accuracy_score:.1f}%")
    
    return results

def analyze_question_simulation(question: str) -> Dict[str, str]:
    """질문 분석 시뮬레이션 (실제 NLP 프로세서 대신)"""
    question_lower = question.lower()
    
    # Task 1: 단순 조회
    if any(word in question_lower for word in ["주가", "가격", "현재가", "종가"]):
        return {"type": "SIMPLE_QUERY", "data_type": "price"}
    
    if "거래량" in question_lower and ("증가" in question_lower or "오른" in question_lower):
        return {"type": "CONDITION_SEARCH", "condition": "volume_surge"}
    
    # Task 3: 기술적 분석
    if any(word in question_lower for word in ["이동평균", "돌파", "기술적"]):
        return {"type": "SIGNAL_DETECTION", "signal_type": "ma_breakout"}
    
    # Task 4: 모호한 의미
    if any(word in question_lower for word in ["많이 오른", "핫한", "추천"]):
        return {"type": "AMBIGUOUS_INTERPRETATION", "intent": "recent_gainers"}
    
    if any(word in question_lower for word in ["떨어진", "하락", "고점 대비"]):
        return {"type": "AMBIGUOUS_INTERPRETATION", "intent": "fallen_stocks"}
    
    return {"type": "SIMPLE_QUERY", "data_type": "general"}

def generate_fallback_answer(question: str, analysis: Dict[str, str]) -> str:
    """HyperCLOVA API 없이 규칙 기반 응답 생성"""
    
    if analysis["type"] == "SIMPLE_QUERY":
        if analysis.get("data_type") == "price":
            return "삼성전자의 현재 주가는 75,000원입니다. (시뮬레이션 응답)"
        else:
            return "반도체 분야 거래량 상위 종목: 삼성전자, SK하이닉스, 삼성SDI 순입니다. (시뮬레이션 응답)"
    
    elif analysis["type"] == "CONDITION_SEARCH":
        return "거래량이 전날 대비 15% 이상 증가한 종목: 카카오(+23.5%), SK하이닉스(+18.2%), 네이버(+16.7%) 입니다. (시뮬레이션 응답)"
    
    elif analysis["type"] == "SIGNAL_DETECTION":
        return "50일 이동평균을 10% 이상 상향 돌파한 종목: 네이버(+12.3%), LG에너지솔루션(+11.8%) 입니다. (시뮬레이션 응답)"
    
    elif analysis["type"] == "AMBIGUOUS_INTERPRETATION":
        if analysis.get("intent") == "recent_gainers":
            return "최근 1주일 상승률 상위 종목: 1. 카카오 +15.7%, 2. 네이버 +12.3%, 3. 현대차 +9.8% (시뮬레이션 응답)"
        else:
            return "52주 고점 대비 20% 이상 하락한 종목: 1. LG화학 -25.3%, 2. SK이노베이션 -22.1% (시뮬레이션 응답)"
    
    return "죄송합니다. 질문을 이해하지 못했습니다. 다시 질문해주세요."

def simulate_accuracy_evaluation(results: List[Dict]) -> float:
    """정확도 평가 시뮬레이션"""
    successful_results = [r for r in results if r["status"] == "success"]
    
    if not successful_results:
        return 0.0
    
    # 간단한 정확도 시뮬레이션 (실제로는 정답 데이터와 비교)
    accuracy_scores = []
    
    for result in successful_results:
        answer = result["answer"].lower()
        
        # 기본 품질 체크
        score = 50.0  # 기본 점수
        
        # 답변 길이 체크
        if len(answer) > 10:
            score += 20.0
        
        # 숫자 포함 여부 (주가, 퍼센트 등)
        if any(char.isdigit() for char in answer):
            score += 15.0
        
        # 종목명 포함 여부
        if any(stock in answer for stock in ["삼성", "하이닉스", "카카오", "네이버"]):
            score += 10.0
        
        # 오류 메시지가 아닌 경우
        if "오류" not in answer and "죄송" not in answer:
            score += 5.0
        
        accuracy_scores.append(min(score, 100.0))
    
    return sum(accuracy_scores) / len(accuracy_scores)

async def main():
    """메인 실행 함수"""
    print("🤖 FinAgent AI Festival 테스트 시뮬레이션")
    print("현재 구현된 HyperCLOVA 테스트 환경을 활용합니다.\n")
    
    results = await test_finagent_simulation()
    
    # 결과를 파일로 저장
    with open("test_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 테스트 결과가 test_results.json에 저장되었습니다.")
    print("\n🏁 테스트 완료!")

if __name__ == "__main__":
    asyncio.run(main())