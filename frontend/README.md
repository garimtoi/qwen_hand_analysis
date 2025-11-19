# Poker Video Analyzer - Frontend

Next.js 15 기반 프론트엔드 애플리케이션

## Tech Stack

- **Framework**: Next.js 15 (App Router)
- **UI**: React 19 + TailwindCSS + shadcn/ui
- **State**: Zustand + React Query
- **Video**: Video.js
- **Forms**: React Hook Form + Zod
- **Charts**: Recharts

## Getting Started

### Prerequisites

- Node.js 18+
- Backend API running on http://localhost:8000

### Installation

```bash
# Install dependencies
npm install

# Set up environment variables
cp .env.example .env.local
# Edit .env.local with your API URL

# Run development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

## Project Structure

```
frontend/
├── app/                    # Next.js App Router
│   ├── layout.tsx         # Root layout
│   ├── page.tsx           # Landing page
│   ├── upload/            # Upload page
│   ├── videos/            # Videos list page
│   └── videos/[id]/       # Video detail page
├── components/
│   ├── ui/                # shadcn/ui components
│   ├── features/          # Feature-specific components
│   │   ├── upload/
│   │   ├── analysis/
│   │   ├── hands/
│   │   └── charts/
│   ├── layout/            # Layout components
│   └── shared/            # Shared components
├── lib/
│   ├── api/               # API client
│   ├── hooks/             # Custom hooks
│   └── types/             # TypeScript types
└── store/                 # Zustand stores
```

## Available Scripts

```bash
npm run dev      # Development server
npm run build    # Production build
npm run start    # Production server
npm run lint     # Run ESLint
npm run format   # Format with Prettier
```

## Features

- 영상 업로드 (드래그 앤 드롭)
- AI 분석 실시간 진행 상황 (WebSocket)
- 인터랙티브 비디오 플레이어
- 핸드 타임라인 시각화
- 핸드별 상세 정보 조회

## API Integration

Backend API: http://localhost:8000

Endpoints:
- `POST /api/upload` - 영상 업로드
- `GET /api/videos` - 영상 목록
- `GET /api/videos/{id}` - 영상 상세
- `GET /api/hands/{video_id}` - 핸드 데이터
- `WS /ws/progress/{job_id}` - 실시간 진행 상황

## Environment Variables

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```
