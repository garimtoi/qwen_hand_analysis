# Firestore 권한 설정 가이드

Firestore 업로드 테스트 중 `403 Missing or insufficient permissions` 에러가 발생했습니다.

## 문제 원인

GCP 서비스 계정에 Firestore 데이터베이스 쓰기 권한이 없습니다.

## 해결 방법

### 1단계: 현재 서비스 계정 확인

```bash
# .env 파일에서 프로젝트 ID 확인
cat .env | grep GCP_PROJECT_ID
# 출력: GCP_PROJECT_ID=gg-poker-prod
```

### 2단계: GCP IAM 콘솔로 이동

1. GCP 콘솔 접속: https://console.cloud.google.com/iam-admin/iam?project=gg-poker-prod
2. 현재 사용 중인 서비스 계정 찾기 (보통 `*@gg-poker-prod.iam.gserviceaccount.com` 형식)

### 3단계: Firestore 역할 추가

다음 역할 중 **하나**를 추가하세요:

#### 옵션 1: Cloud Datastore User (권장)
- **역할**: `roles/datastore.user`
- **권한**: Firestore 읽기/쓰기 가능
- **추천 이유**: 필요한 최소 권한만 부여

#### 옵션 2: Firestore Service Agent
- **역할**: `roles/firestore.serviceAgent`
- **권한**: Firestore 전체 관리
- **주의**: 더 많은 권한이 부여됨

### 4단계: 역할 추가 방법

1. IAM 페이지에서 서비스 계정 찾기
2. 우측 **연필 아이콘** (수정) 클릭
3. **역할 추가** 클릭
4. 검색창에 "Cloud Datastore User" 입력
5. 역할 선택 후 **저장**

### 5단계: 테스트

```bash
# 권한 추가 후 다시 테스트
python scripts/test_firestore_upload.py
```

## 대체 방법: Firebase Admin SDK 사용

현재 `google-cloud-firestore` 패키지를 사용 중입니다.
권한 문제가 계속되면 `firebase-admin` SDK로 전환할 수 있습니다:

```python
# backend/storage/firestore_writer.py 수정 필요
import firebase_admin
from firebase_admin import credentials, firestore

cred = credentials.Certificate("config/gcp-service-account.json")
firebase_admin.initialize_app(cred)
db = firestore.client()
```

## 확인사항

- [ ] GCP 프로젝트 ID가 올바른지 확인 (`gg-poker-prod`)
- [ ] 서비스 계정 JSON 파일이 `config/gcp-service-account.json`에 있는지 확인
- [ ] `GOOGLE_APPLICATION_CREDENTIALS` 환경 변수가 설정되어 있는지 확인
- [ ] Firestore 데이터베이스가 활성화되어 있는지 확인

## 참고 링크

- [Firestore IAM 역할](https://cloud.google.com/firestore/docs/security/iam)
- [서비스 계정 키 생성](https://cloud.google.com/iam/docs/creating-managing-service-account-keys)
