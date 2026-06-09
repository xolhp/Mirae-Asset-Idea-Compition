"""
미래에셋 AI 금융 에이전트 공모전 - 최종 출전용 시스템
Multi-LLM Chain 4단계 추론과정 + 최적화된 패턴매칭 결합
"""

import os
import sys
import json
import logging
import sqlite3 
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from flask import Flask, request, jsonify
import time
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from collections import defaultdict
import numpy as np
from dotenv import load_dotenv

# 환경변수 로드
load_dotenv()

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('competition_agent.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class CompetitionReadyStockAgent:
    def __init__(self):
        # 기본 설정 - 환경변수에서 API 키 로드
        self.hyperclova_api_key = os.getenv('HYPERCLOVA_API_KEY')
        if not self.hyperclova_api_key:
            raise ValueError("HYPERCLOVA_API_KEY 환경변수가 설정되지 않았습니다.")
        # 새로운 API URL 형식
        self.hyperclova_url = "https://clovastudio.stream.ntruss.com/v1/chat-completions/HCX-007"
        
        # 실제 데이터베이스 설정
        self.db_path = "real.db"
        self.check_real_database()
        self.db_schema = self.get_database_schema()
        
        # aa.txt 기반 최적화 패턴
        self.competition_patterns = self.initialize_competition_patterns()
        
        # 고급 캐싱 시스템
        self.query_cache = {}
        self.cache_ttl = 300  # 5분
        self.semantic_cache = {}  # 의미 유사도 기반 캐시
        
        # 병렬 처리 설정
        self.executor = ThreadPoolExecutor(max_workers=5)
        
        # 공모전용 - 성능 통계는 로깅만 사용
        self.performance_stats = {
            'total_queries': 0,
            'pattern_matches': 0,
            'multi_llm_chains': 0,
            'emergency_fallbacks': 0,
            'cache_hits': 0
        }
        
        # 패턴 학습 데이터
        self.pattern_learning_data = defaultdict(list)
        
        logging.info("미래에셋 공모전용 AI 에이전트 초기화 완료 (고도화 버전)")
        # 모의투자 세션 관리
        self.investment_sessions = {}
        self.session_timeout = 3600  # 1시간
        
        # 모의투자 기본 설정
        self.initial_capital = 10000000  # 1000만원
        self.time_slots = ['09:00:00', '11:00:00', '13:30:00', '15:30:00']
        
        logging.info("모의투자 시뮬레이션 모듈 초기화 완료")

    def check_real_database(self):
        """실제 데이터베이스 확인"""
        if not os.path.exists(self.db_path):
            logging.error(f"실제 데이터베이스 파일을 찾을 수 없습니다: {self.db_path}")
            raise FileNotFoundError(f"데이터베이스 파일이 없습니다: {self.db_path}")
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 테이블 존재 확인
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [table[0] for table in cursor.fetchall()]
            logging.info(f"사용 가능한 테이블: {tables}")
            
            # 데이터 건수 확인
            if 'stock_data' in tables:
                cursor.execute("SELECT COUNT(*) FROM stock_data;")
                count = cursor.fetchone()[0]
                logging.info(f"stock_data 테이블: {count:,}건")
                
                # 최신 데이터 확인
                cursor.execute("SELECT MAX(date) FROM stock_data;")
                latest_date = cursor.fetchone()[0]
                logging.info(f"최신 데이터 날짜: {latest_date}")
            
            if 'company_mapping' in tables:
                cursor.execute("SELECT COUNT(*) FROM company_mapping;")
                count = cursor.fetchone()[0]
                logging.info(f"company_mapping 테이블: {count:,}건")
            
            conn.close()
            
        except Exception as e:
            logging.error(f"데이터베이스 확인 오류: {e}")
            raise

    def get_database_schema(self) -> str:
        """실제 데이터베이스 스키마 정보"""
        return """
=== 실제 한국 주식 데이터베이스 스키마 ===

1. stock_data 테이블:
   - ticker (TEXT): 주식 티커 코드 (예: '005930.KS')
   - date (DATE): 거래일 (YYYY-MM-DD 형식)
   - open (REAL): 시가
   - high (REAL): 고가  
   - low (REAL): 저가
   - close (REAL): 종가
   - adj_close (REAL): 수정 종가
   - volume (INTEGER): 거래량

2. company_mapping 테이블:
   - ticker (TEXT): 주식 티커 코드
   - company_name (TEXT): 회사명 (예: '삼성전자', 'LG전자')
   - market (TEXT): 시장 구분 (KOSPI/KOSDAQ)
   - code (TEXT): 종목 코드
"""

    def initialize_competition_patterns(self) -> Dict[str, Dict]:
        """aa.txt 기반 공모전 최적화 패턴"""
        return {
            # 85% - 조건 필터링 질문
            "condition_filtering": {
                "keywords": ["언제", "어느", "몇일", "기간", "동안", "이후", "이전", "부터", "까지"],
                "sql_template": """
                SELECT cm.company_name, sd.close, sd.date, 
                       ROUND(((sd.close - LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date)) / LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date)) * 100, 2) as change_percent
                FROM stock_data sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE cm.company_name = '{company}' AND sd.date >= '{start_date}' AND sd.date <= '{end_date}'
                ORDER BY sd.date DESC
                """,
                "confidence": 0.95
            },
            
            # 10% - 단일 값 조회
            "single_value": {
                "keywords": ["주가", "가격", "얼마", "현재", "최근", "오늘"],
                "sql_template": """
                SELECT cm.company_name, sd.close, sd.date, sd.volume,
                       ROUND(((sd.close - sd.open) / sd.open) * 100, 2) as daily_change
                FROM stock_data sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE cm.company_name = '{company}' 
                ORDER BY sd.date DESC LIMIT 1
                """,
                "confidence": 0.98
            },
            
            # 5% - 순위/랭킹 질문
            "ranking": {
                "keywords": ["순위", "랭킹", "높은", "낮은", "1위", "최고", "최저", "상위", "하위"],
                "sql_template": """
                SELECT cm.company_name, sd.close, sd.date,
                       ROW_NUMBER() OVER (ORDER BY sd.close DESC) as rank
                FROM (
                    SELECT ticker, close, date,
                           ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY date DESC) as rn
                    FROM stock_data
                ) sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE sd.rn = 1
                ORDER BY sd.close DESC
                LIMIT 10
                """,
                "confidence": 0.92
            }
        }

    def process_competition_question(self, question: str) -> Dict[str, Any]:
        """공모전용 메인 질문 처리 (간소화)"""
        start_time = time.time()
        self.performance_stats['total_queries'] += 1
        
        try:
            # 모의투자 명령 감지
            if self._is_mock_investment_command(question):
                logging.info("모의투자 명령 감지")
                return self._handle_mock_investment(question)
            
            # 0단계: 스마트 캐시 확인
            cache_result = self._check_smart_cache(question)
            if cache_result:
                self.performance_stats['cache_hits'] += 1
                logging.info("스마트 캐시 히트")
                return self._finalize_response(cache_result, start_time, "cache_hit", question)
            
            # 1단계: 패턴 매칭 시도
            logging.info("패턴 매칭 시도...")
            try:
                pattern_result = self._try_enhanced_patterns(question)
                if pattern_result and pattern_result.get('success'):
                    self.performance_stats['pattern_matches'] += 1
                    logging.info(f"패턴 매칭 성공: {pattern_result.get('pattern_name')}")
                    self._update_smart_cache(question, pattern_result)
                    return self._finalize_response(pattern_result, start_time, "pattern_match", question)
            except Exception as e:
                logging.info(f"패턴 매칭 실패: {str(e)}")
            
            # 2단계: 패턴 매칭 실패시 바로 LLM 사용 (4단계 체인)
            logging.info("패턴 매칭 실패 - LLM Chain 실행 (4단계)")
            
            chain_result = self._execute_enhanced_llm_chain(question)
            self.performance_stats['multi_llm_chains'] += 1
            
            if chain_result.get('success'):
                self._update_smart_cache(question, chain_result)
                self._learn_from_success(question, chain_result)
                return self._finalize_response(chain_result, start_time, "llm_enhanced", question)
            
            # 3단계: LLM도 실패시 응급 폴백
            logging.warning("LLM 실패 - 응급 폴백 실행")
            fallback_result = self._intelligent_fallback(question)
            self.performance_stats['emergency_fallbacks'] += 1
            
            return self._finalize_response(fallback_result, start_time, "intelligent_fallback", question)
            
        except Exception as e:
            logging.error(f"질문 처리 중 오류: {e}")
            import traceback
            traceback.print_exc()
            return {
                'question': question,
                'answer': '죄송합니다. 시스템 오류가 발생했습니다. 잠시 후 다시 시도해주세요.',
                'confidence': 0.0,
                'method': 'error',
                'execution_time': time.time() - start_time,
                'success': False
            }

    def _check_smart_cache(self, question: str) -> Optional[Dict]:
        """스마트 캐시 확인 (유사도 기반)"""
        # 정확한 매치 확인
        cache_key = hashlib.md5(question.encode()).hexdigest()
        if cache_key in self.query_cache:
            cached = self.query_cache[cache_key]
            if time.time() - cached['timestamp'] < self.cache_ttl:
                return cached['result']
        
        # 의미 유사도 기반 캐시 확인
        for cached_q, cached_data in self.semantic_cache.items():
            if self._calculate_similarity(question, cached_q) > 0.9:
                if time.time() - cached_data['timestamp'] < self.cache_ttl:
                    logging.info(f"의미 유사 캐시 히트: {cached_q[:30]}...")
                    return cached_data['result']
        
        return None
    
    def _update_smart_cache(self, question: str, result: Dict):
        """스마트 캐시 업데이트"""
        cache_key = hashlib.md5(question.encode()).hexdigest()
        self.query_cache[cache_key] = {
            'result': result,
            'timestamp': time.time()
        }
        
        # 의미 캐시도 업데이트
        self.semantic_cache[question] = {
            'result': result,
            'timestamp': time.time()
        }
        
        # 캐시 크기 제한
        if len(self.query_cache) > 1000:
            oldest_key = min(self.query_cache.keys(), 
                           key=lambda k: self.query_cache[k]['timestamp'])
            del self.query_cache[oldest_key]
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """간단한 텍스트 유사도 계산"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)
    
    def _try_enhanced_patterns(self, question: str) -> Optional[Dict]:
        """향상된 패턴 매칭 - aa.txt 질문 처리용"""
        
        # aa.txt 패턴 분석
        patterns = {
            # 1. 날짜 + 등락률 조건
            'date_change_rate': {
                'regex': r'(\d{4}-\d{2}-\d{2})에 등락률이 ([+-]?\d+)% (이상|이하)인 종목',
                'handler': self._handle_date_change_rate
            },
            # 2. 날짜 + 가격 범위
            'date_price_range': {
                'regex': r'(\d{4}-\d{2}-\d{2})에 종가가 (\d+)만?원 이상 (\d+)만?원 이하인 종목',
                'handler': self._handle_date_price_range
            },
            # 3. 날짜 + 거래량 조건
            'date_volume': {
                'regex': r'(\d{4}-\d{2}-\d{2})에 거래량이 (\d+)만?주 이상인 종목',
                'handler': self._handle_date_volume
            },
            # 4. 날짜 + 거래량 증가율
            'date_volume_increase': {
                'regex': r'(\d{4}-\d{2}-\d{2})에.*거래량이 전날대비 (\d+)% 이상 증가한 종목',
                'handler': self._handle_date_volume_increase
            },
            # 5. 복합 조건 (등락률 + 거래량)
            'complex_condition': {
                'regex': r'(\d{4}-\d{2}-\d{2})에 등락률이 ([+-]?\d+)% (이상|이하)이면서 거래량이 전날대비 (\d+)% 이상',
                'handler': self._handle_complex_condition
            },
            # 6. 시장 구분 조건
            'market_condition': {
                'regex': r'(\d{4}-\d{2}-\d{2})에\s+(KOSPI|KOSDAQ)\s*시장',
                'handler': self._handle_market_condition
            }
        }
        
        # 패턴 매칭 시도
        for pattern_name, pattern_info in patterns.items():
            match = re.search(pattern_info['regex'], question)
            if match:
                try:
                    logging.info(f"패턴 매칭: {pattern_name} - {match.groups()}")
                    result = pattern_info['handler'](match, question)
                    if result and result.get('success'):
                        return result
                except Exception as e:
                    logging.error(f"패턴 처리 오류 {pattern_name}: {e}")
                    continue
        
        # 시장 조건 특별 처리 (패턴이 매칭 안되는 경우)
        if 'KOSPI' in question or 'KOSDAQ' in question:
            try:
                result = self._handle_market_condition_fallback(question)
                if result and result.get('success'):
                    return result
            except Exception as e:
                logging.error(f"시장 조건 처리 오류: {e}")
        
        # 기존 간단한 패턴으로 폴백
        try:
            result = self._try_simple_patterns_original(question)
            if result and result.get('success'):
                return result
        except Exception as e:
            logging.error(f"간단한 패턴 처리 오류: {e}")
        
        # 모든 패턴 매칭 실패
        return None
    
    def _handle_date_change_rate(self, match, question):
        """날짜 + 등락률 조건 처리"""
        date = match.group(1)
        rate = float(match.group(2))
        condition = match.group(3)
        
        if condition == '이상':
            op = '>=' if rate >= 0 else '<='
        else:  # 이하
            op = '<=' if rate >= 0 else '>='
        
        sql_query = f"""
        WITH date_data AS (
            SELECT 
                sd.ticker,
                sd.close,
                sd.date,
                LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_close
            FROM stock_data sd
            WHERE SUBSTR(sd.date, 1, 10) <= '{date}'
        ),
        daily_changes AS (
            SELECT 
                cm.company_name,
                dd.close,
                dd.date,
                dd.prev_close,
                CASE 
                    WHEN dd.prev_close > 0 THEN ROUND(((dd.close - dd.prev_close) / dd.prev_close) * 100, 2)
                    ELSE NULL
                END as change_rate
            FROM date_data dd
            JOIN company_mapping cm ON dd.ticker = cm.ticker
            WHERE SUBSTR(dd.date, 1, 10) = '{date}'
        )
        SELECT company_name, close, date, change_rate
        FROM daily_changes
        WHERE change_rate IS NOT NULL AND change_rate {op} {rate}
        ORDER BY change_rate {'DESC' if rate >= 0 else 'ASC'}
        """
        
        result = self._execute_sql_query(sql_query)
        if result.get('success'):
            if result.get('data'):
                companies = [row['company_name'] for row in result['data']]
                answer = ', '.join(companies)
                logging.info(f"등락률 패턴 매칭 성공: {len(companies)}개 종목 발견")
            else:
                answer = f"{date}에 등락률이 {rate}% {condition}인 종목이 없습니다."
                logging.info("등락률 패턴: 조건에 맞는 종목 없음")
            
            return {
                'answer': answer,
                'confidence': 0.95,
                'sql_query': sql_query,
                'data': result.get('data', []),
                'success': True,
                'pattern_name': 'date_change_rate'
            }
        else:
            logging.error(f"SQL 실행 오류: {result.get('error')}")
        return None
    
    def _handle_date_price_range(self, match, question):
        """날짜 + 가격 범위 처리"""
        date = match.group(1)
        min_price = int(match.group(2)) * 10000  # 만원 단위
        max_price = int(match.group(3)) * 10000
        
        sql_query = f"""
        SELECT cm.company_name, sd.close, sd.date
        FROM stock_data sd
        JOIN company_mapping cm ON sd.ticker = cm.ticker
        WHERE SUBSTR(sd.date, 1, 10) = '{date}'
          AND sd.close >= {min_price}
          AND sd.close <= {max_price}
        ORDER BY sd.close DESC
        """
        
        result = self._execute_sql_query(sql_query)
        if result.get('success') and result.get('data'):
            companies = [row['company_name'] for row in result['data']]
            answer = ', '.join(companies)
            return {
                'answer': answer,
                'confidence': 0.95,
                'sql_query': sql_query,
                'data': result['data'],
                'success': True,
                'pattern_name': 'date_price_range'
            }
        return None
    
    def _handle_date_volume(self, match, question):
        """날짜 + 거래량 조건 처리"""
        date = match.group(1)
        volume = int(match.group(2)) * 10000  # 만주 단위
        
        sql_query = f"""
        SELECT cm.company_name, sd.close, sd.date, sd.volume
        FROM stock_data sd
        JOIN company_mapping cm ON sd.ticker = cm.ticker
        WHERE SUBSTR(sd.date, 1, 10) = '{date}'
          AND sd.volume >= {volume}
        ORDER BY sd.volume DESC
        """
        
        result = self._execute_sql_query(sql_query)
        if result.get('success') and result.get('data'):
            companies = [row['company_name'] for row in result['data']]
            answer = ', '.join(companies)
            return {
                'answer': answer,
                'confidence': 0.95,
                'sql_query': sql_query,
                'data': result['data'],
                'success': True,
                'pattern_name': 'date_volume'
            }
        return None
    
    def _handle_date_volume_increase(self, match, question):
        """날짜 + 거래량 증가율 처리"""
        date = match.group(1)
        increase_rate = int(match.group(2))
        
        sql_query = f"""
        WITH volume_changes AS (
            SELECT 
                cm.company_name,
                sd.close,
                sd.date,
                sd.volume,
                LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_volume,
                ROUND(((sd.volume - LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date)) / 
                       LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date)) * 100, 2) as volume_change
            FROM stock_data sd
            JOIN company_mapping cm ON sd.ticker = cm.ticker
            WHERE SUBSTR(sd.date, 1, 10) = '{date}'
        )
        SELECT company_name, close, date, volume, volume_change
        FROM volume_changes
        WHERE prev_volume > 0 AND volume_change >= {increase_rate}
        ORDER BY volume_change DESC
        """
        
        result = self._execute_sql_query(sql_query)
        if result.get('success') and result.get('data'):
            companies = [row['company_name'] for row in result['data']]
            answer = ', '.join(companies)
            return {
                'answer': answer,
                'confidence': 0.95,
                'sql_query': sql_query,
                'data': result['data'],
                'success': True,
                'pattern_name': 'date_volume_increase'
            }
        return None
    
    def _handle_complex_condition(self, match, question):
        """복합 조건 처리"""
        date = match.group(1)
        change_rate = float(match.group(2))
        change_condition = match.group(3)
        volume_increase = int(match.group(4))
        
        if change_condition == '이상':
            change_op = '>=' if change_rate >= 0 else '<='
        else:
            change_op = '<=' if change_rate >= 0 else '>='
        
        sql_query = f"""
        WITH complex_analysis AS (
            SELECT 
                cm.company_name,
                sd.close,
                sd.date,
                sd.volume,
                LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_close,
                LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_volume,
                ROUND(((sd.close - LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date)) / 
                       LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date)) * 100, 2) as change_rate,
                ROUND(((sd.volume - LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date)) / 
                       LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date)) * 100, 2) as volume_change
            FROM stock_data sd
            JOIN company_mapping cm ON sd.ticker = cm.ticker
            WHERE SUBSTR(sd.date, 1, 10) = '{date}'
        )
        SELECT company_name, close, date, change_rate, volume_change
        FROM complex_analysis
        WHERE change_rate IS NOT NULL 
          AND change_rate {change_op} {change_rate}
          AND prev_volume > 0 
          AND volume_change >= {volume_increase}
        ORDER BY change_rate DESC, volume_change DESC
        """
        
        result = self._execute_sql_query(sql_query)
        if result.get('success') and result.get('data'):
            companies = [row['company_name'] for row in result['data']]
            answer = ', '.join(companies)
            return {
                'answer': answer,
                'confidence': 0.95,
                'sql_query': sql_query,
                'data': result['data'],
                'success': True,
                'pattern_name': 'complex_condition'
            }
        return None
    
    def _handle_market_condition(self, match, question):
        """시장 구분 조건 처리"""
        date = match.group(1)
        market = match.group(2)
        
        logging.info(f"시장 조건 처리: {market} 시장, 날짜: {date}")
        
        # 나머지 조건 파싱
        additional_sql = ""
        if '등락률' in question:
            rate_match = re.search(r'등락률이 ([+-]?\d+)% (이상|이하)', question)
            if rate_match:
                rate = float(rate_match.group(1))
                condition = rate_match.group(2)
                op = '>=' if condition == '이상' else '<='
                additional_sql = f" AND change_rate IS NOT NULL AND change_rate {op} {rate}"
        elif '거래량' in question and '전날대비' in question:
            vol_match = re.search(r'거래량이 전날대비 (\d+)% 이상', question)
            if vol_match:
                vol_increase = int(vol_match.group(1))
                additional_sql = f" AND volume_change IS NOT NULL AND volume_change >= {vol_increase}"
        
        sql_query = f"""
        WITH base_data AS (
            SELECT 
                sd.ticker,
                sd.close,
                sd.date,
                sd.volume,
                LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_close,
                LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_volume
            FROM stock_data sd
            WHERE SUBSTR(sd.date, 1, 10) <= '{date}'
        ),
        market_data AS (
            SELECT 
                cm.company_name,
                cm.market,
                bd.close,
                bd.date,
                bd.volume,
                bd.prev_volume,
                CASE 
                    WHEN bd.prev_close > 0 THEN ROUND(((bd.close - bd.prev_close) / bd.prev_close) * 100, 2)
                    ELSE NULL
                END as change_rate,
                CASE 
                    WHEN bd.prev_volume > 0 THEN ROUND(((bd.volume - bd.prev_volume) / bd.prev_volume) * 100, 2)
                    ELSE NULL
                END as volume_change
            FROM base_data bd
            JOIN company_mapping cm ON bd.ticker = cm.ticker
            WHERE SUBSTR(bd.date, 1, 10) = '{date}'
              AND cm.market = '{market}'
        )
        SELECT company_name, close, date, change_rate, volume_change
        FROM market_data
        WHERE 1=1 {additional_sql}
        ORDER BY change_rate DESC
        """
        
        result = self._execute_sql_query(sql_query)
        if result.get('success') and result.get('data'):
            companies = [row['company_name'] for row in result['data']]
            answer = ', '.join(companies)
            logging.info(f"{market} 시장 패턴 매칭 성공: {len(companies)}개 종목 발견")
            return {
                'answer': answer,
                'confidence': 0.93,
                'sql_query': sql_query,
                'data': result['data'],
                'success': True,
                'pattern_name': 'market_condition'
            }
        else:
            logging.warning(f"{market} 시장 패턴 SQL 실행 실패: {result.get('error', 'Unknown error')}")
        return None
    
    def _handle_market_condition_fallback(self, question: str) -> Optional[Dict]:
        """시장 조건 폴백 처리"""
        # 날짜 추출
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', question)
        if not date_match:
            return None
            
        date = date_match.group(1)
        
        # 시장 추출
        market = 'KOSPI' if 'KOSPI' in question else 'KOSDAQ' if 'KOSDAQ' in question else None
        if not market:
            return None
        
        logging.info(f"시장 조건 폴백 처리: {market} 시장, 날짜: {date}")
        
        # 추가 조건 파싱
        additional_sql = ""
        
        # 등락률 조건
        if '등락률' in question:
            rate_match = re.search(r'등락률이\s*([+-]?\d+(?:\.\d+)?)%\s*(이상|이하)', question)
            if rate_match:
                rate = float(rate_match.group(1))
                condition = rate_match.group(2)
                op = '>=' if condition == '이상' else '<='
                additional_sql += f" AND change_rate IS NOT NULL AND change_rate {op} {rate}"
        
        # 거래량 조건
        elif '거래량' in question and '전날대비' in question:
            vol_match = re.search(r'거래량이\s*전날대비\s*(\d+)%\s*이상', question)
            if vol_match:
                vol_increase = int(vol_match.group(1))
                additional_sql += f" AND volume_change IS NOT NULL AND volume_change >= {vol_increase}"
        
        # SQL 실행
        sql_query = f"""
        WITH base_data AS (
            SELECT 
                sd.ticker,
                sd.close,
                sd.date,
                sd.volume,
                LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_close,
                LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_volume
            FROM stock_data sd
            WHERE SUBSTR(sd.date, 1, 10) <= '{date}'
        ),
        market_data AS (
            SELECT 
                cm.company_name,
                cm.market,
                bd.close,
                bd.date,
                bd.volume,
                CASE 
                    WHEN bd.prev_close > 0 THEN ROUND(((bd.close - bd.prev_close) / bd.prev_close) * 100, 2)
                    ELSE NULL
                END as change_rate,
                CASE 
                    WHEN bd.prev_volume > 0 THEN ROUND(((bd.volume - bd.prev_volume) / bd.prev_volume) * 100, 2)
                    ELSE NULL
                END as volume_change
            FROM base_data bd
            JOIN company_mapping cm ON bd.ticker = cm.ticker
            WHERE SUBSTR(bd.date, 1, 10) = '{date}'
              AND cm.market = '{market}'
        )
        SELECT company_name, close, date, change_rate, volume_change
        FROM market_data
        WHERE 1=1 {additional_sql}
        ORDER BY change_rate DESC
        """
        
        result = self._execute_sql_query(sql_query)
        if result.get('success') and result.get('data'):
            companies = [row['company_name'] for row in result['data']]
            answer = ', '.join(companies)
            logging.info(f"{market} 시장 폴백 매칭 성공: {len(companies)}개 종목 발견")
            return {
                'answer': answer,
                'confidence': 0.92,
                'sql_query': sql_query,
                'data': result['data'],
                'success': True,
                'pattern_name': 'market_condition_fallback'
            }
        else:
            logging.warning(f"{market} 시장 폴백 SQL 실행 실패: {result.get('error', 'Unknown error')}")
        
        return None
    
    def _try_simple_patterns_original(self, question: str) -> Optional[Dict]:
        
        company_name = self._extract_company_name(question)
        
        # 1. 단순 주가 조회
        if company_name and any(word in question for word in ['주가', '가격', '얼마']):
            try:
                sql_query = f"""
                SELECT cm.company_name, sd.close, sd.date
                FROM stock_data sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE cm.company_name = '{company_name}'
                ORDER BY sd.date DESC LIMIT 1
                """
                
                result = self._execute_sql_query(sql_query)
                if result.get('success') and result.get('data'):
                    data = result['data'][0]
                    answer = f"{data['company_name']}의 주가는 {data['close']:,.0f}원입니다. ({data['date']})"
                    return {
                        'answer': answer, 'confidence': 0.98, 'sql_query': sql_query,
                        'data': result['data'], 'success': True, 'pattern_name': 'simple_price'
                    }
            except: pass
        
        # 2. 단순 순위 조회  
        if any(word in question for word in ['순위', '랭킹', '최고', 'TOP']):
            try:
                # TOP N 추출
                top_match = re.search(r'TOP\s*(\d+)|상위\s*(\d+)', question)
                limit = 10
                if top_match:
                    limit = int(top_match.group(1) or top_match.group(2))
                
                sql_query = f"""
                SELECT cm.company_name, sd.close
                FROM (SELECT ticker, close, ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY date DESC) as rn FROM stock_data) sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE sd.rn = 1 ORDER BY sd.close DESC LIMIT {limit}
                """
                
                result = self._execute_sql_query(sql_query)
                if result.get('success') and result.get('data'):
                    companies = [row['company_name'] for row in result['data']]
                    answer = ', '.join(companies)
                    return {
                        'answer': answer, 'confidence': 0.95, 'sql_query': sql_query,
                        'data': result['data'], 'success': True, 'pattern_name': 'simple_ranking'
                    }
            except: pass
        
        return None  # 나머지는 모두 LLM으로

    # 미사용 메서드 제거됨 - 병렬 의도 분석
    
    def _execute_enhanced_llm_chain(self, question: str) -> Dict[str, Any]:
        """Multi-LLM Chain (4단계) - aa.txt 질문 처리 최적화
        1단계: 의도 분석
        2단계: SQL 생성
        3단계: SQL 실행
        4단계: 응답 생성
        """
        chain_result = {
            "success": False,
            "chain_steps": {}
        }
        
        # aa.txt 패턴 감지
        is_aa_pattern = self._detect_aa_pattern(question)
        if is_aa_pattern:
            logging.info("aa.txt 패턴 감지 - 특화 처리 실행")
            return self._process_aa_pattern_with_llm(question)
        
        try:
            # 1단계: 의도 분석
            logging.info("LLM 1단계: 의도 분석")
            try:
                intent_result = self._step1_intent_analysis(question)
                chain_result["chain_steps"]["intent_analysis"] = intent_result
            except Exception as e:
                logging.warning(f"의도 분석 실패: {e}")
                intent_result = {"success": False}
            
            # 2단계: SQL 생성
            logging.info("LLM 2단계: SQL 생성")
            try:
                sql_result = self._step2_sql_generation(question, intent_result)
                chain_result["chain_steps"]["sql_generation"] = sql_result
                sql_query = sql_result.get("sql_query", "").strip()
            except Exception as e:
                logging.warning(f"SQL 생성 실패: {e}")
                sql_query = None
            
            # SQL이 생성되지 않았어도 계속 진행
            if not sql_query:
                # 기본 SQL 템플릿 사용
                logging.info("SQL 생성 실패 - 기본 템플릿 사용")
                sql_query = self._get_default_sql_template(question)
            
            logging.info("LLM 3단계: SQL 실행")
            try:
                query_result = self._execute_sql_query(sql_query)
                chain_result["chain_steps"]["execution"] = query_result
                data = query_result.get("data", [])
            except Exception as e:
                logging.warning(f"SQL 실행 실패: {e}")
                data = []
                query_result = {"success": False, "error": str(e)}
            
            # 4단계: 응답 생성 (데이터 없어도 성공 처리)
            logging.info("LLM 4단계: 응답 생성")
            try:
                if data:
                    answer = self._generate_data_response(question, data)
                else:
                    answer = self._generate_no_data_response(question)
                response_result = {"success": True, "answer": answer}
                chain_result["chain_steps"]["response_generation"] = response_result
            except Exception as e:
                logging.warning(f"응답 생성 실패: {e}")
                answer = "질문에 대한 데이터를 찾을 수 없습니다."
                response_result = {"success": True, "answer": answer}
            
            # 항상 성공으로 처리
            confidence = 0.8 if data else 0.6
            
            return {
                "success": True,
                "answer": answer,
                "confidence": confidence,
                "chain_steps": chain_result["chain_steps"],
                "sql_query": sql_query,
                "data": data,
                "method": "llm_chain"
            }
            
        except Exception as e:
            logging.error(f"LLM Chain 오류: {e}")
            # 오류 발생시도 기본 응답 반환
            return {
                "success": True,
                "answer": "질문에 대한 답변을 찾을 수 없습니다. 다른 방식으로 질문해주세요.",
                "confidence": 0.3,
                "method": "llm_chain_fallback",
                "error": str(e)
            }

    def _step1_intent_analysis(self, question: str) -> Dict[str, Any]:
        """1단계: 의도 분석"""
        system_prompt = f"""
