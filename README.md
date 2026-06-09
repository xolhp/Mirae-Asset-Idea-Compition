# 미래에셋 AI 금융 에이전트 공모전 (FinAgent)
### 팀명: 한학기만더

하이퍼클로바X(HyperCLOVA X) 기반의 Multi-LLM Chain 4단계 추론 과정과 고속 규칙 패턴 매칭을 결합한 하이브리드 금융 데이터 분석 및 시간여행 모의투자 시뮬레이션 에이전트 시스템입니다.

---

## 배포된 API End-point

* 서버 주소: http://175.45.193.95:7000
* 평가 API 엔드포인트: GET /api/evaluate

---

## API 사용법

### 요청 형식 (Request Format)
```http
GET [http://175.45.193.95:7000/api/evaluate?question=](http://175.45.193.95:7000/api/evaluate?question=){질문}

Headers:
- Authorization: Bearer {API_KEY} (선택사항)
- X-NCP-CLOVASTUDIO-REQUEST-ID: {REQUEST_ID} (선택사항)
```

### 응답 형식 (Response Format)
```json
{
  "answer": "응답 내용"
}
```

---

## 시스템 아키텍처 (Architecture)

### 핵심 기술 스택
* AI Engine: HyperCLOVA X (HCX-007)
* Web Framework: Flask
* Database: SQLite3 (409만 건 실데이터 탑재)
* Infrastructure: NCP Server (Ubuntu 24.04 LTS)

### 하이브리드 처리 흐름 (Hybrid Pipeline)
1. 질문 수신: GET /api/evaluate?question={질문} 인터페이스 유입
2. 1차 (고속 패턴 매칭): 정형화된 조건 검색 및 필터링 질문(약 85%)을 정규표현식 엔진을 통해 0.1초 내 처리
3. 2차 (Multi-LLM Chain): 패턴 매칭 실패 시 하이퍼클로바X 기반의 4단계 지능형 체인 인프라 가동
4. 3차 (지능형 폴백): 예외 및 데이터 부재 시 리스크 관리를 위한 최신 관련 정보 및 대안 제안 피드백
5. 응답 생성: 최종 가공된 데이터를 표준화된 단일 JSON 규격으로 반환

#### Multi-LLM Chain 4단계 상세 추론
* 1단계 (의도 분석): 질문의 목적, 대상 기업, 지표, 시간 범위 정밀 파악
* 2단계 (SQL 생성): 사전에 정의된 데이터베이스 스키마를 기반으로 최적의 쿼리 자동 생성
* 3단계 (실행 검증): SQL 안전성 검사(DML/DDL 인젝션 방지) 후 실제 DB 실행
* 4단계 (응답 생성): 수집된 원시 금융 데이터를 자연스러운 대고객용 주식 브리핑 문장으로 변환

#### 스마트 캐싱 시스템
* 정확 매치 캐시(L1): 완전히 동일한 질문 유입 시 인메모리 해시 매칭으로 즉시 응답
* 의미 유사도 캐시(L2): 텍스트 유사도 알고리즘을 통해 90% 이상 일치하는 유사 질문 판별 후 고속 처리
* 자가 패턴 학습: 반복 성공한 LLM 추론 알고리즘을 최적화 규칙 패턴으로 피드백하여 시스템 효율 점진적 우상향

---

## 핵심 기능: 시간여행 모의투자 시뮬레이션

409만 건의 분단위 실제 한국 주식 데이터를 기반으로 구현된 인터랙티브 투자 턴제 시뮬레이션 기능입니다.

* 초기 자본: 1,000만 원 원금 지급
* 4턴 전개 시스템: 09:00 (장 시작) -> 11:00 (오전 장) -> 13:30 (오후 장) -> 15:30 (장 마감)
* 인텔리전스 케어: 매 턴 이동 시마다 HyperCLOVA X 기반의 맞춤형 시장 흐름 분석 및 투자 가이드라인(AI 조언) 실시간 제공
* 실시간 자산 추적: 보유 종목의 평가액, 매매 손익, 누적 수익률 계산 및 리스크 관리 현황 모니터링

---

## 데이터베이스 구조 (Database Schema)

### 주요 테이블 명세
* stock_data: 일별 시가/고가/저가/종가/거래량(OHLCV) 기본 데이터
* company_mapping: 한국 거래소(KOSPI/KOSDAQ) 종목명 및 고유 티커 코드 매핑 관리
* stock_intraday_prices: 모의투자 시뮬레이션용 분단위 실시간 가격 데이터 (409만 건 대용량 탑재)
* intraday_data: 일중 추가 거래 데이터 및 트렌드 분석 지표

---

## 디렉토리 구조 (Directory Structure)

```text
mirae-stock-agent/
 ┣ 📄 main.py            # 하이브리드 에이전트 인프라 및 Flask API 메인 엔드포인트
 ┣ 📄 test.py            # 하이퍼클로바X 대화 및 페르소나 단독 테스트 스크립트
 ┣ 📄 test_api.sh        # 인프라 연동 및 엔드포인트 기능 점검용 자동화 쉘 스크립트
 ┣ 📄 requirements.txt   # 프로젝트 구동을 위한 가상환경 의존성 패키지 명세
 ┣ 📄 .env.example       # 안전한 배포를 위한 환경변수(API Key) 구성 가이드 파일
 ┗ 📄 .gitignore         # 가상환경, 로컬 로그, 보안 인증키 레포지토리 업로드 차단 설정
```

---

## 실행 및 빌드 환경 (Setup & Execution)

### 의존성 패키지 설치
```bash
pip install -r requirements.txt
```

### 환경변수 구성
프로젝트 최상위 루트에 .env 파일을 생성한 후 HyperCLOVA X API 연동을 위한 보안 키를 바인딩합니다.
```text
HYPERCLOVA_API_KEY=your_clova_studio_api_key_here
CLOVA_STUDIO_API_KEY=your_clova_studio_api_key_here
```

### 가동 및 인프라 구동
```bash
python main.py
```
