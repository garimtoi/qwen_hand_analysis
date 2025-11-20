"""
Firestore 기존 스키마 데이터 삭제 스크립트

[!]  WARNING: This will DELETE ALL existing Firestore data!
[!]  Run backup_firestore_legacy.py FIRST!

PHH 표준 스키마로 마이그레이션하기 위해 기존 컬렉션을 삭제합니다.
"""

import os
import sys
from pathlib import Path
from typing import List

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(project_root / '.env')

from google.cloud import firestore


def delete_collection(db: firestore.Client, collection_name: str, batch_size: int = 100) -> int:
    """
    컬렉션 전체 삭제 (subcollections 포함)

    Args:
        db: Firestore 클라이언트
        collection_name: 삭제할 컬렉션 이름
        batch_size: 배치 크기 (Firestore limit: 500)

    Returns:
        삭제된 문서 개수
    """
    print(f"\n[Delete] Collection: {collection_name}")

    collection_ref = db.collection(collection_name)
    deleted_count = 0

    while True:
        # 배치로 문서 가져오기
        docs = collection_ref.limit(batch_size).stream()
        deleted_batch = 0

        batch = db.batch()

        for doc in docs:
            # Subcollections 삭제 (hands의 players, actions)
            if collection_name == 'hands':
                for subcol_name in ['players', 'actions']:
                    try:
                        subcol_ref = doc.reference.collection(subcol_name)
                        subdocs = subcol_ref.stream()

                        for subdoc in subdocs:
                            batch.delete(subdoc.reference)
                            deleted_batch += 1

                    except Exception as e:
                        print(f"      Warning: Could not delete subcollection {subcol_name}: {e}")

            # 문서 삭제
            batch.delete(doc.reference)
            deleted_batch += 1

        if deleted_batch == 0:
            break

        # 배치 커밋
        batch.commit()
        deleted_count += deleted_batch

        print(f"      Progress: {deleted_count} documents deleted...")

        if deleted_batch < batch_size:
            break

    print(f"      [OK] Deleted {deleted_count} documents from {collection_name}")
    return deleted_count


def verify_backup_exists() -> bool:
    """백업 파일 존재 여부 확인"""
    backups_dir = Path("backups")

    if not backups_dir.exists():
        print("\n[X] Error: No backups directory found!")
        print("   Run backup_firestore_legacy.py FIRST!")
        return False

    # 최근 백업 찾기
    backup_folders = sorted(backups_dir.glob("firestore_legacy_*"), reverse=True)

    if not backup_folders:
        print("\n[X] Error: No backup found!")
        print("   Run backup_firestore_legacy.py FIRST!")
        return False

    latest_backup = backup_folders[0]
    print(f"\n[OK] Latest backup found: {latest_backup}")

    # 백업 파일 확인
    required_files = ['videos.json', 'hands.json', '_metadata.json']
    missing_files = []

    for filename in required_files:
        if not (latest_backup / filename).exists():
            missing_files.append(filename)

    if missing_files:
        print(f"\n[!]  Warning: Backup incomplete (missing: {missing_files})")
        print("   Recommend running backup again for safety.")
        return False

    print("[OK] Backup verified successfully")
    return True


def main():
    """메인 삭제 프로세스"""
    print("=" * 60)
    print("[!]  Firestore Legacy Schema Deletion")
    print("=" * 60)
    print()

    # 1. 백업 확인
    print("[1/4] Verifying backup exists...")
    if not verify_backup_exists():
        print("\n[X] Deletion cancelled - backup not found or incomplete")
        return

    # 2. 최종 확인
    print("\n[2/4] Final confirmation...")
    print()
    print("[!]  [!]  [!]  DANGER ZONE [!]  [!]  [!]")
    print()
    print("This will PERMANENTLY DELETE:")
    print("  - videos collection")
    print("  - hands collection (+ players, actions subcollections)")
    print()
    print("After deletion:")
    print("  - All existing data will be gone")
    print("  - Only PHH standard schema will remain (hands_phh)")
    print()

    response = input("Type 'DELETE' (in capital letters) to confirm: ").strip()

    if response != 'DELETE':
        print("\n[X] Deletion cancelled (confirmation did not match)")
        return

    # 3. Firestore 클라이언트 초기화
    print("\n[3/4] Initializing Firestore client...")
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        print("      [X] Error: GCP_PROJECT_ID not set")
        return

    db = firestore.Client(project=project_id)
    print(f"      [OK] Firestore client initialized (project: {project_id})")

    # 4. 컬렉션 삭제
    print("\n[4/4] Deleting legacy collections...")
    collections_to_delete = ['hands', 'videos']  # hands 먼저 (subcollections 포함)
    total_deleted = 0

    for collection_name in collections_to_delete:
        try:
            count = delete_collection(db, collection_name)
            total_deleted += count
        except Exception as e:
            print(f"      [X] Error deleting {collection_name}: {e}")

    # 5. 완료 메시지
    print("\n" + "=" * 60)
    print("[OK] Legacy schema deletion completed!")
    print("=" * 60)
    print(f"\nTotal documents deleted: {total_deleted}")
    print()
    print("Next steps:")
    print("  1. [OK] Legacy schema deleted (v2.0)")
    print("  2. [...] Implement PHH-only code")
    print("  3. [...] Update API endpoints")
    print("  4. [...] Run PHH format tests")
    print()
    print("Note:")
    print("  - hands_phh collection remains intact (PHH standard)")
    print("  - Backup is in backups/ directory")
    print()


if __name__ == "__main__":
    # 경고 메시지
    print("\n" + "=" * 60)
    print("[!]  WARNING: DESTRUCTIVE OPERATION")
    print("=" * 60)
    print()
    print("This script will DELETE ALL existing Firestore data!")
    print()
    print("Prerequisites:")
    print("  1. [OK] Backup completed (backup_firestore_legacy.py)")
    print("  2. [...] Backup files verified")
    print("  3. [...] Team notified about migration")
    print()

    response = input("Have you completed backup? (yes/no): ").strip().lower()

    if response == 'yes':
        main()
    else:
        print("\n[X] Deletion cancelled.")
        print("   Complete backup first: python scripts/backup_firestore_legacy.py")