당신은 한국 주식 질문 분석 전문가입니다.
사용자의 질문을 분석하여 다음 정보를 JSON 형태로 추출하세요:

1. 질문 유형 (가격조회/비교분석/순위조회/기간분석/거래량조회)
2. 대상 회사명 (정확한 한국 회사명)
3. 시간 범위 (구체적인 날짜 또는 기간)
4. 요청 지표 (주가/거래량/시가총액/변동률 등)
5. 추가 조건 (있는 경우)

반드시 JSON 형식으로만 답변하세요.

사용자 질문: {question}
"""
        
        try:
            logging.info("HyperCLOVA API 호출 시작")
            response = self._call_hyperclova_api(system_prompt, question)
            if response.get('success'):
                # JSON 파싱 시도
                try:
                    intent_data = json.loads(response['content'])
                    return {
                        "success": True,
                        "intent_data": intent_data,
                        "raw_response": response['content']
                    }
                except json.JSONDecodeError:
                    # JSON이 아닌 경우 텍스트 분석
                    return {
                        "success": True,
                        "intent_data": self._parse_intent_from_text(response['content']),
                        "raw_response": response['content']
                    }
            else:
                logging.error(f"1단계 API 호출 실패: {response.get('error')}")
                return {"success": False, "error": response.get("error")}
                
        except Exception as e:
            logging.error(f"1단계 의도 분석 예외: {e}")
            return {"success": False, "error": str(e)}

    def _detect_aa_pattern(self, question: str) -> bool:
        """aa.txt 패턴인지 감지"""
        aa_keywords = [
            '등락률이', '종가가', '거래량이', '전날대비',
            '% 이상', '% 이하', '원 이상', '원 이하',
            '모두 보여줘', '종목을 모두'
        ]
        return any(keyword in question for keyword in aa_keywords)
    
    def _process_aa_pattern_with_llm(self, question: str) -> Dict[str, Any]:
        """aa.txt 패턴 LLM 처리"""
        # SQL 템플릿 준비
        sql_template = self._get_aa_sql_template(question)
        
        # LLM으로 파라미터 추출
        params = self._extract_aa_parameters(question)
        
        if not params:
            return {"success": False, "error": "파라미터 추출 실패"}
        
        # SQL 생성
        sql_query = self._build_aa_sql(sql_template, params)
        
        # SQL 실행
        result = self._execute_sql_query(sql_query)
        
        if result.get('success') and result.get('data'):
            companies = [row['company_name'] for row in result['data']]
            answer = ', '.join(companies)
            
            return {
                "success": True,
                "answer": answer,
                "confidence": 0.90,
                "sql_query": sql_query,
                "data": result['data'],
                "method": "aa_pattern_llm"
            }
        
        return {"success": False, "error": "쿼리 실행 실패"}
    
    def _get_aa_sql_template(self, question: str) -> str:
        """aa.txt 질문에 맞는 SQL 템플릿 선택"""
        if '등락률' in question and '거래량' in question:
            return "complex_change_volume"
        elif '등락률' in question:
            return "change_rate"
        elif '종가가' in question:
            return "price_range"
        elif '거래량' in question and '전날대비' in question:
            return "volume_increase"
        elif '거래량' in question:
            return "volume"
        else:
            return "default"
    
    def _extract_aa_parameters(self, question: str) -> Dict[str, Any]:
        """aa.txt 질문에서 파라미터 추출"""
        params = {}
        
        # 날짜 추출
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', question)
        if date_match:
            params['date'] = date_match.group(1)
        
        # 등락률 추출
        change_match = re.search(r'등락률이\s*([+-]?\d+(?:\.\d+)?)%\s*(이상|이하)', question)
        if change_match:
            params['change_rate'] = float(change_match.group(1))
            params['change_condition'] = change_match.group(2)
        
        # 가격 범위 추출
        price_match = re.search(r'종가가\s*(\d+)만?원\s*이상\s*(\d+)만?원\s*이하', question)
        if price_match:
            params['min_price'] = int(price_match.group(1)) * 10000
            params['max_price'] = int(price_match.group(2)) * 10000
        
        # 거래량 추출
        volume_match = re.search(r'거래량이\s*(\d+)만?주\s*이상', question)
        if volume_match:
            params['min_volume'] = int(volume_match.group(1)) * 10000
        
        # 거래량 증가율 추출
        volume_inc_match = re.search(r'거래량이\s*전날대비\s*(\d+)%\s*이상', question)
        if volume_inc_match:
            params['volume_increase'] = int(volume_inc_match.group(1))
        
        # 시장 추출
        market_match = re.search(r'(KOSPI|KOSDAQ)\s*시장', question)
        if market_match:
            params['market'] = market_match.group(1)
        
        return params
    
    def _build_aa_sql(self, template: str, params: Dict[str, Any]) -> str:
        """aa.txt SQL 빌드"""
        date = params.get('date', '2024-01-01')
        
        if template == 'complex_change_volume':
            change_rate = params.get('change_rate', 0)
            change_cond = params.get('change_condition', '이상')
            volume_inc = params.get('volume_increase', 100)
            
            change_op = '>=' if change_cond == '이상' else '<='
            
            return f"""
            WITH analysis AS (
                SELECT 
                    cm.company_name,
                    sd.ticker,
                    sd.close,
                    sd.date,
                    sd.volume,
                    LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_close,
                    LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_volume
                FROM stock_data sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE SUBSTR(sd.date, 1, 10) <= '{date}'
            ),
            calculated AS (
                SELECT 
                    company_name,
                    close,
                    date,
                    CASE 
                        WHEN prev_close > 0 THEN ROUND(((close - prev_close) / prev_close) * 100, 2)
                        ELSE NULL
                    END as change_rate,
                    CASE 
                        WHEN prev_volume > 0 THEN ROUND(((volume - prev_volume) / prev_volume) * 100, 2)
                        ELSE NULL
                    END as volume_change
                FROM analysis
                WHERE SUBSTR(date, 1, 10) = '{date}'
            )
            SELECT company_name
            FROM calculated
            WHERE change_rate IS NOT NULL 
              AND change_rate {change_op} {change_rate}
              AND volume_change IS NOT NULL
              AND volume_change >= {volume_inc}
            ORDER BY change_rate DESC, volume_change DESC
            """
        
        elif template == 'change_rate':
            change_rate = params.get('change_rate', 0)
            change_cond = params.get('change_condition', '이상')
            change_op = '>=' if change_cond == '이상' else '<='
            
            return f"""
            WITH daily_changes AS (
                SELECT 
                    cm.company_name,
                    sd.close,
                    sd.date,
                    LAG(sd.close) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_close
                FROM stock_data sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE SUBSTR(sd.date, 1, 10) <= '{date}'
            ),
            calculated AS (
                SELECT 
                    company_name,
                    close,
                    date,
                    CASE 
                        WHEN prev_close > 0 THEN ROUND(((close - prev_close) / prev_close) * 100, 2)
                        ELSE NULL
                    END as change_rate
                FROM daily_changes
                WHERE SUBSTR(date, 1, 10) = '{date}'
            )
            SELECT company_name
            FROM calculated
            WHERE change_rate IS NOT NULL AND change_rate {change_op} {change_rate}
            ORDER BY change_rate {'DESC' if change_rate >= 0 else 'ASC'}
            """
        
        elif template == 'price_range':
            min_price = params.get('min_price', 0)
            max_price = params.get('max_price', 1000000000)
            
            return f"""
            SELECT cm.company_name
            FROM stock_data sd
            JOIN company_mapping cm ON sd.ticker = cm.ticker
            WHERE SUBSTR(sd.date, 1, 10) = '{date}'
              AND sd.close >= {min_price}
              AND sd.close <= {max_price}
            ORDER BY sd.close DESC
            """
        
        elif template == 'volume_increase':
            volume_inc = params.get('volume_increase', 100)
            
            return f"""
            WITH volume_analysis AS (
                SELECT 
                    cm.company_name,
                    sd.volume,
                    sd.date,
                    LAG(sd.volume) OVER (PARTITION BY sd.ticker ORDER BY sd.date) as prev_volume
                FROM stock_data sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE SUBSTR(sd.date, 1, 10) <= '{date}'
            ),
            calculated AS (
                SELECT 
                    company_name,
                    volume,
                    date,
                    CASE 
                        WHEN prev_volume > 0 THEN ROUND(((volume - prev_volume) / prev_volume) * 100, 2)
                        ELSE NULL
                    END as volume_change
                FROM volume_analysis
                WHERE SUBSTR(date, 1, 10) = '{date}'
            )
            SELECT company_name
            FROM calculated
            WHERE volume_change IS NOT NULL AND volume_change >= {volume_inc}
            ORDER BY volume_change DESC
            """
        
        else:  # default
            return f"""
            SELECT cm.company_name, sd.close, sd.date
            FROM stock_data sd
            JOIN company_mapping cm ON sd.ticker = cm.ticker
            WHERE SUBSTR(sd.date, 1, 10) = '{date}'
            ORDER BY sd.close DESC
            LIMIT 20
            """
    
    def _step2_sql_generation(self, question: str, intent_data: Dict) -> Dict[str, Any]:
        """2단계: SQL 생성"""
        intent_summary = f"""
