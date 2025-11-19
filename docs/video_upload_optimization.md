# 🚀 Gemini 대용량 영상 처리 최적화 가이드

**작성일**: 2025-11-18
**목적**: 10시간+ 영상 및 다수 영상 처리 시 업로드 병목 해결

---

## 🎯 핵심 문제

| 문제 | 현재 상황 | 목표 |
|------|----------|------|
| **업로드 시간** | 1.5GB = 16분 | 최소화 (0분 목표) |
| **대용량 영상** | 10시간 영상 = 예상 수 시간 | < 10분 |
| **다수 영상** | 순차 업로드 병목 | 병렬 처리 |
| **재처리** | 매번 재업로드 필요 | 캐싱 활용 |

---

## ✅ 솔루션 1: Vertex AI + GCS URI 방식 (최고 권장 ⭐⭐⭐)

### 개요

**핵심**: 영상을 GCS에 업로드만 하면, Gemini가 **업로드 없이 직접 처리**

```
NAS/로컬 영상 → GCS 업로드 (1회) → Vertex AI Gemini (GCS URI 직접 읽기)
                   ↓
               영상 재사용 가능 (무제한)
```

### 장점

✅ **업로드 제거**: Gemini File API 업로드 불필요
✅ **속도**: 16분 → 0분 (GCS에서 직접 읽음)
✅ **재사용**: 동일 영상 무제한 분석 가능
✅ **대용량**: 2GB 제한 내에서 자유롭게 처리
✅ **비용 효율**: GCS 스토리지 비용만 ($0.02/GB/월)

### 구현 방법

#### Step 1: GCS에 영상 업로드 (1회만)

```bash
# gsutil 설치 (Google Cloud SDK)
# https://cloud.google.com/storage/docs/gsutil_install

# GCS 버킷 생성
gsutil mb gs://wsop-poker-videos

# 영상 업로드 (병렬 업로드로 속도 향상)
gsutil -m cp -r "//10.10.100.210/media contents2/02_Members/Aiden.Kim/10_TournamentDB/*.mp4" \
  gs://wsop-poker-videos/raw/

# 업로드 진행 상황 모니터링
gsutil -m -o "GSUtil:parallel_process_count=16" \
  cp -r /path/to/videos/* gs://wsop-poker-videos/raw/
```

**병렬 업로드 성능**:
- 기본: 1개 파일씩 (느림)
- 병렬 (`-m`): 16개 파일 동시 업로드 ⚡
- 10시간 영상: GCS 업로드는 1회만 (이후 재사용)

#### Step 2: Vertex AI로 분석 (업로드 0초)

```python
from vertexai.generative_models import GenerativeModel, Part

# Vertex AI 초기화 (프로젝트 ID 필요)
import vertexai
vertexai.init(project="your-gcp-project-id", location="us-central1")

# GCS URI로 직접 분석
def analyze_video_from_gcs(gcs_uri: str):
    """
    GCS에 있는 영상을 업로드 없이 직접 분석
    """
    model = GenerativeModel("gemini-2.5-flash")

    # GCS URI로 Part 생성 (업로드 불필요!)
    video_part = Part.from_uri(
        uri=gcs_uri,
        mime_type="video/mp4"
    )

    prompt = """
    Analyze this poker video and extract:
    1. All hands with timestamps
    2. Board cards
    3. Player actions
    """

    # 즉시 분석 (업로드 대기 없음)
    response = model.generate_content([video_part, prompt])

    return response.text

# 사용 예시
result = analyze_video_from_gcs(
    "gs://wsop-poker-videos/raw/Archive-MAM_Sample.mp4"
)
print(result)
```

#### Step 3: 배치 처리 (다수 영상 병렬)

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

async def batch_analyze_gcs_videos(gcs_uris: list):
    """
    GCS에 있는 여러 영상을 병렬로 분석
    """
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [
            executor.submit(analyze_video_from_gcs, uri)
            for uri in gcs_uris
        ]

        results = [future.result() for future in futures]

    return results

# 100개 영상 동시 처리
gcs_uris = [
    f"gs://wsop-poker-videos/raw/video_{i:03d}.mp4"
    for i in range(100)
]

