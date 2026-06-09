#!/usr/bin/env python3
"""
기본 FinAgent 실행 스크립트
Enhanced 기능 없이 안전하게 시작
"""
import uvicorn
import os
import sys

# 현재 디렉토리를 Python 경로에 추가
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    print("🚀 Starting Basic FinAgent...")
    print("Enhanced 기능 없이 안전 모드로 실행됩니다.")
    print("접속 주소: http://localhost:8000")
    print("종료: Ctrl+C")
    print("-" * 50)
    
    try:
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8000,
            reload=False,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 서버를 종료합니다.")
    except Exception as e:
        print(f"❌ 실행 중 오류: {e}")
        print("문제 해결:")
        print("1. 의존성 설치: pip install -r requirements.txt")
        print("2. 환경변수 확인: echo $CLOVA_STUDIO_API_KEY")
        print("3. 포트 확인: 8000번 포트가 사용 중인지 확인")