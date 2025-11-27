# Player Components

Video.js-based poker video player with integrated hand timeline and analysis panel.

## Components

### VideoPlayer

HLS video player with Netflix-style dark theme and keyboard controls.

**Features:**
- HLS streaming support via Video.js
- Adaptive bitrate quality selection
- Netflix-style dark theme (#141414 background)
- Comprehensive keyboard shortcuts
- Auto-detection of current hand based on playback time
- Smooth seeking and playback controls

**Props:**
```typescript
interface VideoPlayerProps {
  hlsUrl: string;                                // HLS manifest URL
  hands?: HandTimecode[];                        // Optional hand data for timeline sync
  onTimeUpdate?: (currentTime: number) => void;  // Time update callback
  onHandChange?: (hand: HandTimecode | null) => void; // Hand change callback
  autoplay?: boolean;                            // Auto-start playback
  className?: string;                            // Additional CSS classes
}
```

**Keyboard Shortcuts:**
- `Space` / `K` - Play/Pause
- `←` / `→` - Seek ±5 seconds
- `J` / `L` - Seek ±10 seconds
- `↑` / `↓` - Volume ±10%
- `F` - Toggle fullscreen
- `M` - Toggle mute
- `,` / `.` - Frame step (when paused)
- `0` / `Home` - Jump to start
- `End` - Jump to end

**Usage:**
```tsx
import { VideoPlayer } from '@/components/player';

<VideoPlayer
  hlsUrl="https://example.com/video.m3u8"
  hands={handsData}
  onTimeUpdate={(time) => setCurrentTime(time)}
  onHandChange={(hand) => setCurrentHand(hand)}
/>
```

---

### HandTimeline

Interactive horizontal timeline showing hand markers with hover tooltips.

**Features:**
- Color-coded markers by hand importance:
  - Red (80%+): Epic hands
  - Yellow (70%+): Highlights
  - Orange: All-in hands
  - Purple: Big pots (100+ BB)
  - Green: Standard hands
- Hover tooltips with hand summary
- Click to seek to hand
- Current position indicator
- Visual legend

**Props:**
```typescript
interface HandTimelineProps {
  hands: HandTimecode[];                     // Hand data array
  duration: number;                          // Video duration in seconds
  currentTime: number;                       // Current playback time
  currentHand: HandTimecode | null;          // Currently active hand
  onHandClick: (hand: HandTimecode) => void; // Hand click callback
}
```

**Usage:**
```tsx
import { HandTimeline } from '@/components/player';

<HandTimeline
  hands={hands}
  duration={videoInfo.duration_sec}
  currentTime={currentTime}
  currentHand={currentHand}
  onHandClick={(hand) => jumpToHand(hand)}
/>
```

---

### HandInfoPanel

Side panel displaying current hand details with live updates.

**Features:**
- Winner and pot size display
- Player list with avatars
- Board cards visualization
- Cards shown (hole cards)
- Action badges (All-In, Showdown, tags)
- Hand progress indicator
- Auto-highlights current street (preflop/flop/turn/river)
- Empty state for no hand selected

**Props:**
```typescript
interface HandInfoPanelProps {
  hand: HandTimecode | null;  // Current hand data
  currentTime: number;        // Current video time
  isLoading?: boolean;        // Loading state
  className?: string;         // Additional CSS classes
}
```

**Usage:**
```tsx
import { HandInfoPanel } from '@/components/player';

<HandInfoPanel
  hand={currentHand}
  currentTime={currentTime}
  isLoading={handsLoading}
/>
```

---

## Watch Page Integration

The `/watch/[fileId]` page combines all three components:

```tsx
import dynamicImport from 'next/dynamic';

// Dynamic imports to avoid SSR issues with Video.js
const VideoPlayer = dynamicImport(
  () => import('@/components/player/VideoPlayer').then((mod) => mod.VideoPlayer),
  { ssr: false }
);

const HandTimeline = dynamicImport(
  () => import('@/components/player/HandTimeline').then((mod) => mod.HandTimeline),
  { ssr: false }
);

const HandInfoPanel = dynamicImport(
  () => import('@/components/player/HandInfoPanel').then((mod) => mod.HandInfoPanel),
  { ssr: false }
);

function WatchPage() {
  const [currentTime, setCurrentTime] = useState(0);
  const [currentHand, setCurrentHand] = useState<HandTimecode | null>(null);

  return (
    <div>
      <VideoPlayer
        hlsUrl={streamInfo.hls_url}
        hands={hands}
        onTimeUpdate={setCurrentTime}
        onHandChange={setCurrentHand}
      />

      <HandTimeline
        hands={hands}
        duration={streamInfo.duration_sec}
        currentTime={currentTime}
        currentHand={currentHand}
        onHandClick={(hand) => jumpToHand(hand)}
      />

      <HandInfoPanel
        hand={currentHand}
        currentTime={currentTime}
      />
    </div>
  );
}
```

---

## API Integration

The player components fetch data from OTT API endpoints:

**File Metadata:**
```typescript
GET /ott/files/{fileId}
```

**Stream Info:**
```typescript
GET /ott/files/{fileId}/stream
// Returns: { hls_url, duration_sec, resolution }
```

**Hand Timeline:**
```typescript
GET /ott/files/{fileId}/hands
// Returns: HandTimecode[]
```

---

## Styling

Components use Tailwind CSS with Netflix-inspired dark theme:
- Background: `#141414`
- Secondary: `#181818`
- Borders: `#1f1f1f` / `rgba(255,255,255,0.1)`
- Accent: `#e50914` (Netflix red)

Video.js theme is customized via scoped styles in `VideoPlayer.tsx`.

---

## Performance

**Optimizations:**
- Dynamic imports to avoid SSR hydration issues
- Video.js lazy loading
- React hooks for efficient re-renders
- Debounced time updates
- Tooltip positioning via fixed positioning (no layout thrashing)

**Bundle Impact:**
- Video.js: ~250KB gzipped
- Components: ~15KB total

---

## Accessibility

**ARIA Labels:**
- Hand markers have `aria-label` with hand number
- Keyboard shortcuts documented in UI
- Focus indicators on interactive elements

**Keyboard Navigation:**
- All controls accessible via keyboard
- Tab order follows visual hierarchy

**Screen Readers:**
- Semantic HTML structure
- Descriptive labels for all interactive elements

---

## Browser Support

**Required:**
- Modern browsers with HLS support (Safari) or MSE (Chrome, Firefox, Edge)
- ES6+ support
- CSS Grid and Flexbox

**Tested On:**
- Chrome 120+
- Firefox 121+
- Safari 17+
- Edge 120+

---

## Dependencies

```json
{
  "video.js": "^8.10.0",
  "@videojs/http-streaming": "^3.12.0",
  "@types/video.js": "^7.3.58",
  "react": "^18.3.1",
  "next": "15.0.3",
  "lucide-react": "^0.309.0"
}
```

---

## Known Issues

1. **Safari autoplay**: May require user interaction before playing with sound
2. **Mobile fullscreen**: iOS requires native controls for fullscreen
3. **SSR**: Must use dynamic imports with `ssr: false`

---

## Future Enhancements

- [ ] Picture-in-Picture support
- [ ] Chromecast integration
- [ ] Download options
- [ ] Clip creation from timeline selection
- [ ] Multi-angle camera switching
- [ ] AI commentary overlay
- [ ] Real-time chat/reactions
- [ ] Playback statistics (watch time, replay counts)
