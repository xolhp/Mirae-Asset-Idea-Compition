#!/bin/bash
# AI Festival 2025 FinAgent API 테스트 스크립트

echo "🧪 FinAgent API 테스트 시작"
echo "================================"

#echo -e "\n1️⃣ 헬스체크 테스트"
#curl -s "http://localhost:8000/health" | python3 -m json.tool

echo -e "\n2️⃣ Task 1: 단순 조회 테스트"
echo "질문: 삼성전자 주가는?"
curl -s -G "http://localhost:7000/api/evaluate" --data-urlencode "question=삼성전자 주가는?" | python3 -m json.tool

echo -e "\n3️⃣ Task 2: 조건 검색 테스트"  
echo "질문: 거래량이 전날 대비 20% 이상 증가한 종목"
curl -s -G "http://localhost:7000/api/evaluate" --data-urlencode "question=거래량이 전날 대비 20% 이상 증가한 종목" | python3 -m json.tool

echo -e "\n4️⃣ Task 3: 기술적 분석 테스트"
echo "질문: 50일 이동평균을 10% 이상 돌파한 종목"  
curl -s -G "http://localhost:7000/api/evaluate" --data-urlencode "question=50일 이동평균을 10% 이상 돌파한 종목" | python3 -m json.tool

echo -e "\n5️⃣ Task 4: 모호한 의미 테스트"
echo "질문: 최근 많이 오른 주식 추천해줘"
curl -s -G "http://localhost:7000/api/evaluate" --data-urlencode "question=최근 많이 오른 주식 추천해줘" | python3 -m json.tool

echo -e "\n6️⃣ 응답 속도 테스트"
echo "10개 연속 요청으로 속도 측정..."
for i in {1..10}; do
    start_time=$(date +%s.%N)
    curl -s -G "http://localhost:7000/api/evaluate" --data-urlencode "question=삼성전자" > /dev/null
    end_time=$(date +%s.%N)
    duration=$(echo "$end_time - $start_time" | bc)
    echo "요청 $i: ${duration}초"
done

echo -e "\n✅ 테스트 완료!"
echo "🎯 AI Festival 2025 평가 준비 완료!"