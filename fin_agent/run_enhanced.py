#!/usr/bin/env python3
"""
Enhanced FinAgent 실행 스크립트  
모든 성능 최적화 기능 포함
"""
import uvicorn
import os
import sys
import asyncio

# 현재 디렉토리를 Python 경로에 추가
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def check_dependencies():
    """의존성 패키지 확인"""
    required_packages = [
        'fastapi', 'uvicorn', 'pydantic', 'requests', 
        'yfinance', 'pandas', 'numpy', 'structlog'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"❌ 누락된 패키지: {', '.join(missing)}")
        print("해결방법: pip install -r requirements.txt")
        return False
    
    print("✅ 모든 의존성 패키지가 설치되어 있습니다.")
    return True

def check_environment():
    """환경변수 확인"""
    api_key = os.getenv("CLOVA_STUDIO_API_KEY")
    
    if api_key:
        print(f"✅ CLOVA API 키 확인: {api_key[:10]}...")
        return True
    else:
        print("⚠️ CLOVA_STUDIO_API_KEY 환경변수가 설정되지 않았습니다.")
        print("시뮬레이션 모드로 실행됩니다.")
        return False

if __name__ == "__main__":
    print("🚀 Starting Enhanced FinAgent...")
    print("=" * 60)
    
    # 사전 체크
    if not check_dependencies():
        sys.exit(1)
    
    has_api_key = check_environment()
    
    print("\n🎯 Enhanced 기능:")
    print("• 5단계 성능 모드 (ultra_fast ~ comprehensive)")  
    print("• 예측적 캐싱 시스템")
    print("• 배치 처리 최적화")
    print("• 고도화된 프롬프트 엔지니어링")
    print("• 실시간 성능 모니터링")
    
    print(f"\n🌐 접속 주소:")
    print(f"• 메인 API: http://localhost:8000/agent")
    print(f"• 헬스체크: http://localhost:8000/health")
    print(f"• 성능 메트릭: http://localhost:8000/performance")
    print(f"• API 문서: http://localhost:8000/docs")
    
    print(f"\n⌨️ 종료: Ctrl+C")
    print("-" * 60)
    
    try:
        uvicorn.run(
            "app.main_enhanced:app",
            host="0.0.0.0", 
            port=8000,
            reload=False,
            log_level="info",
            access_log=True
        )
    except KeyboardInterrupt:
        print("\n👋 Enhanced FinAgent를 종료합니다.")
    except ImportError as e:
        print(f"\n❌ 모듈 임포트 오류: {e}")
        print("기본 모드로 실행을 시도합니다...")
        try:
            uvicorn.run("app.main:app", host="0.0.0.0", port=8000)
        except Exception as fallback_error:
            print(f"❌ 기본 모드 실행도 실패: {fallback_error}")
    except Exception as e:
        print(f"\n❌ 실행 중 오류: {e}")
        print("\n🔧 문제 해결 가이드:")
        print("1. 의존성 재설치: pip install -r requirements.txt")
        print("2. Python 경로 확인: python --version")
        print("3. 포트 사용 확인: netstat -an | grep 8000")
        print("4. 권한 확인: sudo 권한으로 실행 시도")