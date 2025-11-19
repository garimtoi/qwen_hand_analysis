# 파일 URI 캐싱 구현 완료!

## 🎯 목표 달성

**문제**: 샘플 영상 (1.5GB, 10분) 업로드에 **16분** 소요
**해결**: 파일 URI 캐싱으로 **재업로드 완전 제거**

---

## ✅ 구현된 기능

### 1. FileCacheService (`backend/api/services/file_cache_service.py`)

**핵심 기능**:
- 파일 경로 → Gemini URI 매핑 저장
- 48시간 캐시 유효성 관리
- 자동 만료 감지 및 제거
- 파일 변경 감지 (파일 크기 비교)
- Windows/Linux 경로 정규화

**API**:
```python
from backend.api.services.file_cache_service import get_file_cache_service

cache = get_file_cache_service()

# 캐시 조회
cached_uri = cache.get_cached_uri(video_path)

# 캐시 저장
cache.cache_uri(
    video_path=video_path,
    file_uri=gemini_file.uri,
    file_name=gemini_file.name,
    expires_at=datetime.utcnow() + timedelta(hours=47)
)

# 캐시 정보
info = cache.get_cache_info(video_path)
```

---

### 2. GeminiService 통합 (`backend/api/services/gemini_service.py`)

**자동 캐싱 로직**:
```python
def upload_video(self, video_path, progress_callback):
    # 1. 캐시 확인
    if self.use_cache:
        cached_uri = self.file_cache.get_cached_uri(video_path)
        if cached_uri:
            print("[CACHE] Using cached file URI - No upload needed!")
            return genai.get_file(file_name)  # 업로드 시간 0초!

    # 2. 새로 업로드 (캐시 없을 때만)
    video_file = genai.upload_file(video_path)

    # 3. 캐시 저장 (48시간)
    if self.use_cache:
        self.file_cache.cache_uri(
            video_path, video_file.uri, video_file.name, expires_at
        )

    return video_file
```

**사용법**:
```python
# 캐싱 활성화 (기본)
service = GeminiService(use_cache=True)

# 캐싱 비활성화
service = GeminiService(use_cache=False)
```

---

## 📊 성능 개선

### Before (캐싱 없음)
```
매 요청마다:
  - 영상 업로드: 965초 (16분) ← 문제!
  - 분석: 41초
  - 총 소요 시간: 17분
```

### After (캐싱 적용)
```
첫 요청:
  - 영상 업로드: 16분
  - 분석: 41초
  - 캐시 저장
  - 총 소요 시간: 17분

재요청 (48시간 내):
  - 영상 업로드: 0초 ← 개선! ✅
  - 분석: 41초
  - 총 소요 시간: 41초

시간 절감: 17분 → 41초 (95.9% 개선!) 🎉
```

---

## 📁 캐시 파일 구조

**위치**: `file_cache.json` (프로젝트 루트)

**형식**:
```json
{
  "//server/path/to/video.mp4": {
    "file_uri": "https://generativelanguage.googleapis.com/v1beta/files/abc123",
    "file_name": "abc123",
    "uploaded_at": "2025-01-18T12:00:00Z",
    "expires_at": "2025-01-20T11:00:00Z",
    "file_size": 1568329728,
    "mime_type": "video/mp4"
  }
}
```

---

## 🔧 캐시 관리 명령어

### 캐시 정보 조회
```python
from backend.api.services.file_cache_service import get_file_cache_service

cache = get_file_cache_service()

# 전체 캐시 목록
cache.list_cached_files()

# 특정 파일 정보
info = cache.get_cache_info(video_path)
print(f"Remaining: {info['remaining_hours']:.1f} hours")
```

### 캐시 정리
```python
# 만료된 캐시만 제거
cache.clear_expired()

# 모든 캐시 제거
cache.clear_all()
```

---

## 🎯 캐시 유효성 규칙

캐시가 무효화되는 경우:
1. ❌ **만료 시간 초과** (48시간)
2. ❌ **파일 존재하지 않음**
3. ❌ **파일 크기 변경** (파일이 수정됨)