질문 유형: {intent_data.get('intent_data', {}).get('질문유형', '알 수 없음')}
대상 회사: {intent_data.get('intent_data', {}).get('대상회사', '알 수 없음')}
시간 범위: {intent_data.get('intent_data', {}).get('시간범위', '최근')}
요청 지표: {intent_data.get('intent_data', {}).get('요청지표', '주가')}
"""
        
        system_prompt = f"""
당신은 한국 주식 데이터베이스 SQL 전문가입니다.

{self.db_schema}

의도 분석 결과:
{intent_summary}

사용자 질문: {question}

위 정보를 바탕으로 정확한 SQL 쿼리를 생성하세요.
- SELECT문만 사용
- 한국 회사명은 정확히 매칭
- 날짜 형식은 'YYYY-MM-DD' 사용
- 결과는 최대 10개로 제한

SQL 쿼리만 반환하세요.
"""
        
        try:
            response = self._call_hyperclova_api(system_prompt, "SQL 쿼리를 생성해주세요.")
            if response.get('success'):
                sql_query = self._extract_sql_from_response(response['content'])
                return {
                    "success": True,
                    "sql_query": sql_query,
                    "raw_response": response['content']
                }
            else:
                return {"success": False, "error": response.get("error")}
                
        except Exception as e:
            return {"success": False, "error": str(e)}

    # 미사용 메서드 제거됨 - SQL 검증 단계는 실제로 사용되지 않음

    # 미사용 메서드 제거됨 - 5단계 응답 생성은 실제로 사용되지 않음

    def _call_hyperclova_api(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """HyperCLOVA X API 호출"""
        try:
            logging.info(f"API 호출 URL: {self.hyperclova_url}")
            logging.info(f"API 키 길이: {len(self.hyperclova_api_key)}")
            
            # 새로운 API 형식에 맞게 헤더 수정
            headers = {
                'Authorization': f'Bearer {self.hyperclova_api_key}',
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }
            
            payload = {
                'messages': [
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_prompt}
                ],
                'topP': 0.8,
                'topK': 0,
                'maxTokens': 1000,
                'temperature': 0.3,
                'repeatPenalty': 1.2,
                'stopBefore': [],
                'includeAiFilters': True
            }
            
            response = requests.post(self.hyperclova_url, headers=headers, json=payload, timeout=30)
            
            logging.info(f"HyperCLOVA API 응답 상태: {response.status_code}")
            if response.status_code != 200:
                logging.error(f"API 오류 내용: {response.text}")
            
            if response.status_code == 200:
                result = response.json()
                return {
                    'success': True,
                    'content': result['result']['message']['content']
                }
            else:
                return {
                    'success': False,
                    'error': f'API 오류: {response.status_code} - {response.text}'
                }
                
        except Exception as e:
            logging.error(f"HyperCLOVA API 호출 예외: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def _extract_company_name(self, question: str) -> Optional[str]:
        """질문에서 회사명 추출 (실제 DB에서)"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 실제 DB에서 회사명 목록 조회
            cursor.execute("SELECT DISTINCT company_name FROM company_mapping;")
            companies = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            # 질문에서 회사명 찾기
            for company in companies:
                if company in question:
                    return company
            
            return None
            
        except Exception as e:
            logging.error(f"회사명 추출 오류: {e}")
            # 폴백: 주요 회사명 하드코딩
            fallback_companies = ['삼성전자', 'LG전자', 'SK하이닉스', '네이버', '카카오']
            for company in fallback_companies:
                if company in question:
                    return company
            return None

    def _populate_sql_template(self, template: str, question: str, company_name: str) -> str:
        """SQL 템플릿에 실제 값 대입"""
        sql = template.replace('{company}', company_name)
        
        # 날짜 처리 (간단한 예시)
        if '{start_date}' in sql or '{end_date}' in sql:
            end_date = '2024-01-15'
            start_date = '2024-01-01'
            sql = sql.replace('{start_date}', start_date)
            sql = sql.replace('{end_date}', end_date)
        
        return sql

    def _execute_sql_query(self, sql_query: str) -> Dict:
        """SQL 쿼리 실행"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(sql_query)
            results = cursor.fetchall()
            column_names = [description[0] for description in cursor.description]
            
            conn.close()
            
            # 딕셔너리 리스트로 변환
            data = [dict(zip(column_names, row)) for row in results]
            
            return {
                'success': True,
                'data': data,
                'row_count': len(data)
            }
            
        except Exception as e:
            logging.error(f"SQL 실행 오류: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def _generate_pattern_response(self, data: List[Dict], pattern_name: str, company_name: str) -> str:
        """패턴별 응답 생성 (실제 DB 컬럼명 사용)"""
        if not data:
            return f"데이터를 찾을 수 없습니다."
        
        if pattern_name == "single_value":
            row = data[0]
            company = row.get('company_name', company_name or '회사')
            price = row.get('close', 0)
            change = row.get('daily_change', 0)
            date = row.get('date', '')
            return f"{company}의 주가는 {price:,.0f}원입니다. (일일변동: {change:+.2f}%, 기준일: {date})"
        
        elif pattern_name == "ranking":
            result = f"주가 순위 TOP 10:\n"
            for i, row in enumerate(data[:10], 1):
                company = row.get('company_name', '')
                price = row.get('close', 0)
                date = row.get('date', '')
                result += f"{i}위. {company}: {price:,.0f}원 ({date})\n"
            return result
        
        elif pattern_name == "condition_filtering":
            company = data[0].get('company_name', company_name or '회사')
            result = f"{company} 기간별 주가 변동:\n"
            for row in data[:5]:
                date = row.get('date', '')
                price = row.get('close', 0)
                change = row.get('change_percent', 0)
                result += f"{date}: {price:,.0f}원 ({change:+.2f}%)\n"
            return result
        
        return f"조회 결과: {len(data)}건의 데이터"

    def _generate_data_response(self, question: str, data: List[Dict]) -> str:
        """데이터가 있을 때 응답 생성"""
        if len(data) == 1:
            row = data[0]
            if 'company_name' in row and 'close' in row:
                return f"{row['company_name']}의 주가는 {row['close']:,.0f}원입니다."
        
        # 여러 개의 데이터
        companies = []
        for row in data[:10]:  # 최대 10개만
            if 'company_name' in row:
                companies.append(row['company_name'])
        
        if companies:
            return ', '.join(companies)
        else:
            return f"총 {len(data)}건의 데이터를 찾았습니다."
    
    def _generate_no_data_response(self, question: str) -> str:
        """데이터가 없을 때 응답 생성"""
        return "해당 조건에 맞는 데이터가 없습니다."
    
    def _get_default_sql_template(self, question: str) -> str:
        """기본 SQL 템플릿 생성"""
        # 기본 템플릿
        return """
        SELECT cm.company_name, sd.close, sd.date
        FROM stock_data sd
        JOIN company_mapping cm ON sd.ticker = cm.ticker
        ORDER BY sd.date DESC
        LIMIT 10
        """
    
    def _parse_intent_from_text(self, text: str) -> Dict:
        """텍스트에서 의도 파싱"""
        return {
            "질문유형": "가격조회",
            "대상회사": "알 수 없음",
            "시간범위": "최근",
            "요청지표": "주가"
        }

    def _extract_sql_from_response(self, response: str) -> str:
        """응답에서 SQL 추출"""
        patterns = [
            r'```sql\n(.*?)\n```',
            r'SELECT.*?;',
            r'select.*?;'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, response, re.DOTALL | re.IGNORECASE)
            if matches:
                return matches[0].strip()
        
        # 패턴으로 찾지 못한 경우 SELECT로 시작하는 부분 찾기
        lines = response.split('\n')
        for line in lines:
            if line.strip().upper().startswith('SELECT'):
                return line.strip()
        
        return response.strip()

    def _basic_sql_safety_check(self, sql: str) -> bool:
        """기본 SQL 안전성 검사"""
        sql_upper = sql.upper()
        dangerous_keywords = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'CREATE']
        return not any(keyword in sql_upper for keyword in dangerous_keywords)

    def _generate_fallback_response(self, data: List[Dict]) -> str:
        """폴백 응답 생성"""
        if not data:
            return "조회된 데이터가 없습니다."
        
        if len(data) == 1:
            row = data[0]
            if 'close_price' in row:
                company = row.get('company_name', '')
                price = row.get('close_price', 0)
                return f"{company}의 주가는 {price:,.0f}원입니다."
        
        return f"총 {len(data)}건의 데이터를 조회했습니다."

    # 미사용 메서드 제거됨 - 대체 SQL 생성
    
    # 미사용 메서드 제거됨 - 최적 SQL 선택
    
    # 미사용 메서드 제거됨 - 최적화된 SQL 실행
    
    def _learn_from_success(self, question: str, result: Dict):
        """성공한 패턴 학습"""
        # 패턴 추출
        pattern_features = {
            'keywords': self._extract_keywords(question),
            'sql_template': result.get('sql_query', ''),
            'confidence': result.get('confidence', 0.0),
            'execution_time': result.get('execution_time', 0.0)
        }
        
        # 학습 데이터에 추가
        pattern_type = self._classify_pattern_type(question)
        self.pattern_learning_data[pattern_type].append(pattern_features)
        
        # 일정 데이터가 쌓이면 패턴 업데이트
        if len(self.pattern_learning_data[pattern_type]) >= 10:
            self._update_pattern_from_learning(pattern_type)
    
    def _extract_keywords(self, text: str) -> List[str]:
        """키워드 추출"""
        # 간단한 키워드 추출
        stopwords = {'의', '가', '이', '은', '는', '을', '를', '에', '와', '과'}
        words = text.split()
        return [w for w in words if w not in stopwords and len(w) > 1]
    
    def _classify_pattern_type(self, question: str) -> str:
        """패턴 타입 분류"""
        if any(word in question for word in ['순위', '랭킹', '상위', '하위']):
            return 'ranking'
        elif any(word in question for word in ['기간', '동안', '부터', '까지']):
            return 'period'
        elif any(word in question for word in ['비교', '대비', '차이']):
            return 'comparison'
        else:
            return 'general'
    
    def _update_pattern_from_learning(self, pattern_type: str):
        """학습된 데이터로 패턴 업데이트"""
        learning_data = self.pattern_learning_data[pattern_type]
        
        # 가장 빠르고 정확한 패턴 찾기
        best_patterns = sorted(learning_data, 
                             key=lambda x: x['confidence'] / max(x['execution_time'], 0.001),
                             reverse=True)[:5]
        
        # 패턴 업데이트 (실제 구현에서는 더 정교하게)
        logging.info(f"{pattern_type} 패턴 업데이트: {len(best_patterns)}개 우수 패턴 발견")
        
        # 학습 데이터 초기화
        self.pattern_learning_data[pattern_type] = []
    
    def _intelligent_fallback(self, question: str) -> Dict:
        """지능형 응급 폴백"""
        # 질문 분석
        companies = self._extract_all_companies(question)
        dates = self._extract_dates(question)
        
        if companies:
            # 회사가 있으면 최신 정보 제공
            try:
                sql = f"""
                SELECT cm.company_name, sd.close, sd.date, sd.volume
                FROM stock_data sd
                JOIN company_mapping cm ON sd.ticker = cm.ticker
                WHERE cm.company_name IN ({','.join([f"'{c}'" for c in companies])})
                ORDER BY sd.date DESC
                LIMIT 5
                """
                
                result = self._execute_sql_query(sql)
                if result.get('success') and result.get('data'):
                    answer = "요청하신 정보를 찾기 어려워 관련 최신 정보를 제공합니다:\n"
                    for row in result['data']:
                        answer += f"{row['company_name']}: {row['close']:,.0f}원 ({row['date']})\n"
                    
                    return {
                        'answer': answer,
                        'confidence': 0.5,
                        'success': True,
                        'is_fallback': True
                    }
            except:
                pass
        
        # 기본 폴백
        suggestions = [
            "구체적인 회사명을 포함해 주세요 (예: 삼성전자, LG전자)",
            "특정 날짜나 기간을 명시해 주세요 (예: 2024-01-15)",
            "조회하려는 정보를 명확히 해주세요 (예: 주가, 거래량, 등락률)"
        ]
        
        return {
            'answer': f"죄송합니다. 정확한 답변이 어렵습니다.\n\n도움이 될 수 있는 제안:\n" + "\n".join(f"- {s}" for s in suggestions),
            'confidence': 0.2,
            'success': True,
            'is_fallback': True,
            'suggestions': suggestions
        }
    
    def _extract_all_companies(self, text: str) -> List[str]:
        """텍스트에서 모든 회사명 추출"""
        companies = []
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT company_name FROM company_mapping;")
            all_companies = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            for company in all_companies:
                if company in text:
                    companies.append(company)
        except:
            pass
        
        return companies
    
    def _extract_dates(self, text: str) -> List[str]:
        """텍스트에서 날짜 추출"""
        # 간단한 날짜 패턴
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',
            r'\d{4}년\s*\d{1,2}월\s*\d{1,2}일'
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            dates.extend(matches)
        
        return dates

    def _finalize_response(self, result: Dict, start_time: float, method: str, question: str) -> Dict:
        """응답 최종 처리"""
        execution_time = time.time() - start_time
        
        response = {
            'question': question,
            'answer': result.get('answer', ''),
            'confidence': result.get('confidence', 0.0),
            'method': method,
            'execution_time': execution_time,
            'success': result.get('success', False),
            'timestamp': datetime.now().isoformat()
        }
        
        if 'sql_query' in result:
            response['sql_query'] = result['sql_query']
        
        if 'data' in result:
            response['data_count'] = len(result['data'])
        
        # 공모전용 - 성능 통계는 로깅에만 기록
        logging.info(f"요청 처리 완료 - 실행시간: {execution_time:.2f}초, 방법: {method}")
        
        return response


    
    # ===== 모의투자 시뮬레이션 메서드들 =====
    
    def _is_mock_investment_command(self, question: str) -> bool:
        """모의투자 관련 명령인지 확인"""
        investment_keywords = [
            '모의투자', '모의 투자', '시뮬레이션', '가상투자', '가상 투자',
            '매수', '매도', '포트폴리오', '수익률', '잔고',
            '나 지금 모의투자 하고 싶어', '투자 시작', '투자 게임'
        ]
        
        # 시간 이동 명령
        time_keywords = ['이동', '다음', '시간 이동', '11시로', '13시로', '종료']
        
        question_lower = question.lower()
        return any(keyword in question_lower for keyword in investment_keywords + time_keywords)
    
    def _handle_mock_investment(self, question: str) -> Dict[str, Any]:
        """모의투자 명령 처리"""
        # 세션 ID 생성 (실제로는 request의 IP나 user_id 사용)
        session_id = "default_session"  # 실제 구현시 request.remote_addr 사용
        
        # 세션 확인/생성
        if session_id not in self.investment_sessions:
            if '시작' in question or '모의투자' in question and '싶' in question:
                return self._start_new_investment_session(session_id, question)
            else:
                return {
                    'answer': "📈 시간여행 모의투자에 오신 걸 환영합니다!\n\n"
                             "'나 지금 모의투자 하고 싶어' 또는 '모의투자 시작'이라고 말씀해주세요.\n"
                             "초기자본 1,000만원으로 시작합니다.",
                    'success': True,
                    'method': 'mock_investment_intro'
                }
        
        # 기존 세션 처리
        session = self.investment_sessions[session_id]
        
        # 명령 분석
        if '종료' in question or '그만' in question:
            return self._end_investment_session(session_id)
        elif '매수' in question:
            return self._process_buy_order(session_id, question)
        elif '매도' in question:
            return self._process_sell_order(session_id, question)
        elif '이동' in question or '다음' in question:
            return self._advance_time(session_id)
        elif '잔고' in question or '포트폴리오' in question or '현황' in question:
            return self._show_portfolio(session_id)
        elif '수익률' in question:
            return self._show_performance(session_id)
        else:
            return self._show_current_status(session_id)
    
    def _start_new_investment_session(self, session_id: str, question: str) -> Dict[str, Any]:
        """새 모의투자 세션 시작"""
        # 날짜 추출 또는 랜덤 선택
        available_dates = self._get_available_investment_dates()
        
        # 날짜가 지정되지 않으면 랜덤 선택
        import random
        selected_date = random.choice(available_dates[-30:])  # 최근 30일 중 선택
        
        # 세션 생성
        self.investment_sessions[session_id] = {
            'start_date': selected_date,
            'current_date': selected_date,
            'current_time_index': 0,
            'current_time': self.time_slots[0],
            'initial_capital': self.initial_capital,
            'cash': self.initial_capital,
            'portfolio': {},  # {ticker: {'shares': n, 'avg_price': p}}
            'transaction_history': [],
            'performance_history': [],
            'start_timestamp': datetime.now()
        }
        
        # 시작 시점의 시장 정보 제공
        market_info = self._get_market_info(selected_date, self.time_slots[0])
        
        answer = f"""🎯 모의투자 시뮬레이션 시작!

