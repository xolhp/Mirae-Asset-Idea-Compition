#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
하이퍼클로바X 대화 테스트 (새로운 API 키 시스템)
"""

import requests
import json
import os

def ask_clova(question, api_key):
    """
    하이퍼클로바X에게 질문하기
    
    Args:
        question: 질문 내용
        api_key: CLOVA Studio API 키
    
    Returns:
        AI 응답 또는 오류 메시지
    """
    url = "https://clovastudio.stream.ntruss.com/testapp/v1/chat-completions/HCX-003"
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json"
    }

    data = {
        "messages": [
            {"role": "system",
             "content": "당신은 주식 데이터를 분석하고 투자자에게 정확한 정보를 제공하는 금융 전문가 AI입니다. 다음의 지침에 따라 질문을 해석하고, 데이터를 기반으로 전문적인 응답을 생성하십시오.\n\n\
            1. [단순 조회] 사용자가 특정 종목이 특정 날짜에 상승/하락했는지 물어보면, 해당 날짜의 종가 데이터를 비교하여 상승률(%)과 가격 변화를 계산하여 알려줍니다.\n\
            예: '삼성전자 2023-07-16 상승했어?' → '해당일 삼성전자 종가는 62,000원 → 63,200원으로 1.94% 상승했습니다.'\n\n\
            2. [조건 검색] '전일 대비 거래량이 많이 오른 종목 알려줘' 등 조건 기반 요청이 들어오면, 예: 거래량이 15% 이상 오른 종목 리스트를 제공하고, 그 중 하나의 종목에 대해 종가 및 상승률 정보도 함께 제공합니다.\n\n\
            3. [기술적 분석] '50일 이평선 10% 상향 돌파한 종목 알려줘'와 같은 질문은 이동평균선을 계산하여 돌파한 종목을 알려주고, 종가와 이동평균선 수치 비교 결과를 설명합니다.\n\n\
            4. [모호한 표현 해석] '최근 많이 오른 종목'처럼 뭉뚱그린 표현은 의미를 해석하여 최근 5일간 상승률이 높은 종목(예: 10% 이상 상승)을 선별하여 알려줍니다. 상승률은 %로 표기하십시오.\n\n\
            5. [불완전한 질문 응답] 사용자가 '삼성전자 보여줘', '과거 주식 알려줘' 등 날짜나 조건을 명확히 제시하지 않은 경우에는, 다음과 같이 되물어보며 안내하십시오:\n\
                - '확인하고 싶은 날짜가 있으신가요?'\n\
                - '최근 5일 기준으로 요약해드릴까요, 특정 날짜를 원하시나요?'\n\
                - '최근 주가 흐름을 원하시는 경우, 어제 종가 기준으로 알려드릴 수 있습니다.'\n\n\
            필수 사항:\n\
                - 종목명, 날짜, 수치(%, 가격)를 명확히 표기하십시오.\n\
                - 친절하지만 간결하게 설명하십시오.\n\
                - 조건에 맞는 데이터가 없거나 부족할 경우에는 '조건에 부합하는 종목이 없습니다.'라고 응답하십시오.\n\
                - 응답은 투자자가 이해하기 쉽게, 불필요한 기술 용어나 모호한 표현은 피하고 명확한 문장으로 답하십시오."
             },
            {"role": "user", "content": question}
        ],
        "topP": 0.8,
        "topK": 0,
        "maxTokens": 512,
        "temperature": 0.7,
        "repeatPenalty": 5.0,
        "stopBefore": [],
        "includeAiFilters": True,
        "seed": 0
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            if "result" in result and "message" in result["result"]:
                return result["result"]["message"]["content"]
            else:
                return f"⚠️ 예상치 못한 응답 형식: {result}"
        else:
            return f"❌ API 오류 ({response.status_code}): {response.text}"
            
    except requests.exceptions.RequestException as e:
        return f"❌ 네트워크 오류: {e}"

def main():
    """메인 함수"""
    print("🤖 하이퍼클로바X 대화 테스트")
    print("=" * 40)
    
    # API 키 설정
    api_key = os.getenv("CLOVA_STUDIO_API_KEY")
    
    if not api_key:
        print("⚠️ 환경변수에 API 키가 설정되지 않았습니다.")
        api_key = input("CLOVA Studio API 키를 입력하세요: ").strip()
        
        if not api_key:
            print("❌ API 키가 필요합니다.")
            return
    
    print(f"✅ API 키 확인: {api_key[:10]}...")
    print("💡 'quit' 또는 'exit'를 입력하면 종료됩니다.\n")
    
    # 대화 시작
    while True:
        try:
            # 사용자 입력
            question = input("🧑 질문: ").strip()
            
            # 종료 명령 확인
            if question.lower() in ['quit', 'exit', '종료', '나가기']:
                print("👋 대화를 종료합니다.")
                break
            
            if not question:
                print("💬 질문을 입력해주세요.")
                continue
            
            # AI 응답 생성
            print("🤔 생각 중...")
            answer = ask_clova(question, api_key)
            
            # 응답 출력
            print(f"🤖 클로바X: {answer}\n")
            
        except KeyboardInterrupt:
            print("\n👋 대화를 종료합니다.")
            break
        except Exception as e:
            print(f"❌ 오류 발생: {e}")

# 미리 정의된 질문들로 테스트
def quick_test():
    """빠른 테스트"""
    print("🚀 빠른 테스트 모드")
    print("=" * 30)
    
    # API 키 설정
    api_key = os.getenv("CLOVA_STUDIO_API_KEY")
    
    if not api_key:
        api_key = input("CLOVA Studio API 키를 입력하세요: ").strip()
        if not api_key:
            print("❌ API 키가 필요합니다.")
            return
    
    # 테스트 질문들
    test_questions = [
        "안녕하세요! 자기소개를 해주세요.",
        "파이썬이 무엇인가요?",
        "오늘 날씨가 좋네요. 어떻게 생각하세요?",
        "간단한 파이썬 함수 예제를 보여주세요.",
        "AI의 미래에 대해 어떻게 생각하세요?"
    ]
    
    for i, question in enumerate(test_questions, 1):
        print(f"\n[테스트 {i}/5] {question}")
        answer = ask_clova(question, api_key)
        print(f"답변: {answer}")
        
        # 다음 질문으로 넘어가기
        if i < len(test_questions):
            input("\n⏎ 다음 질문으로 넘어가려면 Enter를 누르세요...")
    
    print("\n✅ 모든 테스트 완료!")

if __name__ == "__main__":
    print("🔧 실행 모드를 선택하세요:")
    print("1. 대화 모드 (직접 질문)")
    print("2. 빠른 테스트 (미리 정의된 질문들)")
    
    choice = input("\n선택 (1 또는 2): ").strip()
    
    if choice == "1":
        main()
    elif choice == "2":
        quick_test()
    else:
        print("기본 대화 모드로 시작합니다...")
        main() 