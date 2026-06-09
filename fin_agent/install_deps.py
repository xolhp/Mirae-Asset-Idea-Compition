#!/usr/bin/env python3
"""
의존성 패키지 설치 스크립트
누락된 패키지만 선별적으로 설치
"""
import subprocess
import sys
import importlib

# 필수 패키지 목록 (핵심만)
CORE_PACKAGES = [
    'fastapi',
    'uvicorn', 
    'requests',
    'yfinance',
    'pandas',
    'numpy'
]

# 선택적 패키지 (없어도 실행 가능)
OPTIONAL_PACKAGES = [
    'structlog',
    'pydantic',
    'aioredis',
    'pytest'
]

def check_package(package_name):
    """패키지 설치 여부 확인"""
    try:
        importlib.import_module(package_name)
        return True
    except ImportError:
        return False

def install_package(package_name):
    """패키지 설치"""
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', package_name])
        return True
    except subprocess.CalledProcessError:
        return False

def main():
    print("🔧 FinAgent 의존성 패키지 설치")
    print("=" * 40)
    
    # 핵심 패키지 설치
    print("\n📦 핵심 패키지 확인 및 설치:")
    for package in CORE_PACKAGES:
        if check_package(package):
            print(f"✅ {package} - 이미 설치됨")
        else:
            print(f"📦 {package} - 설치 중...")
            if install_package(package):
                print(f"✅ {package} - 설치 완료")
            else:
                print(f"❌ {package} - 설치 실패")
    
    # 선택적 패키지 설치
    print("\n🎯 선택적 패키지 확인:")
    for package in OPTIONAL_PACKAGES:
        if check_package(package):
            print(f"✅ {package} - 설치됨")
        else:
            print(f"⚠️ {package} - 미설치 (선택사항)")
    
    print("\n🎉 의존성 설치 완료!")
    print("\n다음 단계:")
    print("1. python test_local.py  # 로컬 테스트")
    print("2. python run_basic.py   # 기본 서버 실행")

if __name__ == "__main__":
    main()