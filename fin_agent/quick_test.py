#!/usr/bin/env python3
"""
빠른 테스트 - 기존 환경 활용
복잡한 설정 없이 바로 테스트
"""
import os
import sys
import time

# 상위 디렉토리 추가
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(parent_dir)

def main():
    print("🚀 FinAgent 빠른 테스트")
    print("=" * 40)
    
    # 1. 기존 HyperCLOVA 환경 확인
    try:
        from test import ask_clova
        print("✅ 기존 HyperCLOVA 환경 발견")
        has_clova = True
    except ImportError:
        print("⚠️ 기존 test.py를 찾을 수 없습니다")
        has_clova = False
    
    # 2. API 키 확인
    api_key = os.getenv("CLOVA_STUDIO_API_KEY")
    if api_key:
        print(f"✅ CLOVA API 키 확인: {api_key[:10]}...")
    else:
        print("⚠️ CLOVA API 키가 설정되지 않았습니다")
        print("시뮬레이션 모드로 진행합니다")
    
    # 3. 테스트 질문들
    test_questions = [
        "삼성전자 주가는?",
        "거래량이 많은 종목은?", 
        "최근 상승한 주식은?",
        "기술적 분석 결과는?"
    ]
    
    print(f"\n🧪 테스트 시작 ({len(test_questions)}개 질문)")
    print("-" * 40)
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n[{i}/{len(test_questions)}] {question}")
        
        start_time = time.time()
        
        try:
            if has_clova and api_key:
                # 실제 HyperCLOVA 호출
                answer = ask_clova(question, api_key)
            else:
                # 시뮬레이션 응답
                answer = simulate_finagent_response(question)
            
            response_time = time.time() - start_time
            
            print(f"응답: {answer}")
            print(f"응답시간: {response_time:.2f}초")
            
            # 성능 평가
            if response_time <= 1.0:
                print("✅ 성능: 우수 (1초 이내)")
            elif response_time <= 2.0:
                print("🟡 성능: 양호 (2초 이내)")
            else:
                print("🔴 성능: 개선 필요 (2초 초과)")
                
        except Exception as e:
            print(f"❌ 오류: {e}")
        
        # 다음 요청 전 잠시 대기
        if i < len(test_questions):
            time.sleep(0.5)
    
    print(f"\n🎉 테스트 완료!")
    print(f"\n다음 단계:")
    print(f"1. 만족하면 → python run_basic.py (서버 시작)")
    print(f"2. 고급 기능 → python run_enhanced.py (Enhanced 모드)")

def simulate_finagent_response(question):
    """FinAgent 응답 시뮬레이션"""
    
    question_lower = question.lower()
    
    if "주가" in question_lower or "가격" in question_lower:
        if "삼성" in question_lower:
            return "삼성전자의 현재 주가는 75,000원입니다. (전일 대비 +1.2%)"
        else:
            return "구체적인 종목명을 알려주시면 정확한 주가 정보를 제공해드리겠습니다."
    
    elif "거래량" in question_lower:
        return """거래량 상위 종목:
1. 삼성전자: 15.2M주
2. SK하이닉스: 8.7M주  
3. 카카오: 6.3M주"""
    
    elif "상승" in question_lower or "오른" in question_lower:
        return """최근 1주일 상승률 상위 종목:
1. 카카오: +8.5%
2. 네이버: +6.2%
3. 현대차: +4.8%"""
    
    elif "기술적" in question_lower or "분석" in question_lower:
        return """기술적 분석 결과:
• 이동평균 돌파: 네이버, LG에너지솔루션
• RSI 과매수: 없음  
• 추세: 상승 지속"""
    
    else:
        return f"'{question}' 질문을 분석 중입니다. 더 구체적인 질문을 해주시면 정확한 답변을 제공해드리겠습니다."

if __name__ == "__main__":
    main()