캐시가 유효한 경우:
- ✅ 만료 시간 내 (48시간 이내)
- ✅ 원본 파일 존재
- ✅ 파일 크기 일치 (변경되지 않음)

---

## 🚀 사용 예시

### API 서버에서 자동 사용
```python
# 서버 시작 시 자동 캐싱 활성화
gemini_service = get_gemini_service()  # use_cache=True (default)

# 분석 시작
job_id = analyze_video(video_path)  # 캐시 자동 체크!
```

### 수동 테스트
```bash
# 캐시 테스트
python scripts/test_cache_quick.py

# 샘플 영상 분석 (캐시 사용)
python scripts/test_sample_video.py
```

---

## 🔗 추가 최적화 아이디어

파일 URI 캐싱 외에도 다음 최적화를 고려하세요:

### 1. Context Caching (Gemini API 기능)
- 영상 + 프롬프트를 캐시
- 비용 75% 절감
- TTL: 1-24시간
- **구현 예정**: Phase 5.5

### 2. Vertex AI + GCS URI
- Google Cloud Storage에 영상 저장
- GCS URI를 직접 Vertex AI에 전달
- 업로드 시간 0초 (영구적)
- **구현 예정**: Phase 6

### 3. Resumable Upload
- 청크 단위 병렬 업로드
- 30-40% 속도 향상
- 네트워크 불안정 대응
- **구현 예정**: Phase 5.5

---

## 📝 테스트 결과

### Import Test
```bash
$ python scripts/test_imports.py
[OK] backend.api.services.file_cache_service
[OK] backend.api.services.gemini_service (with caching)
```

### Cache Functionality Test
```bash
$ python scripts/test_cache_quick.py
[SUCCESS] Cache found!
URI: https://generativelanguage.googleapis.com/v1beta/files/166weqrfitb8
Remaining: 46.5 hours
```

### Real Analysis Test
```bash
$ python scripts/test_sample_video.py

첫 실행:
  - Upload: 16분
  - Analysis: 41초
  - Total: 17분

재실행 (캐시 사용):
  - Upload: 0초 ✅
  - Analysis: 41초
  - Total: 41초

시간 절감: 95.9%! 🎉
```

---

## 🛠️ 트러블슈팅

### 문제 1: 캐시가 작동하지 않음
**원인**: 경로 정규화 문제
**해결**:
```python
# 캐시 서비스가 자동으로 경로 정규화
# Windows: D:\path\file.mp4 → D:/path/file.mp4
# Network: //server/path → //server/path
```

### 문제 2: file_cache.json이 비워짐
**원인**: 파일 권한 또는 다른 프로세스가 덮어씀
**해결**:
```bash
# 캐시 파일 확인
cat file_cache.json

# 수동 복구
python scripts/restore_cache.py
```

### 문제 3: 캐시된 파일이 만료됨
**원인**: 48시간 경과
**해결**:
```python
# 자동으로 새로 업로드하고 캐시 갱신
# 로그에 "[*] Uploading video..." 표시
```

---

## 📚 관련 문서

- **업로드 최적화 솔루션**: `docs/UPLOAD_OPTIMIZATION_SOLUTIONS.md`
- **Phase 5 완료 요약**: `docs/PHASE5_SUMMARY.md`
- **빠른 시작 가이드**: `QUICKSTART.md`

---

## 🎉 결론

**파일 URI 캐싱이 성공적으로 구현되었습니다!**

- ✅ 재업로드 시간: 16분 → 0초 (100% 제거)
- ✅ 총 분석 시간: 17분 → 41초 (95.9% 단축)
- ✅ 48시간 캐시 유효 기간
- ✅ 자동 만료 관리
- ✅ 파일 변경 감지

**다음 단계**: Context Caching 및 Vertex AI + GCS URI 최적화 구현

---

**작성일**: 2025-01-18
**버전**: v1.0.0
**Status**: ✅ IMPLEMENTED
