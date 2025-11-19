# 🚀 Quick Start: 대용량 영상 처리 최적화

**목적**: 10시간+ 영상 및 다수 영상을 빠르게 처리하는 방법

---

## 📌 3가지 솔루션 요약

| 솔루션 | 업로드 시간 | 난이도 | 권장도 |
|--------|------------|--------|--------|
| **1. Vertex AI + GCS** | **0분** ⚡ | 중간 | ⭐⭐⭐ |
| **2. 병렬 업로드** | 16분 (동일) | 쉬움 | ⭐⭐ |
| **3. 영상 분할** | 3분 + 병렬 | 중간 | ⭐⭐⭐ |

---

## ✅ 솔루션 1: Vertex AI + GCS (최고 권장)

### 개요
영상을 GCS에 업로드하면 Gemini가 **업로드 없이 직접 읽어서 분석**

### 장점
- ⚡ 업로드 시간: 0초 (GCS에서 직접 읽음)
- 💰 재사용 무제한 (동일 영상 반복 분석 가능)
- 🚀 대용량 처리 최적

### 설치

```bash
# 1. Vertex AI SDK 설치
pip install google-cloud-aiplatform google-cloud-storage

# 2. Google Cloud SDK 설치 (gsutil)
# Windows: https://cloud.google.com/sdk/docs/install
# Linux/Mac: curl https://sdk.cloud.google.com | bash
```

### 설정

```bash
# 1. .env 파일에 GCP 설정 추가
GCP_PROJECT_ID=your-gcp-project-id
GCP_LOCATION=us-central1
GCS_BUCKET=your-bucket-name

# 2. GCP 인증
gcloud auth application-default login
```

### 사용법

#### Step 1: GCS에 영상 업로드 (1회만)

```bash
# GCS 버킷 생성
gsutil mb gs://wsop-poker-videos

# 영상 업로드 (병렬)
gsutil -m cp -r /path/to/videos/*.mp4 gs://wsop-poker-videos/raw/

# 진행 상황 확인
gsutil ls -lh gs://wsop-poker-videos/raw/
```

#### Step 2: Vertex AI로 분석 (업로드 0초)

```python
# scripts/vertex_ai_gcs_analyzer.py 사용

from vertex_ai_gcs_analyzer import analyze_video_from_gcs

# GCS URI로 직접 분석 (업로드 불필요!)
result = analyze_video_from_gcs(
    gcs_uri="gs://wsop-poker-videos/raw/video001.mp4"
)

print(result)
```

#### Step 3: 배치 처리 (100개 영상 동시)

```python
from vertex_ai_gcs_analyzer import batch_analyze_gcs_videos

gcs_uris = [
    f"gs://wsop-poker-videos/raw/video{i:03d}.mp4"
    for i in range(100)
]

results = batch_analyze_gcs_videos(gcs_uris, max_workers=10)
```

### 비용
- GCS 스토리지: $0.02/GB/월
- Vertex AI 분석: $0.30/1M tokens (동일)
- **총**: 거의 동일 (스토리지 비용만 추가)

---

## ✅ 솔루션 2: 병렬 업로드 (간단)

### 개요
여러 영상을 동시에 Resumable 업로드

### 장점
- ✅ 설정 간단 (GCP 계정 불필요)
- ✅ 안정적 (네트워크 중단 시 재시작)
- ✅ 병렬 처리

### 사용법

#### 단일 폴더 업로드

```bash
# 폴더 내 모든 .mp4 파일 업로드 (5개 동시)
python scripts/batch_upload_parallel.py upload ./videos/
```

#### 업로드된 파일 확인

```bash
python scripts/batch_upload_parallel.py list
```

#### 오래된 파일 정리

```bash
# 24시간 이상 된 파일 삭제
python scripts/batch_upload_parallel.py clean 24
```

#### Python 코드에서 사용

```python
from batch_upload_parallel import batch_resumable_upload

video_paths = ["video1.mp4", "video2.mp4", "video3.mp4"]
results = batch_resumable_upload(video_paths, max_workers=5)

for result in results:
    if result["status"] == "success":
        print(f"Uploaded: {result['file'].name}")
```

---

## ✅ 솔루션 3: 영상 분할 (긴 영상)

### 개요
10시간 영상 → 15분 세그먼트 40개 → 병렬 분석

### 장점
- ⚡ 10시간 영상 분할: < 3분 (재인코딩 없음)
- 🚀 세그먼트 병렬 처리
- ✅ 정확도 향상 (짧은 영상)

