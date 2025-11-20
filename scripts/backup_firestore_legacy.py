"""
Firestore 기존 스키마 데이터 백업 스크립트

PHH 표준으로 마이그레이션하기 전에 기존 데이터를 백업합니다.
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(project_root / '.env')

from google.cloud import firestore


def backup_collection(db: firestore.Client, collection_name: str, output_dir: Path) -> int:
    """
    컬렉션 전체를 JSON 파일로 백업

    Args:
        db: Firestore 클라이언트
        collection_name: 백업할 컬렉션 이름
        output_dir: 출력 디렉토리

    Returns:
        백업된 문서 개수
    """
    print(f"\n[Backup] Collection: {collection_name}")

    collection_ref = db.collection(collection_name)
    docs = collection_ref.stream()

    backup_data = []
    count = 0

    for doc in docs:
        doc_data = doc.to_dict()
        doc_data['_doc_id'] = doc.id  # Document ID 저장

        # Subcollections 백업
        subcollections = {}
        for subcollection_name in ['players', 'actions']:
            try:
                subcol_ref = doc.reference.collection(subcollection_name)
                subcol_docs = subcol_ref.stream()
                subcol_data = []

                for subdoc in subcol_docs:
                    subdoc_data = subdoc.to_dict()
                    subdoc_data['_doc_id'] = subdoc.id
                    subcol_data.append(subdoc_data)

                if subcol_data:
                    subcollections[subcollection_name] = subcol_data

            except Exception as e:
                print(f"      Warning: Could not backup subcollection {subcollection_name}: {e}")

        if subcollections:
            doc_data['_subcollections'] = subcollections

        backup_data.append(doc_data)
        count += 1

        if count % 10 == 0:
            print(f"      Progress: {count} documents backed up...")

    # JSON 파일로 저장
    output_file = output_dir / f"{collection_name}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(backup_data, f, indent=2, default=str, ensure_ascii=False)

    print(f"      [OK] Backed up {count} documents to {output_file}")
    return count


def main():
    """메인 백업 프로세스"""
    print("=" * 60)
    print("Firestore Legacy Schema Backup")
    print("=" * 60)
    print()

    # 1. Firestore 클라이언트 초기화
    print("[1/4] Initializing Firestore client...")
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        print("      [X] Error: GCP_PROJECT_ID not set")
        return

    db = firestore.Client(project=project_id)
    print(f"      [OK] Firestore client initialized (project: {project_id})")

    # 2. 백업 디렉토리 생성
    print("\n[2/4] Creating backup directory...")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = Path("backups") / f"firestore_legacy_{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    print(f"      [OK] Backup directory created: {backup_dir}")

    # 3. 각 컬렉션 백업
    print("\n[3/4] Backing up collections...")
    collections_to_backup = ['videos', 'hands', 'players', 'actions']
    total_docs = 0

    for collection_name in collections_to_backup:
        try:
            count = backup_collection(db, collection_name, backup_dir)
            total_docs += count
        except Exception as e:
            print(f"      [X] Error backing up {collection_name}: {e}")

    # 4. 메타데이터 저장
    print("\n[4/4] Saving backup metadata...")
    metadata = {
        'backup_timestamp': timestamp,
        'project_id': project_id,
        'collections': collections_to_backup,
        'total_documents': total_docs,
        'backup_dir': str(backup_dir),
        'schema_version': 'v2.0 (legacy)',
        'next_schema_version': 'v3.0-phh (PokerKit PHH standard)'
    }

    metadata_file = backup_dir / '_metadata.json'
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    print(f"      [OK] Metadata saved to {metadata_file}")

    # 5. 완료 메시지
    print("\n" + "=" * 60)
    print("[OK] Backup completed successfully!")
    print("=" * 60)
    print(f"\nBackup location: {backup_dir}")
    print(f"Total documents: {total_docs}")
    print(f"Backup time: {timestamp}")
    print()
    print("[!] IMPORTANT:")
    print("   - Review backup files before proceeding with deletion")
    print("   - Backup is stored locally (not in cloud)")
    print("   - Next step: Run delete_firestore_legacy.py")
    print()


if __name__ == "__main__":
    # 사용자 확인
    print("\n[!] WARNING: This will backup all existing Firestore data")
    print("   before migrating to PHH standard schema.")
    print()

    response = input("Do you want to proceed with backup? (yes/no): ").strip().lower()

    if response == 'yes':
        main()
    else:
        print("\n[X] Backup cancelled.")
        print("   Run this script again when ready to backup data.")