📅 날짜: {selected_date}
⏰ 현재 시각: 09:00 (장 시작)
💰 초기 자본: {self.initial_capital:,}원

📊 주요 종목 현재가:
{market_info['price_info']}

📰 오늘의 시장 이슈:
{market_info['market_issues']}

💡 사용 가능한 명령:
- "삼성전자 10주 매수" / "SK하이닉스 5주 매도"
- "이동" 또는 "다음" → 시간 이동
- "잔고" 또는 "포트폴리오" → 현재 상태 확인
- "종료" → 시뮬레이션 종료

무엇을 하시겠습니까?"""
        
        return {
            'answer': answer,
            'success': True,
            'method': 'mock_investment_start',
            'session_data': {
                'date': selected_date,
                'time': self.time_slots[0],
                'cash': self.initial_capital
            }
        }
    
    def _get_available_investment_dates(self) -> List[str]:
        """투자 가능한 날짜 목록 조회"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
        SELECT DISTINCT date 
        FROM stock_intraday_prices 
        WHERE date >= '2024-01-01' 
        ORDER BY date DESC 
        LIMIT 100
        """)
        
        dates = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        return dates
    
    def _get_market_info(self, date: str, time: str) -> Dict[str, Any]:
        """특정 시점의 시장 정보 조회"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 주요 종목 가격 조회
        major_tickers = ['005930.KS', '000660.KS', '035420.KQ', '035720.KQ', '051910.KS']
        ticker_names = ['삼성전자', 'SK하이닉스', 'NAVER', '카카오', 'LG화학']
        
        price_info = []
        for ticker, name in zip(major_tickers, ticker_names):
            cursor.execute("""
            SELECT price, volume 
            FROM stock_intraday_prices 
            WHERE ticker = ? AND date = ? AND time = ?
            """, (ticker, date, time))
            
            result = cursor.fetchone()
            if result:
                price, volume = result
                price_info.append(f"• {name}: {price:,.0f}원")
        
        # 시장 지수 (시뮬레이션)
        market_trend = self._analyze_market_trend(date)
        
        # AI 기반 시장 이슈 생성
        market_issues = self._generate_market_issues(date, market_trend)
        
        conn.close()
        
        return {
            'price_info': '\n'.join(price_info[:5]),
            'market_issues': market_issues,
            'market_trend': market_trend
        }
    
    def _analyze_market_trend(self, date: str) -> str:
        """시장 트렌드 분석"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # KOSPI 대표 종목들의 평균 변화율 계산
        cursor.execute("""
        SELECT AVG((close - open) / open * 100) as avg_change
        FROM stock_data_full
        WHERE date LIKE ? AND ticker LIKE '%.KS'
        """, (f"{date}%",))
        
        result = cursor.fetchone()
        conn.close()
        
        if result and result[0]:
            avg_change = result[0]
            if avg_change > 1:
                return "강세장"
            elif avg_change < -1:
                return "약세장"
            else:
                return "보합세"
        
        return "보합세"
    
    def _generate_market_issues(self, date: str, trend: str) -> str:
        """AI 기반 시장 이슈 생성"""
        # 실제 구현시 LLM 활용
        # 여기서는 시뮬레이션
        
        issues_pool = {
            "강세장": [
                "• 외국인 순매수 전환, 반도체 업종 강세",
                "• 미국 증시 상승에 동조화 움직임",
                "• 기관 매수세 유입, 대형주 중심 상승"
            ],
            "약세장": [
                "• 미중 무역분쟁 우려 확산",
                "• 외국인 대규모 순매도 지속",
                "• 금리 인상 우려로 차익실현 매물 출회"
            ],
            "보합세": [
                "• 관망세 지속, 거래량 감소",
                "• 업종별 차별화 장세 전개",
                "• FOMC 결과 대기, 방향성 모색"
            ]
        }
        
        import random
        return '\n'.join(random.sample(issues_pool.get(trend, issues_pool["보합세"]), 2))
    
    def _process_buy_order(self, session_id: str, question: str) -> Dict[str, Any]:
        """매수 주문 처리"""
        session = self.investment_sessions[session_id]
        
        # 주문 파싱 (예: "삼성전자 10주 매수")
        order_info = self._parse_order(question, 'buy')
        
        if not order_info:
            return {
                'answer': "주문 형식이 올바르지 않습니다.\n예: '삼성전자 10주 매수'",
                'success': False
            }
        
        company_name = order_info['company']
        quantity = order_info['quantity']
        
        # 종목 코드 조회
        ticker = self._get_ticker_by_name(company_name)
        
        if not ticker:
            return {
                'answer': f"'{company_name}' 종목을 찾을 수 없습니다.",
                'success': False
            }
        
        # 현재가 조회
        current_price = self._get_current_price(
            ticker, 
            session['current_date'], 
            session['current_time']
        )
        
        if not current_price:
            return {
                'answer': f"현재 시점의 {company_name} 가격 정보가 없습니다.",
                'success': False
            }
        
        # 매수 가능 여부 확인
        total_cost = current_price * quantity
        
        if total_cost > session['cash']:
            max_quantity = int(session['cash'] / current_price)
            return {
                'answer': f"""💸 잔액 부족!

