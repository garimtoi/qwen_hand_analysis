# Poker Hand Analyzer

**Gemini 2.5 Flash 기반 포커 영상 AI 분석 시스템**

---

## 📚 문서 위치

### 사용자 문서 (필독 ⭐)
- **[docs/README.md](./docs/README.md)** - 프로젝트 개요 + 빠른 시작 (한글)
- **[docs/DOCS.md](./docs/DOCS.md)** - 완전한 기술 문서 (영문)

### 개발자 문서
- **[CLAUDE.md](./CLAUDE.md)** - Claude Code 개발 가이드
- **[CHANGELOG.md](./CHANGELOG.md)** - 버전 히스토리
- **[tasks/prds/](./tasks/prds/)** - PRD 문서

---

## ⚡ 5초 빠른 시작

```bash
# 1. 의존성 설치
pip install -r requirements.txt

# 2. API 키 설정
cp .env.example .env
# .env 파일 편집하여 GEMINI_API_KEY 추가

# 3. 서버 실행
python scripts/start_api_server.py
# → http://localhost:7000

# 4. 영상 분석
curl -X POST "http://localhost:7000/api/analyze" \
  -H "Content-Type: application/json" \
  -d '{"video_path": "path/to/video.mp4", ...}'
```

**자세한 내용**: [docs/README.md](./docs/README.md)

---

## 🎯 핵심 기능

- ✅ Gemini 2.5 Flash 영상 분석
- ✅ 카드 + 액션 자동 인식
- ✅ Firestore 직접 저장
- ✅ REST API + WebSocket 실시간 진행
- ✅ 품질 검증 (90% 자동 수정)
- ✅ JSONL 백업 (로컬)

---

## 🌐 프로젝트 생태계

```
[0. qwen_hand_analysis] 🎯 포커 영상 AI 분석 (현재)
        ↓
[1. archive-mam] ⭐ 검색 & 아카이빙
        ↓
[2. man_subclip] 영상 편집 플랫폼
```

**자세한 내용**: [docs/README.md#생태계](./docs/README.md#%EF%B8%8F-ggproduction-영상-처리-생태계)

---

## 📞 지원

- 🐛 **이슈 제보**: GitHub Issues
- 📖 **전체 문서**: [docs/DOCS.md](./docs/DOCS.md)
- 🚀 **API 문서**: http://localhost:7000/docs (서버 실행 시)

---

**버전**: 0.6.0 (Phase 6 - Firestore Direct Storage) + PRD-0002 (GCS Management)
**최종 업데이트**: 2025-01-20
