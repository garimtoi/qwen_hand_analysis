# PRD-0001: Qwen3-VL 기반 포커 영상 분석 웹 애플리케이션

**작성일**: 2025-01-18
**버전**: 1.0
**상태**: Phase 0 (요구사항 정의)

---

## 1. 프로젝트 개요

### 목적 (Purpose)
Qwen3-VL 비전 모델을 활용하여 녹화된 포커 게임 영상을 분석하고, 카드 인식 및 핸드 승률을 자동으로 계산하는 웹 기반 분석 도구 개발

### 해결하려는 문제
- 포커 플레이어들이 과거 게임을 복기할 때 수동으로 카드와 액션을 기록해야 하는 번거로움
- 실제 게임 상황에서의 정확한 승률 계산 어려움
- 비디오 분석을 위한 전문 소프트웨어 부재 및 높은 진입 장벽

### 타겟 사용자
- 초급/중급 포커 플레이어 (학습 및 복기 목적)
- 온라인 스트리머 (콘텐츠 제작 후 분석)
- 개인 학습자 (홈 게임 분석)

---

## 2. 핵심 기능 (Core Features)

### 2.1 영상 업로드 및 전처리
- **기능**: MP4, AVI, MOV 형식의 포커 게임 영상 업로드 (최대 500MB)
- **요구사항**:
  - 드래그 앤 드롭 업로드 UI
  - 영상 미리보기 및 기본 정보 표시 (해상도, 길이, fps)
  - 프레임 추출 및 전처리 파이프라인
- **성공 지표**: 5분 영상 업로드 → 30초 이내 전처리 완료

### 2.2 카드 인식 및 핸드 분석 (우선순위 1)
- **기능**: Qwen3-VL을 사용한 자동 카드 인식
  - 커뮤니티 카드 (플롭/턴/리버) 인식
  - 플레이어 홀 카드 인식 (공개된 경우)
  - 각 라운드별 핸드 구성 분석
- **요구사항**:
  - 프레임별 카드 위치 바운딩 박스 표시
  - OCR 기반 카드 슈트(♠♥♦♣) 및 랭크(A-K) 인식
  - 인식 신뢰도 점수 표시 (0-100%)
- **성공 지표**:
  - 카드 인식 정확도 95% 이상
  - 단일 프레임 분석 시간 < 2초

### 2.3 핸드 승률 계산
- **기능**: 인식된 카드 기반 실시간 승률 계산
  - 프리플롭/플롭/턴/리버 각 단계별 승률
  - 상대 핸드 범위 추정 (Range Estimation)
  - 아웃(Outs) 및 포트 오즈(Pot Odds) 계산
- **요구사항**:
  - Monte Carlo 시뮬레이션 (최소 10,000회 반복)
  - 승률 시각화 (프로그레스 바, 그래프)
- **성공 지표**: 승률 계산 시간 < 3초 (10K 시뮬레이션 기준)

### 2.4 분석 결과 리포트
- **기능**: 타임라인 기반 분석 결과 제공
  - 영상 타임라인과 연동된 카드 변화 시각화
  - 각 라운드별 핸드 히스토리 요약
  - PDF/JSON 형식 리포트 다운로드
- **요구사항**:
  - 인터랙티브 타임라인 UI (재생/일시정지/구간 이동)
  - 주요 액션 포인트 마커 표시 (베팅/폴드 시점)
- **성공 지표**: 사용자가 3분 이내에 핵심 인사이트 파악 가능

---

## 3. 기술 스택

### 프론트엔드
- **프레임워크**: Next.js 15 (App Router)
- **UI 라이브러리**: React 19, TailwindCSS
- **상태 관리**: Zustand
- **비디오 플레이어**: Video.js 또는 Plyr
- **차트**: Recharts (승률 시각화)

### 백엔드
- **프레임워크**: FastAPI (Python 3.12+)
- **AI 모델**: Qwen3-VL (Hugging Face Transformers)
- **비디오 처리**: OpenCV, FFmpeg
- **승률 계산**: PyPokerEngine 또는 커스텀 Monte Carlo
- **API**: RESTful API + WebSocket (진행 상황 업데이트)

### 인프라
- **배포**: Docker + Docker Compose
- **스토리지**: 로컬 파일 시스템 (향후 S3 확장 가능)
- **GPU**: NVIDIA CUDA 지원 (Qwen3-VL 추론용)