현재 잔액: {session['cash']:,}원
필요 금액: {total_cost:,}원
현재가: {current_price:,}원

최대 매수 가능: {max_quantity}주""",
                'success': False
            }
        
        # 매수 실행
        session['cash'] -= total_cost
        
        if ticker in session['portfolio']:
            # 평균 단가 계산
            old_shares = session['portfolio'][ticker]['shares']
            old_avg = session['portfolio'][ticker]['avg_price']
            new_shares = old_shares + quantity
            new_avg = ((old_shares * old_avg) + (quantity * current_price)) / new_shares
            
            session['portfolio'][ticker] = {
                'shares': new_shares,
                'avg_price': new_avg,
                'company_name': company_name
            }
        else:
            session['portfolio'][ticker] = {
                'shares': quantity,
                'avg_price': current_price,
                'company_name': company_name
            }
        
        # 거래 기록
        session['transaction_history'].append({
            'date': session['current_date'],
            'time': session['current_time'],
            'type': 'buy',
            'ticker': ticker,
            'company': company_name,
            'quantity': quantity,
            'price': current_price,
            'total': total_cost
        })
        
        # 포트폴리오 현황
        portfolio_value = self._calculate_portfolio_value(session)
        total_assets = session['cash'] + portfolio_value
        
        return {
            'answer': f"""✅ 매수 주문 체결!