### 설치

```bash
# ffmpeg 설치 필요
# Windows: https://ffmpeg.org/download.html
# Linux: sudo apt install ffmpeg
# Mac: brew install ffmpeg

# 설치 확인
ffmpeg -version
```

### 사용법

#### 자동 분할 및 분석

```python
# scripts/split_and_analyze.py 사용

from split_and_analyze import analyze_split_video

# 10시간 영상을 15분 단위로 분할 후 분석
result = analyze_split_video(
    video_path="long_video.mp4",
    segment_minutes=15,
    keep_segments=False  # 분석 후 세그먼트 삭제
)

print(result)
```

#### 수동 분할만 (분석 없이)

```python
from split_and_analyze import split_video

segments = split_video(
    input_path="long_video.mp4",
    output_dir="./segments/",
    segment_minutes=15
)

print(f"Created {len(segments)} segments")
```

---

## 🚀 권장 워크플로우

### 시나리오 1: 단일 영상 (< 1시간)
```bash
# 일반 업로드 (간단)
python scripts/test_gemini_poker.py "video.mp4"
```

### 시나리오 2: 긴 영상 (10시간+)
```bash
# 영상 분할 후 분석 (속도 개선)
python scripts/split_and_analyze.py
```

### 시나리오 3: 대량 영상 (100개+)

**Step 1: GCS에 업로드 (1회)**
```bash
gsutil -m cp -r /all/videos/*.mp4 gs://bucket/raw/
```

**Step 2: Vertex AI로 배치 분석**
```python
from vertex_ai_gcs_analyzer import batch_analyze_gcs_videos

gcs_uris = ["gs://bucket/raw/video001.mp4", ...]
results = batch_analyze_gcs_videos(gcs_uris)
```

---

## 📊 성능 비교

### Before (현재)
```
10시간 영상 1개: 640분 (10.6시간)
100개 영상 순차: 1,600분 (26.6시간)
```

### After (솔루션 1: GCS)
```
GCS 업로드 (1회): 2시간
Vertex AI 분석: 즉시 (업로드 0초)
총 시간: 2시간 + 분석 시간
절감: 90%+
```

### After (솔루션 3: 분할)
```
10시간 영상 분할: 3분
세그먼트 업로드: 16분 (병렬)
분석: 병렬 처리
총 시간: 19분
절감: 97%
```

---

## ⚙️ 추가 설정

### GCS 업로드 속도 최적화

```bash
# 1. 병렬 프로세스 증가 (기본: 16)
gsutil -m -o "GSUtil:parallel_process_count=32" cp -r videos/ gs://bucket/

# 2. 청크 크기 증가 (빠른 네트워크)
gsutil -o "GSUtil:parallel_composite_upload_threshold=150M" cp video.mp4 gs://bucket/

# 3. 압축 비활성화 (비디오는 이미 압축됨)
gsutil -o "GSUtil:use_gzip_encoding=False" cp video.mp4 gs://bucket/
```

### 프록시 생성 (파일 크기 50% 감소)

```bash
# 고화질 원본 대신 분석용 프록시 생성
ffmpeg -i input.mp4 \
  -vf "scale=1280:720" \
  -c:v libx264 -crf 23 \
  -c:a aac -b:a 128k \
  proxy.mp4
```

---

## 🔍 트러블슈팅

### 문제 1: "ffmpeg not found"
```bash
# Windows
# https://ffmpeg.org/download.html 에서 다운로드 후 PATH 추가

# Linux
sudo apt update && sudo apt install ffmpeg

# Mac
brew install ffmpeg
```

### 문제 2: "GCP_PROJECT_ID not set"
```bash
# .env 파일에 추가
echo "GCP_PROJECT_ID=your-project-id" >> .env
echo "GCP_LOCATION=us-central1" >> .env
```

### 문제 3: "Vertex AI SDK not installed"
```bash
pip install google-cloud-aiplatform google-cloud-storage
```

### 문제 4: GCS 업로드 권한 오류
```bash
# GCP 인증
gcloud auth application-default login

# 프로젝트 설정 확인
gcloud config get-value project
```

---

## 📚 더 보기

- [상세 가이드](video_upload_optimization.md)
- [Gemini API 문서](https://ai.google.dev/gemini-api/docs/files)
- [Vertex AI 문서](https://cloud.google.com/vertex-ai/docs)
- [GCS 문서](https://cloud.google.com/storage/docs)

---

**작성일**: 2025-11-18
**버전**: 1.0