### 참고 오픈소스
- [poker-vision](https://github.com/MemDbg/poker-vision) - 카드 인식 로직 참고
- [ai_poker_hand_detector](https://github.com/aydiegithub/ai_poker_hand_detector) - YOLOv8 통합 예제
- [neuron_poker](https://github.com/dickreuter/neuron_poker) - Monte Carlo 승률 계산

---

## 4. 사용자 플로우

```
1. 영상 업로드
   ↓
2. 전처리 및 프레임 추출 (로딩 화면)
   ↓
3. Qwen3-VL 카드 인식 (프로그레스 바)
   ↓
4. 분석 결과 대시보드 표시
   - 타임라인
   - 카드 인식 결과
   - 승률 그래프
   ↓
5. 리포트 다운로드 (선택)
```

---

## 5. 비기능 요구사항 (Non-Functional Requirements)

### 성능
- 5분 영상 분석 완료: < 3분 (GPU 사용 시)
- 동시 사용자: 10명 (초기 목표)
- 응답 시간: API 호출 < 500ms (카드 인식 제외)

### 보안
- 업로드된 영상 자동 삭제 (분석 완료 후 24시간)
- 로컬 우선 처리 (프라이버시 보장)
- HTTPS 강제 (배포 시)

### 확장성
- 향후 실시간 스트리밍 분석 지원 확장 가능
- 다중 플레이어 추적 기능 확장 가능

---

## 6. 제약사항 및 가정

### 제약사항
- Qwen3-VL 모델 실행을 위한 GPU 필수 (최소 VRAM 16GB 권장)
- 영상 해상도 최소 720p 이상 (카드 인식 정확도 확보)
- 카메라 각도: 탑다운 뷰(Top-down view) 또는 플레이어 POV만 지원
- 초기 버전은 텍사스 홀덤(Texas Hold'em)만 지원

### 가정
- 사용자가 업로드하는 영상은 카드가 명확히 보이는 품질
- 영상에 필터/효과가 과도하게 적용되지 않음
- 플레이어가 핸드를 공개한 구간만 분석 (홀카드 인식)

---

## 7. 성공 지표 (Success Metrics)

### Phase 1 (MVP) - 2주 목표
- [ ] 영상 업로드 및 프레임 추출 기능 완성
- [ ] Qwen3-VL 통합 및 단일 프레임 카드 인식 성공
- [ ] 기본 웹 UI (업로드 페이지 + 결과 페이지)

### Phase 2 (알파) - 4주 목표
- [ ] 전체 영상 분석 파이프라인 구축
- [ ] 승률 계산 기능 통합
- [ ] 타임라인 기반 결과 시각화
- [ ] 카드 인식 정확도 90% 이상

### Phase 3 (베타) - 6주 목표
- [ ] 정확도 95% 이상 달성
- [ ] PDF 리포트 다운로드 기능
- [ ] 5명 베타 테스터 피드백 수집
- [ ] Docker 배포 환경 구축

---

## 8. 다음 단계 (Next Steps)

1. **Phase 0.5**: Task List 생성
   ```bash
   # Claude Code와 대화로 생성 (추천)
   "tasks/prds/0001-prd-poker-video-analyzer.md 읽고 Task List 작성해줘"
   ```

2. **Phase 1**: 기술 검증
   - Qwen3-VL 로컬 설치 및 테스트
   - 샘플 포커 영상 수집 (5개 이상)
   - 카드 인식 정확도 벤치마크

3. **Phase 2**: MVP 개발 착수
   - FastAPI 백엔드 스켈레톤
   - Next.js 프론트엔드 초기 설정
   - 영상 업로드 API 구현

---

## 9. 부록 (Appendix)

### 참고 자료
- [Qwen3-VL GitHub](https://github.com/QwenLM/Qwen3-VL)
- [Qwen2.5-VL 블로그](https://qwenlm.github.io/blog/qwen2.5-vl/)
- [poker-vision 프로젝트](https://github.com/MemDbg/poker-vision)
- [YOLOv8 Poker Card Dataset](https://universe.roboflow.com/augmented-startups/playing-cards-ow27d)

### 용어 정리
- **VPIP**: Voluntarily Put money In Pot (자발적 팟 참여율)
- **PFR**: Pre-Flop Raise (프리플롭 레이즈율)
- **Outs**: 승리 가능한 카드 수
- **Pot Odds**: 팟 크기 대비 콜 비용 비율
- **Monte Carlo**: 무작위 시뮬레이션 기반 확률 계산

---

**문서 종료**

✅ **Phase 0 검증 준비 완료**
```bash
bash scripts/validate-phase-0.sh 0001
```