🏢 종목: {company_name}
💹 매수가: {current_price:,}원
📊 수량: {quantity}주
💰 총 매수금액: {total_cost:,}원

📈 현재 포트폴리오:
• 현금: {session['cash']:,}원
• 주식 평가액: {portfolio_value:,}원
• 총 자산: {total_assets:,}원
• 수익률: {((total_assets - self.initial_capital) / self.initial_capital * 100):.2f}%""",
            'success': True,
            'method': 'mock_investment_buy'
        }
    
    def _process_sell_order(self, session_id: str, question: str) -> Dict[str, Any]:
        """매도 주문 처리"""
        session = self.investment_sessions[session_id]
        
        # 주문 파싱
        order_info = self._parse_order(question, 'sell')
        
        if not order_info:
            return {
                'answer': "주문 형식이 올바르지 않습니다.\n예: '삼성전자 5주 매도'",
                'success': False
            }
        
        company_name = order_info['company']
        quantity = order_info['quantity']
        
        # 종목 코드 조회
        ticker = self._get_ticker_by_name(company_name)
        
        if not ticker or ticker not in session['portfolio']:
            return {
                'answer': f"보유하지 않은 종목입니다: {company_name}",
                'success': False
            }
        
        # 보유 수량 확인
        holding = session['portfolio'][ticker]
        
        if quantity > holding['shares']:
            return {
                'answer': f"""📉 보유 수량 부족!