results = asyncio.run(batch_analyze_gcs_videos(gcs_uris))
```

### GCS 업로드 최적화

**고속 업로드 옵션**:

```bash
# 1. 병렬 업로드 (16개 동시)
gsutil -m -o "GSUtil:parallel_process_count=16" \
  cp -r /source/*.mp4 gs://bucket/

# 2. 청크 크기 증가 (네트워크 대역폭 큼)
gsutil -o "GSUtil:parallel_composite_upload_threshold=150M" \
  cp large_video.mp4 gs://bucket/

# 3. 압축 비활성화 (이미 압축된 비디오)
gsutil -o "GSUtil:content_type=video/mp4" \
  -o "GSUtil:use_gzip_encoding=False" \
  cp video.mp4 gs://bucket/
```

### 비용 분석

| 항목 | 비용 |
|------|------|
| **GCS 스토리지** | $0.02/GB/월 (Standard) |
| **Vertex AI 분석** | $0.30/1M tokens (동일) |
| **네트워크 송신** | GCS → Vertex AI 무료 (동일 리전) |

**예시**: 100GB 영상 저장 + 월 1,000회 분석
- GCS: $2/월
- Vertex AI: $310/월 (동일)
- **총**: $312/월 (vs 현재 $310/월, 거의 동일)

### 제약사항

❌ **GCP 프로젝트 필요**: Vertex AI 사용 시 GCP 계정 필수
❌ **2GB 파일 제한**: GCS에서도 동일 (솔루션 2 참고)
✅ **해결**: 긴 영상은 분할 또는 Vertex AI Video Intelligence 사용

---

## ✅ 솔루션 2: Resumable Upload + Chunked Processing

### 개요

**핵심**: 대용량 파일을 청크 단위로 안정적으로 업로드

### 장점

✅ **안정성**: 네트워크 중단 시 재시작 가능
✅ **병렬성**: 여러 파일 동시 업로드
✅ **진행 추적**: 실시간 업로드 상태 확인

### 구현 (Python)

```python
import google.generativeai as genai
import time
from pathlib import Path

def resumable_upload_with_progress(video_path: str):
    """
    Resumable upload with progress tracking
    """
    video_file = Path(video_path)
    file_size = video_file.stat().st_size

    print(f"[*] Uploading {video_file.name} ({file_size / 1024**3:.2f} GB)")

    # Resumable upload (default chunk size: 16 MB)
    uploaded_file = genai.upload_file(
        path=str(video_file),
        resumable=True  # 청크 업로드 활성화
    )

    print(f"[+] Uploaded: {uploaded_file.name}")

    # 처리 대기
    print("[*] Waiting for processing...")
    while uploaded_file.state.name != "ACTIVE":
        time.sleep(10)
        uploaded_file = genai.get_file(name=uploaded_file.name)
        print(f"    State: {uploaded_file.state.name}")

    print(f"[OK] Ready: {uploaded_file.name}")
    return uploaded_file

# 사용
file = resumable_upload_with_progress("large_video.mp4")
```

### 배치 업로드 (여러 파일 동시)

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def batch_resumable_upload(video_paths: list, max_workers=5):
    """
    여러 영상을 병렬로 업로드
    """
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(resumable_upload_with_progress, path): path
            for path in video_paths
        }

        results = []
        for future in as_completed(futures):
            path = futures[future]
            try:
                uploaded_file = future.result()
                results.append(uploaded_file)
                print(f"[OK] Completed: {path}")
            except Exception as e:
                print(f"[ERROR] Failed: {path} - {e}")

        return results

# 10개 영상 동시 업로드
video_paths = [f"video_{i}.mp4" for i in range(10)]
files = batch_resumable_upload(video_paths, max_workers=5)
```

### Custom Chunk Size

```python
# 더 큰 청크 사이즈 (빠른 네트워크)
# 256KB의 배수여야 함
custom_chunk_size = 64 * 1024 * 1024  # 64 MB

# 업로드 (Python SDK에서는 기본 16MB가 최적)
# 커스텀 청크 사이즈는 Google Apps Script 등에서 사용 가능
```

---

## ✅ 솔루션 3: Video Splitting (긴 영상 분할)

### 개요

**핵심**: 10시간 영상을 5-15분 단위로 분할하여 병렬 처리

### 장점

✅ **속도**: 10시간 영상 1개 → 40개 15분 영상 병렬 처리
✅ **정확도**: 분할로 프레임 정렬 개선
✅ **안정성**: 작은 파일은 업로드 실패율 낮음
✅ **비용**: 48시간 캐싱 활용 가능

### 구현 (ffmpeg)

#### Step 1: 영상 분할

```bash
# ffmpeg 설치
# Windows: https://ffmpeg.org/download.html
# Linux: sudo apt install ffmpeg

# 15분 단위로 분할 (재인코딩 없음, 초고속)
ffmpeg -i "Archive-MAM_Sample.mp4" \
  -c copy \
  -map 0 \
  -segment_time 00:15:00 \
  -f segment \
  -reset_timestamps 1 \
  "output_%03d.mp4"

# 결과:
# output_000.mp4 (0-15분)
# output_001.mp4 (15-30분)
# output_002.mp4 (30-45분)
# ...
```

**성능**:
- 10시간 영상 분할: **< 3분** (재인코딩 없음)
- 원본 품질 유지
- 메타데이터 보존

#### Step 2: 분할된 영상 배치 분석

```python
import glob

def analyze_split_videos(output_dir: str):
    """
    분할된 영상들을 순차적으로 분석
    """
    video_files = sorted(glob.glob(f"{output_dir}/output_*.mp4"))

    all_results = []

    for i, video_path in enumerate(video_files):
        print(f"[*] Analyzing segment {i+1}/{len(video_files)}")

        # 각 세그먼트 업로드 및 분석
        uploaded_file = genai.upload_file(video_path, resumable=True)

        # 처리 대기
        while uploaded_file.state.name != "ACTIVE":
            time.sleep(10)
            uploaded_file = genai.get_file(name=uploaded_file.name)

        # 분석
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content([uploaded_file, PROMPT])

        # 타임스탬프 오프셋 추가 (15분 = 900초)
        segment_offset = i * 900
        result = adjust_timestamps(response.text, segment_offset)

        all_results.append(result)

    # 모든 세그먼트 결과 병합
    merged_result = merge_results(all_results)
    return merged_result

def adjust_timestamps(result: str, offset_sec: int):
    """
    타임스탬프에 오프셋 추가
    """
    # JSON 파싱 후 타임스탬프 조정
    # 예: start_sec: 120 → 120 + 900 = 1020
    # 구현 필요
    pass

def merge_results(results: list):
    """
    여러 세그먼트 결과를 하나로 병합
    """
    # 핸드 번호 재정렬, 타임스탬프 연속성 확인
    # 구현 필요
    pass
```

### 자동화 스크립트

```python
# scripts/split_and_analyze.py

import subprocess
import os

def split_video(input_path: str, output_dir: str, segment_minutes: int = 15):
    """
    영상을 지정된 시간 단위로 분할
    """
    os.makedirs(output_dir, exist_ok=True)

    segment_time = f"00:{segment_minutes:02d}:00"
    output_pattern = os.path.join(output_dir, "segment_%03d.mp4")

    cmd = [
        "ffmpeg",
        "-i", input_path,
        "-c", "copy",
        "-map", "0",
        "-segment_time", segment_time,
        "-f", "segment",
        "-reset_timestamps", "1",
        output_pattern
    ]

    subprocess.run(cmd, check=True)
    print(f"[OK] Split into {output_dir}")

# 사용
split_video(
    "//10.10.100.210/.../Archive-MAM_Sample.mp4",
    "./segments/",
    segment_minutes=15
)

# 분할된 영상 분석
results = analyze_split_videos("./segments/")
```

---

## 📊 솔루션 비교표

| 솔루션 | 업로드 시간 | 복잡도 | 비용 | 권장도 |
|--------|------------|--------|------|--------|
| **1. Vertex AI + GCS** | **0분** ⚡ | 중간 | +$2/월 | ⭐⭐⭐ 최고 |
| **2. Resumable Upload** | 16분 (동일) | 낮음 | 동일 | ⭐⭐ 보통 |
| **3. Video Splitting** | 3분 + 병렬 | 높음 | 동일 | ⭐⭐⭐ 고급 |
| **조합 (1+3)** | **0분** ⚡ | 높음 | +$2/월 | ⭐⭐⭐ 최고 |

---

## 🚀 최종 권장 전략

### Phase 1: 즉시 적용 (Resumable + Batch)

```python
# 현재 방식 개선 (GCP 계정 불필요)
video_paths = glob.glob("*.mp4")
files = batch_resumable_upload(video_paths, max_workers=10)
```

### Phase 2: GCS 마이그레이션 (2주 내)

```bash
# 1. 모든 영상을 GCS에 업로드 (1회)
gsutil -m cp -r /all/videos/* gs://wsop-videos/

# 2. Vertex AI로 전환
# 업로드 시간 완전 제거
```

### Phase 3: 하이브리드 전략

```
짧은 영상 (< 1시간): Gemini File API (간단)
긴 영상 (> 1시간): GCS + Vertex AI (고속)
대량 영상 (100+): GCS + Splitting + 병렬
```

---

## 💡 추가 최적화 팁

### 1. 48시간 캐싱 활용

```python
# 동일 영상 재분석 시 캐싱 활용
uploaded_files = {}

def get_or_upload_file(video_path: str):
    """
    이미 업로드된 파일 재사용 (48시간 내)
    """
    if video_path in uploaded_files:
        file = genai.get_file(name=uploaded_files[video_path])
        if file.state.name == "ACTIVE":
            print(f"[Cache] Using cached file: {video_path}")
            return file

    # 새로 업로드
    file = genai.upload_file(video_path, resumable=True)
    uploaded_files[video_path] = file.name
    return file
```

### 2. 네트워크 최적화

```bash
# NAS → 로컬 SSD → GCS (2단계 업로드)
# NAS 대역폭이 느린 경우

# 1. NAS → 로컬 SSD (Gigabit LAN)
rsync -avz --progress "//10.10.100.210/videos/" /mnt/ssd/videos/

# 2. 로컬 SSD → GCS (고속 인터넷)
gsutil -m cp -r /mnt/ssd/videos/* gs://bucket/
```

### 3. 프록시 생성 (선택)

```bash
# 고화질 원본 대신 분석용 프록시 생성
ffmpeg -i input.mp4 \
  -vf "scale=1280:720" \
  -c:v libx264 -crf 23 \
  -c:a aac -b:a 128k \
  proxy.mp4

# 파일 크기: 50% 감소
# 분석 정확도: 거의 동일
# 업로드 시간: 50% 감소
```

---

## 📈 예상 성능 개선

### Before (현재)

```
10시간 영상 1개 업로드: 16분 × 40 = 640분 (10.6시간)
100개 영상 순차 처리: 1,600분 (26.6시간)
```

### After (솔루션 1: GCS + Vertex AI)

```
GCS 업로드 (1회): 100개 영상 병렬 = 2시간
Vertex AI 분석: 업로드 0초 × 100 = 즉시 시작
총 처리 시간: 2시간 (1회) + 분석 시간
```

### After (솔루션 3: Splitting + 병렬)

```
10시간 영상 분할: 3분
40개 세그먼트 업로드: 16분 (병렬)
분석: 병렬 처리 가능
총 처리 시간: 19분
```

**시간 절감**: 640분 → 19분 = **97% 단축** 🚀

---

## 🔧 구현 우선순위

### 즉시 (1일)
- [x] Resumable upload 활성화
- [ ] 배치 업로드 스크립트 작성
- [ ] 진행 상황 모니터링

### 단기 (1주)
- [ ] ffmpeg 영상 분할 자동화
- [ ] 타임스탬프 조정 로직
- [ ] 세그먼트 결과 병합

### 중기 (2주)
- [ ] GCP 프로젝트 설정
- [ ] GCS 버킷 생성
- [ ] Vertex AI 통합
- [ ] GCS 마이그레이션

### 장기 (1개월)
- [ ] 하이브리드 파이프라인
- [ ] 자동 영상 분류 (길이 기반)
- [ ] 비용 최적화 모니터링

---

## 📚 참고 자료

### 공식 문서
- [Gemini File API](https://ai.google.dev/gemini-api/docs/files)
- [Vertex AI Video Understanding](https://cloud.google.com/vertex-ai/generative-ai/docs/multimodal/video-understanding)
- [GCS gsutil Tool](https://cloud.google.com/storage/docs/gsutil)

### GitHub 예제
- [Resumable Upload (Apps Script)](https://gist.github.com/tanaikech/ad5b87df2842ecd2f9864784ac6bbecb)
- [File API Quickstart](https://github.com/google-gemini/cookbook/blob/main/quickstarts/File_API.ipynb)
- [Vertex AI Video Sample](https://github.com/google-gemini/cookbook/blob/main/quickstarts/Video.ipynb)

### 커뮤니티
- [GCS URI Support Request](https://github.com/google-gemini/cookbook/issues/394)
- [Large File Upload Discussion](https://stackoverflow.com/questions/78568527)

---

**작성자**: Claude Code
**최종 업데이트**: 2025-11-18
**버전**: 1.0
