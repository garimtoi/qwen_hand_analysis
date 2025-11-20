"""
Firestore 테스트를 위한 환경 설정 체크 스크립트

Usage:
    python scripts/check_firestore_setup.py
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load .env
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)


def check_env_vars():
    """환경변수 체크"""
    print("\n[1/4] Checking environment variables...")

    required_vars = {
        'GCP_PROJECT_ID': 'GCP 프로젝트 ID',
        'GOOGLE_APPLICATION_CREDENTIALS': 'GCP 서비스 계정 JSON 파일 경로',
    }

    missing_vars = []
    for var_name, description in required_vars.items():
        value = os.getenv(var_name)
        if value:
            # GOOGLE_APPLICATION_CREDENTIALS는 경로만 표시
            if var_name == 'GOOGLE_APPLICATION_CREDENTIALS':
                display_value = value
            else:
                display_value = value
            print(f"      [OK] {var_name}: {display_value}")
        else:
            print(f"      [X] {var_name}: NOT SET ({description})")
            missing_vars.append(var_name)

    if missing_vars:
        print(f"\n      [ERROR] Missing required environment variables:")
        for var in missing_vars:
            print(f"        - {var}")
        return False

    return True


def check_credentials_file():
    """인증 파일 존재 확인"""
    print("\n[2/4] Checking credentials file...")

    creds_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    if not creds_path:
        print("      [SKIP] GOOGLE_APPLICATION_CREDENTIALS not set")
        print("      Note: You can also use 'gcloud auth application-default login'")
        return True

    creds_file = Path(creds_path)
    if not creds_file.exists():
        print(f"      [X] Credentials file not found: {creds_path}")
        return False

    print(f"      [OK] Credentials file exists: {creds_path}")
    return True


def check_packages():
    """필수 패키지 설치 확인"""
    print("\n[3/4] Checking required packages...")

    required_packages = [
        ('google.cloud.firestore', 'google-cloud-firestore'),
        ('google.cloud.aiplatform', 'google-cloud-aiplatform'),
        ('google.cloud.storage', 'google-cloud-storage'),
    ]

    missing_packages = []
    for module_name, package_name in required_packages:
        try:
            __import__(module_name)
            print(f"      [OK] {package_name}")
        except ImportError:
            print(f"      [X] {package_name}: NOT INSTALLED")
            missing_packages.append(package_name)

    if missing_packages:
        print(f"\n      [ERROR] Missing required packages:")
        for pkg in missing_packages:
            print(f"        - {pkg}")
        print("\n      Install with:")
        print("        pip install -r requirements.txt")
        return False

    return True


def check_firestore_connection():
    """Firestore 연결 테스트"""
    print("\n[4/4] Testing Firestore connection...")

    try:
        from google.cloud import firestore

        project_id = os.getenv('GCP_PROJECT_ID')
        db = firestore.Client(project=project_id)

        # 간단한 쿼리로 연결 테스트
        # (실제 문서를 생성하지 않고, collections만 확인)
        collections = list(db.collections(max_count=1))

        print(f"      [OK] Firestore connection successful")
        print(f"      Project: {project_id}")
        return True

    except Exception as e:
        print(f"      [X] Firestore connection failed: {e}")
        print("\n      Possible solutions:")
        print("        1. Check GCP_PROJECT_ID is correct")
        print("        2. Check GOOGLE_APPLICATION_CREDENTIALS path")
        print("        3. Run: gcloud auth application-default login")
        print("        4. Ensure Firestore API is enabled in GCP Console")
        return False


def main():
    """메인 함수"""
    print("\n" + "="*70)
    print("  Firestore Setup Check")
    print("="*70)

    # 각 체크 실행
    checks = [
        check_env_vars(),
        check_credentials_file(),
        check_packages(),
        check_firestore_connection()
    ]

    # 결과 요약
    print("\n" + "="*70)
    if all(checks):
        print("  [SUCCESS] All checks passed!")
        print("="*70)
        print("\nYou can now run:")
        print("  python scripts/test_firestore_from_jsonl.py output/wsop_complete_day1_table1")
        print()
        return 0
    else:
        print("  [FAILED] Some checks failed")
        print("="*70)
        print("\nPlease fix the issues above before running Firestore tests.")
        print()
        return 1


if __name__ == "__main__":
    exit(main())