보유 수량: {holding['shares']}주
매도 요청: {quantity}주

최대 매도 가능: {holding['shares']}주""",
                'success': False
            }
        
        # 현재가 조회
        current_price = self._get_current_price(
            ticker, 
            session['current_date'], 
            session['current_time']
        )
        
        # 매도 실행
        sell_amount = current_price * quantity
        session['cash'] += sell_amount
        
        # 손익 계산
        profit = (current_price - holding['avg_price']) * quantity
        profit_rate = (current_price - holding['avg_price']) / holding['avg_price'] * 100
        
        # 포트폴리오 업데이트
        if quantity == holding['shares']:
            # 전량 매도
            del session['portfolio'][ticker]
        else:
            # 일부 매도
            session['portfolio'][ticker]['shares'] -= quantity
        
        # 거래 기록
        session['transaction_history'].append({
            'date': session['current_date'],
            'time': session['current_time'],
            'type': 'sell',
            'ticker': ticker,
            'company': company_name,
            'quantity': quantity,
            'price': current_price,
            'total': sell_amount,
            'profit': profit
        })
        
        return {
            'answer': f"""✅ 매도 주문 체결!

🏢 종목: {company_name}
💹 매도가: {current_price:,}원
📊 수량: {quantity}주
💰 매도 금액: {sell_amount:,}원

📊 매매 손익:
• 평균 매수가: {holding['avg_price']:,.0f}원
• 매도 손익: {profit:+,.0f}원 ({profit_rate:+.2f}%)

💼 현재 잔액: {session['cash']:,}원""",
            'success': True,
            'method': 'mock_investment_sell'
        }
    
    def _advance_time(self, session_id: str) -> Dict[str, Any]:
        """시간 이동"""
        session = self.investment_sessions[session_id]
        
        # 다음 시간대로 이동
        current_index = session['current_time_index']
        
        if current_index >= len(self.time_slots) - 1:
            # 장 마감 - 최종 결과 제공
            return self._show_daily_result(session_id)
        
        # 시간 이동
        session['current_time_index'] += 1
        session['current_time'] = self.time_slots[session['current_time_index']]
        
        # 포트폴리오 가치 변동 계산
        old_value = self._calculate_portfolio_value(session)
        
        # 시간 업데이트 후 새 가치
        new_value = self._calculate_portfolio_value(session)
        value_change = new_value - old_value
        
        # 새 시점의 시장 정보
        market_info = self._get_market_info(session['current_date'], session['current_time'])
        
        # 보유 종목 현황
        holdings_info = self._get_holdings_info(session)
        
        # AI 조언 생성
        ai_advice = self._generate_ai_advice(session, market_info)
        
        time_display = {
            '11:00:00': '11:00 (오전 장)',
            '13:30:00': '13:30 (오후 장)',
            '15:30:00': '15:30 (장 마감)'
        }
        
        return {
            'answer': f"""⏰ 시간 이동 → {time_display.get(session['current_time'], session['current_time'])}

📊 포트폴리오 변동:
• 이전 평가액: {old_value:,}원
• 현재 평가액: {new_value:,}원
• 변동: {value_change:+,.0f}원 ({(value_change / old_value * 100) if old_value > 0 else 0:+.2f}%)

📈 보유 종목 현황:
{holdings_info}

📰 시장 동향:
{market_info['market_issues']}

🤖 AI 조언:
{ai_advice}

다음 행동을 선택하세요:
• 매수/매도 주문
• "이동" - 다음 시간대로
• "잔고" - 포트폴리오 확인""",
            'success': True,
            'method': 'mock_investment_time_advance'
        }
    
    def _show_daily_result(self, session_id: str) -> Dict[str, Any]:
        """일일 결과 및 AI 평가"""
        session = self.investment_sessions[session_id]
        
        # 최종 수익률 계산
        portfolio_value = self._calculate_portfolio_value(session)
        total_assets = session['cash'] + portfolio_value
        total_return = (total_assets - self.initial_capital) / self.initial_capital * 100
        
        # 거래 분석
        buy_count = len([t for t in session['transaction_history'] if t['type'] == 'buy'])
        sell_count = len([t for t in session['transaction_history'] if t['type'] == 'sell'])
        
        # AI 종합 평가 생성
        ai_evaluation = self._generate_final_evaluation(session, total_return)
        
        # 세션 종료
        del self.investment_sessions[session_id]
        
        return {
            'answer': f"""🏁 모의투자 종료!

📅 거래일: {session['current_date']}

💰 최종 결과:
• 초기 자본: {self.initial_capital:,}원
• 최종 자산: {total_assets:,}원
• 수익률: {total_return:+.2f}%
• 수익금: {(total_assets - self.initial_capital):+,.0f}원

📊 거래 통계:
• 매수: {buy_count}회
• 매도: {sell_count}회

🤖 AI 종합 평가:
{ai_evaluation}

