# PokerVOD Frontend

Next.js 15 기반 포커 영상 아카이브 OTT 플랫폼 프론트엔드

## Features

- **Netflix-style UI**: 다크 테마 기반 영상 브라우징 인터페이스
- **Hand-level Navigation**: 핸드 단위 타임라인 표시 및 탐색
- **HLS Video Player**: Video.js 기반 HLS 스트리밍 재생
- **Search & Filters**: 플레이어, 팟 크기, 태그 기반 검색
- **Highlights**: AI 하이라이트 점수 기반 추천
- **Responsive Design**: 모바일부터 데스크톱까지 지원

## Tech Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| Next.js | 15.0.3 | React Framework (App Router) |
| React | 18.3.1 | UI Library |
| TailwindCSS | 3.4.0 | Styling |
| Video.js | 8.10.0 | HLS Video Player |
| TanStack Query | 5.17.19 | Server State Management |
| Zustand | 4.5.0 | Client State Management |

## Project Structure

```
frontend/
├── app/
│   ├── layout.tsx                 # Root layout with Header
│   ├── page.tsx                   # Home page (catalogs + highlights)
│   ├── catalogs/[id]/page.tsx     # Tournament list
│   ├── watch/[fileId]/page.tsx    # Video player + hand timeline
│   ├── search/page.tsx            # Search page (TODO)
│   ├── highlights/page.tsx        # Highlights page (TODO)
│   └── players/page.tsx           # Players page (TODO)
│
├── components/
│   ├── layout/
│   │   └── Header.tsx             # Navigation header
│   ├── player/
│   │   ├── VideoPlayer.tsx        # Video.js HLS player
│   │   └── HandTimeline.tsx       # Hand markers timeline
│   └── home/
│       └── VideoCarousel.tsx      # Horizontal scrolling carousel
│
├── lib/
│   ├── api/
│   │   └── ott.ts                 # API client functions
│   └── types/
│       └── ott.ts                 # TypeScript types
│
├── Dockerfile                     # Multi-stage production build
├── .env.ott                       # OTT environment variables
└── README.ott.md                  # This file
```

## Getting Started

### Prerequisites

- Node.js 20+
- Backend API running on port 7000

### Development

1. Install dependencies:
```bash
npm install
```

2. Copy environment file:
```bash
cp .env.ott .env.local
```

3. Update API URL in `.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:7000
```

4. Start dev server:
```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

### Production Build

```bash
npm run build
npm start
```

### Docker Build

```bash
docker build -t pokervod-frontend:latest .
docker run -p 3000:3000 -e NEXT_PUBLIC_API_URL=http://backend:7000 pokervod-frontend:latest
```

## Key Pages

### Home Page (/)
- Catalog cards grid
- Recent highlights showcase
- Hero banner with CTA buttons

### Watch Page (/watch/[fileId])
- Video.js HLS player
- Hand timeline with markers
- Hand list sidebar
- Selected hand details

### Catalog Page (/catalogs/[id])
- Tournament cards grid
- Breadcrumb navigation
- Tournament metadata

## API Integration

All API calls are in `lib/api/ott.ts`:

```typescript
import { fetchCatalogs, fetchFile, fetchStreamInfo } from '@/lib/api/ott';

// Example usage
const catalogs = await fetchCatalogs();
const file = await fetchFile('file-123');
const stream = await fetchStreamInfo('file-123');
```

## Components

### VideoPlayer
```tsx
import { VideoPlayer } from '@/components/player/VideoPlayer';

<VideoPlayer
  hlsUrl="/hls/video.mp4/master.m3u8"
  hands={hands}
  onTimeUpdate={(time) => console.log(time)}
  onHandChange={(hand) => console.log(hand)}
/>
```

### HandTimeline
```tsx
import { HandTimeline } from '@/components/player/HandTimeline';

<HandTimeline
  hands={hands}
  duration={3600}
  currentTime={120}
  currentHand={currentHand}
  onHandClick={(hand) => jumpToHand(hand)}
/>
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | `http://localhost:7000` | Backend API URL |
| `NEXT_PUBLIC_ENABLE_HIGHLIGHTS` | `true` | Show highlights section |
| `NEXT_PUBLIC_ENABLE_SEARCH` | `true` | Enable search feature |
| `NEXT_PUBLIC_ENABLE_PLAYER_STATS` | `true` | Enable player stats |

## Browser Support

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- Mobile browsers with HLS support

## Performance

- **Code Splitting**: Automatic route-based splitting
- **Image Optimization**: Next.js Image component
- **Lazy Loading**: Dynamic imports for heavy components
- **Standalone Build**: Minimal Docker image size

## TODO

- [ ] Search page implementation
- [ ] Highlights page with filters
- [ ] Players page with statistics
- [ ] Mobile responsive menu
- [ ] Keyboard shortcuts for video player
- [ ] Share link functionality
- [ ] Bookmarks/favorites

## Related

- Backend API: `backend/api/`
- Deployment: `docker-compose.ott.yml`
- PRD: `tasks/prds/PRD-0004-OTT-integrated-design.md`

## License

Internal use only
