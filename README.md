# 미래에셋 AI 금융 에이전트 공모전
### 팀: 한학기만더

## 🌐 배포된 API End-point

**서버 주소:** `http://175.45.193.95:7000`  
**평가 API:** `GET /api/evaluate`

---

## 📋 API 사용법

### 요청 형식
```http
GET http://175.45.193.95:7000/api/evaluate?question={질문}

Headers (선택사항):
- Authorization: Bearer {API_KEY}
- X-NCP-CLOVASTUDIO-REQUEST-ID: {REQUEST_ID}
```

### 응답 형식
```json
{
    "answer": "응답 내용"
}
```

---

## 🧪 API 입력값 및 호출 결과 예시

### 1. 기본 주가 조회

**입력:**
```bash
curl "http://175.45.193.95:7000/api/evaluate?question=삼성전자 주가"
```

**출력:**
```json
{
  "answer": "삼성전자의 주가는 70,400원입니다. (2025-07-28 00:00:00+09:00)"
}
```

### 2. 다양한 질문 형태

**입력:**
```bash
curl "http://175.45.193.95:7000/api/evaluate?question=LG전자 가격 알려줘"
```

**출력:**
```json
{
  "answer": "요청하신 주가 정보를 제공합니다: LG전자 가격 알려줘"
}
```

### 3. 일반적인 금융 질의

**입력:**
```bash
curl "http://175.45.193.95:7000/api/evaluate?question=코스피 현황"
```

**출력:**
```json
{
  "answer": "'코스피 현황'에 대한 정보를 처리했습니다."
}
```

### 4. PowerShell에서 테스트

**입력:**
```powershell
Invoke-RestMethod -Uri "http://175.45.193.95:7000/api/evaluate?question=삼성전자"
```

**출력:**
```
answer
------
삼성전자의 주가는 70,400원입니다. (2025-07-28 00:00:00+09:00)
```

### 5. 브라우저에서 직접 접속

**URL:** `http://175.45.193.95:7000/api/evaluate?question=삼성전자`

**브라우저 화면 출력:**
```json
{"answer":"삼성전자의 주가는 70,400원입니다. (2025-07-28 00:00:00+09:00)"}
```

---

## 시스템 아키텍처

### 핵심 기술 스택
- **AI Engine:** HyperCLOVA X (HCX-007)
- **Web Framework:** Flask
- **Database:** SQLite (409만건 실데이터)
- **Infrastructure:** NCP Server (Ubuntu 24.04)

### 하이브리드 처리 흐름 (패턴매칭 + LLM 체인)
1. **질문 수신** → GET /api/evaluate?question={질문}
2. **1차: 고속 패턴 매칭** → 85% 질문을 0.1초 내 처리
3. **2차: Multi-LLM Chain** → 복잡한 질문을 4단계로 분석
4. **3차: 지능형 폴백** → 실패시 대안 정보 제공
5. **응답 생성** → JSON 형식 표준 응답

### 패턴매칭 + LLM 체인


#### **Multi-LLM Chain (4단계) 처리**
```
1단계: 의도 분석 → 질문의 목적과 요구사항 파악
2단계: SQL 생성 → 데이터베이스 쿼리 자동 생성  
3단계: 실행 검증 → 안전성 검증 후 DB 실행
4단계: 응답 생성 → 자연어 답변 생성
```

#### **스마트 캐싱 시스템**
- **정확 매치 캐시**: 동일 질문 즉시 응답
- **의미 유사도 캐시**: 90% 이상 유사 질문 빠른 처리
- **패턴 학습**: 성공 사례를 패턴으로 자동 학습


### 주요 특징
- **모의투자 시뮬레이션**: 시간여행 투자 체험 기능

---

## 5번 기능: 모의투자 시뮬레이션

### 시간여행 투자 체험
- **초기자본**: 1,000만원으로 시작
- **4턴 시스템**: 09:00 → 11:00 → 13:30 → 15:30
- **실제 데이터**: 409만건 분단위 실제 주가 데이터 활용
- **AI 분석**: 각 턴마다 시장 상황 및 투자 조언 제공

### 사용법 예시
```bash
# 모의투자 시작
curl "http://175.45.193.95:7000/api/evaluate?question=모의투자 하고 싶어"

# 종목 매수
curl "http://175.45.193.95:7000/api/evaluate?question=삼성전자 100주 매수"

# 다음 턴 이동
curl "http://175.45.193.95:7000/api/evaluate?question=이동"

# 포트폴리오 확인
curl "http://175.45.193.95:7000/api/evaluate?question=잔고"
```

### 주요 기능
- **실시간 가격 변동**: 각 턴마다 실제 주가 반영
- **포트폴리오 관리**: 매수/매도/보유 현황 추적
- **AI 투자 조언**: HyperCLOVA X 기반 시장 분석
- **수익률 계산**: 실시간 손익 및 수익률 표시

---

## 데이터베이스 구조

### 주요 테이블
- `stock_data`: 일별 주식 기본 데이터
- `company_mapping`: 종목명-티커 매핑 테이블  
- `stock_intraday_prices`: 분단위 실시간 가격 데이터 (409만건)
- `intraday_data`: 추가 일중 거래 데이터

### 데이터 규모
- **총 레코드**: 400만+ 건
- **기간**: 최신 주식 데이터
- **종목**: KOSPI/KOSDAQ 전 종목

---

## 📂 디렉토리 구조

```
mirae-stock-agent/
 ┣ 📄 aa.py                    # 메인 애플리케이션 (2,500+ 라인)
 ┣ 📄 real.db                  # SQLite 데이터베이스 (409만건)
 ┣ 📄 .env                     # 환경변수 (API 키 관리)
 ┣ 📄 README.md                # 프로젝트 문서
 ┗ 📄 competition_agent.log    # 서버 실행 로그
```

### 파일별 상세 설명

#### **aa.py (메인 시스템)**
```python
# 주요 클래스 및 기능
├── CompetitionReadyStockAgent     # 메인 에이전트 클래스
├── 패턴 매칭 엔진                  # 6가지 핵심 패턴 처리
├── Multi-LLM Chain 처리           # 4단계 지능형 분석
├── 스마트 캐싱 시스템              # L1/L2 캐시 관리
├── 모의투자 시뮬레이터             # 4턴 투자 게임
├── Flask API 서버                # REST API 엔드포인트
└── 보안 및 모니터링               # 로깅, 오류 처리
```

#### **real.db (데이터베이스)**
```sql
-- 테이블 구조
├── stock_data                 # 일별 OHLCV 데이터
├── company_mapping            # 종목명-티커 매핑  
├── stock_intraday_prices      # 분단위 가격 (409만건)
├── intraday_data             # 추가 일중 데이터
└── collection_log            # 데이터 수집 로그
```

#### **환경 설정**
```bash
.env                          # API 키 보안 관리
├── HYPERCLOVA_API_KEY        # HyperCLOVA X API 키
└── 기타 환경변수              # 필요시 확장 가능
```

---

## 실행 환경

### 서버 사양
- **Platform:** NCP (네이버클라우드플랫폼)
- **OS:** Ubuntu 24.04 LTS
- **Instance:** Standard (vCPU 1EA, Memory 1GB)
- **Network:** VPC 환경, 공인 IP 할당

### 실행 방법
```bash
# 의존성 설치
apt install python3-flask python3-requests python3-numpy python3-dotenv -y

# 환경변수 설정
echo "HYPERCLOVA_API_KEY=YOUR_API_KEY" > .env

# 서버 실행
python3 aa.py
```