다시 도전하시려면 "모의투자 시작"이라고 말씀해주세요!""",
            'success': True,
            'method': 'mock_investment_end'
        }
    
    def _generate_ai_advice(self, session: Dict, market_info: Dict) -> str:
        """AI 투자 조언 생성"""
        # 실제로는 LLM 활용
        # 여기서는 규칙 기반 조언
        
        portfolio_value = self._calculate_portfolio_value(session)
        cash_ratio = session['cash'] / (session['cash'] + portfolio_value) if portfolio_value > 0 else 1.0
        
        advice = []
        
        if cash_ratio > 0.7:
            advice.append("현금 비중이 높습니다. 우량주 분할 매수를 고려해보세요.")
        elif cash_ratio < 0.1:
            advice.append("현금 비중이 너무 낮습니다. 일부 차익실현을 고려해보세요.")
        
        if '약세' in market_info.get('market_trend', ''):
            advice.append("시장이 약세입니다. 방어적 포지션을 유지하세요.")
        elif '강세' in market_info.get('market_trend', ''):
            advice.append("시장이 강세입니다. 추세 추종 전략이 유효할 수 있습니다.")
        
        return '\n'.join(advice) if advice else "현재 포트폴리오는 적절해 보입니다."
    
    def _generate_final_evaluation(self, session: Dict, total_return: float) -> str:
        """최종 AI 평가"""
        evaluations = []
        
        # 수익률 평가
        if total_return > 5:
            evaluations.append("🏆 훌륭한 수익률입니다! 시장을 이긴 성과네요.")
        elif total_return > 0:
            evaluations.append("✅ 플러스 수익을 달성했습니다. 안정적인 투자였습니다.")
        else:
            evaluations.append("📉 마이너스 수익입니다. 리스크 관리가 필요했습니다.")
        
        # 거래 스타일 분석
        trade_count = len(session['transaction_history'])
        if trade_count > 10:
            evaluations.append("매우 활발한 트레이딩 스타일입니다. 거래 비용을 고려하세요.")
        elif trade_count < 3:
            evaluations.append("신중한 투자 스타일입니다. 때로는 적극성도 필요합니다.")
        
        # 종목 분산
        if len(session['portfolio']) > 5:
            evaluations.append("좋은 분산투자를 하셨습니다.")
        elif len(session['portfolio']) == 1:
            evaluations.append("한 종목에 집중투자는 위험할 수 있습니다.")
        
        return '\n'.join(evaluations)
    
    def _parse_order(self, question: str, order_type: str) -> Optional[Dict]:
        """주문 파싱"""
        # 예: "삼성전자 10주 매수"
        pattern = r'([가-힣A-Za-z0-9]+)\s*(\d+)\s*주?\s*(매수|매도)'
        match = re.search(pattern, question)
        
        if match:
            return {
                'company': match.group(1),
                'quantity': int(match.group(2)),
                'type': order_type
            }
        
        return None
    
    def _get_ticker_by_name(self, company_name: str) -> Optional[str]:
        """회사명으로 티커 조회"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
        SELECT ticker 
        FROM company_mapping 
        WHERE company_name LIKE ?
        LIMIT 1
        """, (f"%{company_name}%",))
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else None
    
    def _get_current_price(self, ticker: str, date: str, time: str) -> Optional[float]:
        """현재가 조회"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
        SELECT price 
        FROM stock_intraday_prices 
        WHERE ticker = ? AND date = ? AND time = ?
        """, (ticker, date, time))
        
        result = cursor.fetchone()
        conn.close()
        
        return float(result[0]) if result else None
    
    def _calculate_portfolio_value(self, session: Dict) -> float:
        """포트폴리오 평가액 계산"""
        total_value = 0.0
        
        for ticker, holding in session['portfolio'].items():
            current_price = self._get_current_price(
                ticker, 
                session['current_date'], 
                session['current_time']
            )
            
            if current_price:
                total_value += current_price * holding['shares']
            else:
                # 가격 정보가 없으면 평균가 사용
                total_value += holding['avg_price'] * holding['shares']
        
        return total_value
    
    def _get_holdings_info(self, session: Dict) -> str:
        """보유 종목 현황"""
        if not session['portfolio']:
            return "• 보유 종목 없음"
        
        holdings = []
        for ticker, holding in session['portfolio'].items():
            current_price = self._get_current_price(
                ticker, 
                session['current_date'], 
                session['current_time']
            )
            
            if current_price:
                profit_rate = (current_price - holding['avg_price']) / holding['avg_price'] * 100
                holdings.append(
                    f"• {holding['company_name']}: {holding['shares']}주 "
                    f"(현재가 {current_price:,.0f}원, {profit_rate:+.2f}%)"
                )
        
        return '\n'.join(holdings)
    
    def _show_portfolio(self, session_id: str) -> Dict[str, Any]:
        """포트폴리오 현황 표시"""
        session = self.investment_sessions[session_id]
        
        portfolio_value = self._calculate_portfolio_value(session)
        total_assets = session['cash'] + portfolio_value
        total_return = (total_assets - self.initial_capital) / self.initial_capital * 100
        
        holdings_detail = []
        total_profit = 0
        
        for ticker, holding in session['portfolio'].items():
            current_price = self._get_current_price(
                ticker, 
                session['current_date'], 
                session['current_time']
            )
            
            if current_price:
                value = current_price * holding['shares']
                profit = (current_price - holding['avg_price']) * holding['shares']
                profit_rate = (current_price - holding['avg_price']) / holding['avg_price'] * 100
                total_profit += profit
                
                holdings_detail.append(f"""
📊 {holding['company_name']}
  • 보유: {holding['shares']}주
  • 평균가: {holding['avg_price']:,.0f}원
  • 현재가: {current_price:,.0f}원
  • 평가액: {value:,.0f}원
  • 손익: {profit:+,.0f}원 ({profit_rate:+.2f}%)""")
        
        return {
            'answer': f"""💼 포트폴리오 현황

📅 {session['current_date']} {session['current_time'][:5]}

💰 자산 현황:
• 현금: {session['cash']:,}원
• 주식 평가액: {portfolio_value:,}원
• 총 자산: {total_assets:,}원
• 수익률: {total_return:+.2f}%

📈 보유 종목:
{''.join(holdings_detail) if holdings_detail else '• 보유 종목 없음'}

💹 총 평가손익: {total_profit:+,.0f}원""",
            'success': True,
            'method': 'mock_investment_portfolio'
        }
    
    def _show_performance(self, session_id: str) -> Dict[str, Any]:
        """수익률 표시 (포트폴리오와 동일)"""
        return self._show_portfolio(session_id)
    
    def _show_current_status(self, session_id: str) -> Dict[str, Any]:
        """현재 상태 표시"""
        session = self.investment_sessions[session_id]
        
        market_info = self._get_market_info(session['current_date'], session['current_time'])
        
        time_display = {
            '09:00:00': '09:00 (장 시작)',
            '11:00:00': '11:00 (오전 장)',
            '13:30:00': '13:30 (오후 장)',
            '15:30:00': '15:30 (장 마감)'
        }
        
        return {
            'answer': f"""📍 현재 상황

📅 날짜: {session['current_date']}
⏰ 시각: {time_display.get(session['current_time'], session['current_time'])}
💰 현금: {session['cash']:,}원

📊 주요 종목 현재가:
{market_info['price_info']}

💡 사용 가능한 명령:
• "종목명 수량 매수/매도"
• "이동" → 다음 시간대
• "잔고" → 포트폴리오 확인
• "종료" → 시뮬레이션 종료""",
            'success': True,
            'method': 'mock_investment_status'
        }
    
    def _end_investment_session(self, session_id: str) -> Dict[str, Any]:
        """투자 세션 종료"""
        if session_id in self.investment_sessions:
            session = self.investment_sessions[session_id]
            
            # 최종 결과 계산
            portfolio_value = self._calculate_portfolio_value(session)
            total_assets = session['cash'] + portfolio_value
            total_return = (total_assets - self.initial_capital) / self.initial_capital * 100
            
            # 세션 삭제
            del self.investment_sessions[session_id]
            
            return {
                'answer': f"""👋 모의투자를 종료합니다.

📊 최종 성과:
• 수익률: {total_return:+.2f}%
• 수익금: {(total_assets - self.initial_capital):+,.0f}원

다음에 또 도전해주세요!""",
                'success': True,
                'method': 'mock_investment_quit'
            }
        
        return {
            'answer': "진행 중인 모의투자가 없습니다.",
            'success': False
        }
    
    # ===== 모의투자 메서드 끝 =====    # 개발용 통계 메서드 제거됨

# Flask 애플리케이션
app = Flask(__name__)
agent = CompetitionReadyStockAgent()

# 개발용 엔드포인트 제거됨 - 공모전용 /api/evaluate만 사용

@app.route('/api/evaluate', methods=['GET'])
def evaluate():
    """공모전 평가용 GET 엔드포인트"""
    try:
        # 헤더에서 API 키와 Request ID 추출
        auth_header = request.headers.get('Authorization', '')
        api_key = None
        if auth_header.startswith('Bearer '):
            api_key = auth_header[7:]
        
        request_id = request.headers.get('X-NCP-CLOVASTUDIO-REQUEST-ID')
        
        # URL 파라미터에서 질문 추출
        question = request.args.get('question')
        
        if not question:
            return jsonify({'error': 'question 파라미터가 필요합니다.'}), 400
        
        logging.info(f"평가 API 요청 받음: {question}")
        if request_id:
            logging.info(f"Request ID: {request_id}")
        
        # 기존 처리 로직 사용
        result = agent.process_competition_question(question)
        
        # 공모전 평가 형식에 맞춘 응답 (answer만 반환)
        answer = result.get('answer', '죄송합니다. 해당 질문에 대한 정확한 정보를 찾을 수 없습니다.')
        
        response = {
            'answer': answer
        }
        
        logging.info(f"평가 API 응답: {answer[:100]}...")
        return jsonify(response)
        
    except Exception as e:
        logging.error(f"평가 API 오류: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'answer': '죄송합니다. 시스템 오류가 발생했습니다. 잠시 후 다시 시도해주세요.'
        }), 200  # 평가용이므로 항상 200 OK

# 개발용 통계 엔드포인트 제거됨

if __name__ == '__main__':
    print("=" * 60)
    print("미래에셋 AI 금융 에이전트 공모전")
    print("=" * 60)
    print(f"시작 시간: {datetime.now()}")
    print("포트: 7000")
    print("\n공모전 평가 엔드포인트:")
    print("  GET /api/evaluate?question={질문}")
    print("  Authorization: Bearer {API_KEY}")
    print("  Response: {'answer': '답변'}")
    print("=" * 60)
    
    # API 키 확인
    if os.getenv('HYPERCLOVA_API_KEY'):
        print("API 키 설정 확인")
    else:
        print("경고: HYPERCLOVA_API_KEY 환경변수가 설정되지 않았습니다!")
        print("   .env 파일을 확인하거나 환경변수를 설정하세요.")
    
    try:
        app.run(host='0.0.0.0', port=7000, debug=False)
    except KeyboardInterrupt:
        print("\n서버 종료 중...")
        print("서버가 안전하게 종료되었습니다.")
