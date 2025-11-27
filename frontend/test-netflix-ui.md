# Netflix UI 테스트 가이드

## 테스트 환경 설정

### 1. 백엔드 서버 실행 (Port 5000)
```bash
cd backend
python -m uvicorn api.main:app --reload --port 5000
```

### 2. 프론트엔드 서버 실행 (Port 3000)
```bash
cd frontend
npm run dev
```

### 3. 브라우저에서 확인
- http://localhost:3000

---

## 테스트 체크리스트

### Visual Testing

#### Hero Banner
- [ ] 배너가 80vh 높이로 표시됨
- [ ] 그라디언트 오버레이가 적용됨
- [ ] Play 버튼이 흰색 배경에 검정 텍스트
- [ ] Info 버튼이 회색 반투명 배경
- [ ] 음소거 토글 버튼이 우측에 표시됨
- [ ] 하이라이트 점수 배지가 표시됨 (있을 경우)
- [ ] 태그 (All-In, Showdown)가 표시됨

#### Video Cards
- [ ] 호버 시 카드가 5% 확대됨
- [ ] 플레이 오버레이가 호버 시 나타남
- [ ] 지속시간 배지가 우측 하단에 표시됨
- [ ] 하이라이트 점수가 좌측 상단에 표시됨
- [ ] 카드 정보가 호버 시 위로 약간 이동함

#### Carousels
- [ ] 좌우 화살표가 호버 시 나타남
- [ ] 화살표 클릭 시 부드럽게 스크롤됨
- [ ] 스크롤바가 숨겨져 있음
- [ ] "전체 보기" 링크가 우측에 표시됨
- [ ] 카드 간격이 일정함 (16px gap)

---

### Functional Testing

#### Navigation
- [ ] Play 버튼 클릭 시 /watch/:id로 이동
- [ ] Info 버튼 클릭 시 비디오 상세 페이지로 이동
- [ ] 카드 클릭 시 해당 비디오/핸드로 이동
- [ ] "전체 보기" 클릭 시 하이라이트 페이지로 이동

#### Data Loading
- [ ] 로딩 중 스피너가 표시됨
- [ ] 카탈로그 데이터가 로드됨
- [ ] 하이라이트 데이터가 로드됨
- [ ] 토너먼트 데이터가 동적으로 로드됨

#### Carousel Scrolling
- [ ] 마우스 휠로 스크롤 가능
- [ ] 좌측 화살표 클릭 시 왼쪽으로 스크롤
- [ ] 우측 화살표 클릭 시 오른쪽으로 스크롤
- [ ] 스크롤 끝에서 화살표 숨김

---

### Responsive Testing

#### Mobile (< 768px)
- [ ] 히어로 배너 텍스트 크기 축소
- [ ] 카탈로그 그리드 2열로 변경
- [ ] 패딩 축소 (32px)
- [ ] 버튼 터치 가능 크기

#### Tablet (768px - 1024px)
- [ ] 히어로 배너 중간 크기 텍스트
- [ ] 카탈로그 그리드 4열
- [ ] 캐러셀 카드 2-3개 표시

#### Desktop (> 1024px)
- [ ] 히어로 배너 대형 텍스트
- [ ] 카탈로그 그리드 6열
- [ ] 캐러셀 카드 4-5개 표시

---

### Accessibility Testing

#### Keyboard Navigation
- [ ] Tab으로 모든 버튼 포커스 가능
- [ ] Enter로 버튼 활성화
- [ ] Shift+Tab으로 역방향 네비게이션
- [ ] 포커스 표시가 명확함 (outline)

#### Screen Reader
- [ ] aria-label이 모든 인터랙티브 요소에 있음
- [ ] 이미지 alt 텍스트 존재
- [ ] 버튼 레이블 명확

#### Color Contrast
- [ ] 흰색 텍스트 vs #141414 배경 (4.5:1 이상)
- [ ] 회색 텍스트 가독성 확인
- [ ] 버튼 배경색 대비

---

### Performance Testing

#### Load Time
- [ ] 초기 페이지 로드 < 3초
- [ ] Time to Interactive (TTI) < 5초
- [ ] 이미지 lazy loading 작동

#### Scrolling Performance
- [ ] 60fps 부드러운 스크롤
- [ ] 캐러셀 스크롤 지연 없음
- [ ] 호버 애니메이션 버벅임 없음

#### Network Throttling
- [ ] 3G에서 주요 콘텐츠 10초 내 로드
- [ ] 이미지 점진적 로딩
- [ ] API 에러 처리 (재시도 로직)

---

### Cross-Browser Testing

#### Chrome
- [ ] 모든 기능 정상 작동
- [ ] CSS Grid/Flexbox 렌더링
- [ ] Video.js 재생

#### Firefox
- [ ] 스크롤 부드러움
- [ ] 호버 효과 정상
- [ ] 그라디언트 렌더링

#### Safari
- [ ] iOS Safari 터치 스크롤
- [ ] backdrop-filter 지원 확인
- [ ] -webkit- prefix 필요 여부

#### Edge
- [ ] Chromium 기반 정상 작동
- [ ] Legacy Edge 미지원 (경고 메시지)

---

## Bug Report Template

버그 발견 시 아래 형식으로 보고:

```
## Bug Report

**환경**:
- OS: Windows 11 / macOS / Linux
- Browser: Chrome 120
- Screen: 1920x1080

**재현 단계**:
1. 홈페이지 접속
2. 캐러셀 우측 화살표 클릭
3. [문제 발생]

**예상 결과**:
캐러셀이 부드럽게 스크롤됨

**실제 결과**:
스크롤이 끊김

**스크린샷**:
[이미지 첨부]
```

---

## Performance Metrics

### Target Metrics
- **LCP** (Largest Contentful Paint): < 2.5s
- **FID** (First Input Delay): < 100ms
- **CLS** (Cumulative Layout Shift): < 0.1
- **TTI** (Time to Interactive): < 5s

### Measurement Tools
- Chrome DevTools Lighthouse
- WebPageTest.org
- PageSpeed Insights

---

## Deployment Checklist

배포 전 확인:

- [ ] 모든 테스트 통과
- [ ] 타입 에러 없음 (`npm run type-check`)
- [ ] 린트 에러 없음 (`npm run lint`)
- [ ] 빌드 성공 (`npm run build`)
- [ ] 환경 변수 설정 확인
- [ ] API 엔드포인트 프로덕션 URL로 변경
- [ ] 이미지 최적화 (WebP, AVIF)
- [ ] 번들 크기 확인 (< 500KB initial)
