# 영상 업로드 최적화 솔루션

## 🚨 현재 문제

**샘플 영상 (1.5GB, 10분):**
- 업로드 시간: **965초 (16분)** ← 너무 느림!
- 분석 시간: 41초
- **총 소요 시간: 17분**

**원인:**
- 매번 Gemini API에 새로 업로드
- 이미 업로드된 파일 URI를 재사용하지 않음
- 2025년 5월부터 File API 업로드 속도 저하 이슈 (커뮤니티 보고)

---

## ✅ 해결 방법 (우선순위별)

### Solution 1: 파일 URI 캐싱 ⭐⭐⭐⭐⭐
**효과**: 재업로드 완전 제거 (16분 → 0초)

**원리:**
- Gemini File API에 업로드된 파일은 **48시간 동안 유지**
- 파일 URI를 로컬에 캐싱하면 재사용 가능
- 같은 영상을 24시간 내 여러 번 분석 시 즉시 실행

**구현:**
```python
# 캐시 구조
{
  "video_path": "//server/video.mp4",
  "file_uri": "https://generativelanguage.googleapis.com/v1beta/files/abc123",
  "uploaded_at": "2025-01-18T12:00:00Z",
  "expires_at": "2025-01-20T12:00:00Z",
  "file_size": 1573741824
}
```

**결과:**
- 첫 업로드: 16분 + 분석 41초 = **17분**
- 재사용 (48시간 내): 0초 + 분석 41초 = **41초** ✅

---

### Solution 2: Context Caching ⭐⭐⭐⭐
**효과**: 비용 75% 절감, 속도 향상

**원리:**
- Gemini 1.5 Flash의 Context Caching 기능
- 업로드된 영상 + 시스템 프롬프트를 캐시
- 캐시된 토큰은 일반 토큰 대비 **4배 저렴**
- TTL 설정 가능 (기본 1시간)

**구현:**
```python
# Create cache
cache = genai.caching.CachedContent.create(
    model='gemini-1.5-flash',
    display_name='poker_video_cache',
    system_instruction="You are a poker video analyzer...",
    contents=[video_file],
    ttl=datetime.timedelta(hours=1)
)

# Reuse cache
model = genai.GenerativeModel.from_cached_content(cache)
response = model.generate_content("Analyze hands...")
```

**요구사항:**
- 최소 토큰: 2,048 (Flash), 4,096 (Pro)
- TTL: 1-24시간 설정 가능

**결과:**
- 비용 75% 절감
- 토큰 재사용으로 응답 속도 향상

---

### Solution 3: Vertex AI + GCS URI ⭐⭐⭐⭐⭐
**효과**: 업로드 시간 완전 제거 (docs 참고)

**원리:**
- 영상을 Google Cloud Storage (GCS)에 업로드
- Vertex AI Gemini API에 **GCS URI를 직접 전달**
- Gemini API로 재업로드 불필요

**구현:**
```python
from google.cloud import storage
from vertexai.preview.generative_models import GenerativeModel

# 1. GCS 업로드 (한 번만)
bucket.blob('videos/poker.mp4').upload_from_filename('poker.mp4')
gcs_uri = "gs://my-bucket/videos/poker.mp4"

# 2. Vertex AI로 분석 (업로드 없음!)
model = GenerativeModel("gemini-1.5-flash")
response = model.generate_content([
    Part.from_uri(gcs_uri, mime_type="video/mp4"),
    "Analyze this poker video..."
])
```

**장점:**
- GCS 업로드: 1회만 (영구 보관)
- 분석 시: 업로드 시간 0초 (URI만 전달)
- 파일 크기 제한 없음 (2GB 제한 없음)

**단점:**
- GCP 프로젝트 필요
- GCS 스토리지 비용 발생 (매우 저렴)

---

### Solution 4: Resumable Upload ⭐⭐⭐
**효과**: 30-40% 속도 향상

**원리:**
- 파일을 작은 청크로 분할 (기본 8MB)
- 3-4개 청크를 병렬 업로드
- 실패 시 해당 청크만 재시도

**구현:**
```python
import google.generativeai as genai

# Resumable upload with custom chunk size
video_file = genai.upload_file(
    path="video.mp4",
    resumable=True,
    chunk_size=16 * 1024 * 1024  # 16MB chunks
)
```

**결과:**
- 16분 → **11분** (30% 향상)
- 네트워크 불안정 시에도 안정적

---

### Solution 5: 영상 분할 ⭐⭐
**효과**: 병렬 처리로 속도 향상 (복잡도 증가)

**원리:**
- ffmpeg로 영상을 5분 단위로 분할
- 각 세그먼트를 병렬 업로드 및 분석
- 결과 병합

**구현:**
```bash
# 5분 단위 분할
ffmpeg -i input.mp4 -c copy -segment_time 300 -f segment output_%03d.mp4
```

**결과:**
- 10분 영상 → 2개 세그먼트
- 병렬 처리: 16분 → **8분** (50% 향상)

**단점:**
- 핸드가 세그먼트 경계에 걸리면 감지 실패 가능
- 복잡도 증가

---

## 🎯 추천 구현 전략

### Phase 1: 즉시 구현 (오늘)
1. **파일 URI 캐싱** ← 가장 효과적!
   - JSON 파일로 간단히 구현
   - 48시간 재사용으로 16분 → 0초

### Phase 2: 단기 개선 (1-2일)
2. **Context Caching**
   - 비용 75% 절감
   - 토큰 재사용

3. **Resumable Upload**
   - 30-40% 속도 향상
   - 안정성 개선

### Phase 3: 장기 최적화 (1주)
4. **Vertex AI + GCS URI**
   - 영구 해결책
   - 업로드 시간 0초
   - 확장성 최고

---

## 📊 성능 비교

| 방법 | 첫 업로드 | 재사용 | 비용 | 복잡도 |
|-----|---------|--------|------|--------|
| **현재** | 16분 | 16분 | 100% | 낮음 |
| **URI 캐싱** | 16분 | **0초** ✅ | 100% | 낮음 |
| **Context Cache** | 16분 | 0초 | **25%** ✅ | 중간 |
| **Vertex AI + GCS** | **0초** ✅ | 0초 | 100% | 높음 |
| **Resumable** | **11분** ✅ | 11분 | 100% | 중간 |
| **영상 분할** | **8분** ✅ | 8분 | 100% | 높음 |

---

## 🚀 구현 계획

### 1단계: 파일 URI 캐싱 (지금 구현)
```python
# backend/api/services/file_cache_service.py
class FileCacheService:
    def get_cached_uri(self, video_path: str) -> Optional[str]
    def cache_uri(self, video_path: str, file_uri: str, expires_at: datetime)
    def is_cache_valid(self, video_path: str) -> bool
```

### 2단계: GeminiService 통합
```python
# backend/api/services/gemini_service.py
def upload_video_with_cache(self, video_path: str) -> Any:
    # 1. 캐시 확인
    cached_uri = cache_service.get_cached_uri(video_path)
    if cached_uri and cache_service.is_cache_valid(video_path):
        return cached_uri  # 재업로드 없음!

    # 2. 새 업로드
    file = genai.upload_file(video_path)
    cache_service.cache_uri(video_path, file.uri, file.expiration_time)
    return file
```

---

## 🔗 참고 자료

### Gemini File API
- https://ai.google.dev/api/files
- 파일 유지 기간: 48시간
- 최대 파일 크기: 2GB
- 무료 저장 용량: 20GB

### Context Caching
- https://ai.google.dev/gemini-api/docs/caching
- 비용 절감: 75% (캐시된 토큰)
- TTL: 1-24시간
- 최소 토큰: 2,048 (Flash)

### Vertex AI + GCS
- https://cloud.google.com/vertex-ai/generative-ai/docs/multimodal/video-understanding
- GCS URI 직접 전달
- 파일 크기 제한 없음

### Resumable Upload
- https://cloud.google.com/blog/topics/developers-practitioners/optimize-cloud-storage-upload-performance-client-libraries
- 30-40% 속도 향상
- 청크 크기: 8-16MB

---

**다음 단계**: 파일 URI 캐싱부터 구현하시겠습니까?
