# Player Components Visual Guide

## Layout Structure

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ Header: Back Button                                        [Hide/Show Info]     │
└─────────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────┬──────────────────────────────────────┐
│                                          │                                      │
│         VideoPlayer Component            │      HandInfoPanel Component         │
│  (Video.js with Netflix Dark Theme)      │      (Current Hand Details)          │
│                                          │                                      │
│  ┌────────────────────────────────────┐  │  ┌────────────────────────────────┐  │
│  │                                    │  │  │ Hand #42           ⭐ 85%      │  │
│  │                                    │  │  │ 1:25:30 - 1:27:45              │  │
│  │         [Play Button]              │  │  ├────────────────────────────────┤  │
│  │                                    │  │  │ Winner: Phil Ivey              │  │
│  │                                    │  │  │ Pot: 1,250 BB                  │  │
│  │                                    │  │  ├────────────────────────────────┤  │
│  └────────────────────────────────────┘  │  │ Players (6):                   │  │
│                                          │  │  • Phil Ivey        🏆          │  │
│  Control Bar:                            │  │  • Daniel Negreanu             │  │
│  [▶] [🔊] 1:25:30 / 3:45:00 [Speed] [⛶] │  │  • Tom Dwan                    │  │
│                                          │  │  ...                           │  │
├──────────────────────────────────────────┤  ├────────────────────────────────┤  │
│                                          │  │ Board:                         │  │
│      HandTimeline Component              │  │  [A♠] [K♥] [Q♦] [J♣] [10♠]    │  │
│  ┌────────────────────────────────────┐  │  ├────────────────────────────────┤  │
│  │▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░│  │  │ Tags:                          │  │
│  │  ⚫⚫  ⚫    ⚫⚫  ⚫       ⚫       │  │  │ [All-In] [Showdown] [Bluff]    │  │
│  │  │          ▲                    │  │  ├────────────────────────────────┤  │
│  │  Current   Active Hand           │  │  │ Hand Progress:                 │  │
│  │  0:35      1:25:30      3:45:00  │  │  │ ████████░░░░░░░░░░░░░░         │  │
│  └────────────────────────────────────┘  │  │ Preflop Flop Turn River        │  │
│                                          │  └────────────────────────────────┘  │
│  Legend:                                 │                                      │
│  🔴 Epic  🟡 Highlight  🟠 All-In       │                                      │
│  🟣 Big Pot  🟢 Standard                │                                      │
│                                          │                                      │
├──────────────────────────────────────────┴──────────────────────────────────────┤
│ Video Info:                                                                     │
│ WSOP 2024 Main Event - Final Table - Day 3.mp4                                │
│ 🟢 1920x1080 • 3h 45m • 247 hands analyzed • 1,234 views                       │
│                                                                                 │
│ ▶ Keyboard Shortcuts                                                           │
│   Space: Play/Pause  ←/→: Seek ±5s  J/L: Seek ±10s  ↑/↓: Volume  F: Fullscreen│
└─────────────────────────────────────────────────────────────────────────────────┘
```

## Color Scheme (Netflix-inspired)

```css
/* Main Colors */
Background:        #141414  (Dark charcoal)
Secondary BG:      #181818  (Slightly lighter)
Border:            #1f1f1f / rgba(255,255,255,0.1)
Accent Red:        #e50914  (Netflix red)
Text Primary:      #ffffff
Text Secondary:    #a0a0a0
Text Tertiary:     #808080

/* Hand Timeline Marker Colors */
Epic (80%+):       #ef4444  (red-500)
Highlight (70%+):  #eab308  (yellow-500)
All-In:            #f97316  (orange-500)
Big Pot (100+BB):  #a855f7  (purple-500)
Standard:          #22c55e  (green-500)
```

## Component Interactions

```
User Action                   →   Result
─────────────────────────────────────────────────────────────────
Click hand marker             →   Video seeks to hand start
                                  HandInfoPanel updates
                                  Marker highlights with ring

Hover over marker             →   Tooltip appears above marker
                                  Shows: #, time, winner, pot

Video plays                   →   Timeline position indicator moves
                                  HandInfoPanel auto-updates
                                  Current hand highlights

Press Space/K                 →   Video pauses/plays

Press ←/→                     →   Video seeks ±5 seconds

Press J/L                     →   Video seeks ±10 seconds

Press F                       →   Enters/exits fullscreen

Click "Hide Hand Info"        →   HandInfoPanel collapses
                                  Video player expands to full width
```

## Responsive Breakpoints

```
Mobile (< 768px):
┌─────────────────────────────────┐
│ Header                          │
├─────────────────────────────────┤
│                                 │
│     VideoPlayer                 │
│     (Full width)                │
│                                 │
├─────────────────────────────────┤
│     HandTimeline                │
│     (Full width)                │
├─────────────────────────────────┤
│     HandInfoPanel               │
│     (Below video)               │
│                                 │
└─────────────────────────────────┘

Desktop (>= 1024px):
┌──────────────────────────────────────────────────────┐
│ Header                                               │
├────────────────────────────────┬─────────────────────┤
│                                │                     │
│     VideoPlayer (66%)          │  HandInfoPanel (33%)│
│                                │                     │
├────────────────────────────────┤                     │
│     HandTimeline               │                     │
│                                │                     │
└────────────────────────────────┴─────────────────────┘
```

## Hover States & Interactions

### Hand Marker (Timeline)
```
Default:     height: 28px, opacity: 1.0
Hover:       height: 36px, opacity: 1.0, z-index: 10
Active:      height: 36px, ring-2, shadow-lg
Transition:  200ms ease-in-out
```

### Tooltip (on marker hover)
```
Position:    Fixed, centered above marker
Transform:   translateX(-50%)
Animation:   fade-in + zoom-in-95, 150ms
Border:      1px solid rgba(255,255,255,0.1)
Shadow:      shadow-2xl (large, soft)
```

### Video Controls
```
Play Button:    Red (#e50914), circular, center
Progress Bar:   Red (#e50914), 4px (8px on hover)
Volume:         Red (#e50914)
Menus:          Dark bg (rgba(0,0,0,0.95)), white text
```

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Watch Page                              │
│                                                                 │
│  1. Fetch Video Metadata    ───────►  GET /ott/files/{id}      │
│  2. Fetch Stream Info       ───────►  GET /ott/files/{id}/stream│
│  3. Fetch Hands Timeline    ───────►  GET /ott/files/{id}/hands │
│                                                                 │
│  ┌─────────────────────┐                                       │
│  │   State Manager     │                                       │
│  │  - currentTime      │◄───────── VideoPlayer.onTimeUpdate   │
│  │  - currentHand      │◄───────── VideoPlayer.onHandChange   │
│  │  - showInfoPanel    │◄───────── Toggle Button              │
│  └─────────────────────┘                                       │
│           │                                                     │
│           ├──────────────────┬──────────────────┬───────────── │
│           ▼                  ▼                  ▼              │
│  ┌────────────────┐  ┌──────────────┐  ┌─────────────────┐   │
│  │  VideoPlayer   │  │ HandTimeline │  │ HandInfoPanel   │   │
│  │  - hlsUrl      │  │ - hands[]    │  │ - currentHand   │   │
│  │  - hands[]     │  │ - duration   │  │ - currentTime   │   │
│  │  - onTimeUpdate│  │ - currentTime│  │                 │   │
│  │  - onHandChange│  │ - onHandClick│  │                 │   │
│  └────────────────┘  └──────────────┘  └─────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Accessibility Features

```
Keyboard Navigation:
✓ All controls accessible via keyboard
✓ Focus indicators visible
✓ Tab order follows visual hierarchy

ARIA Labels:
✓ Hand markers: aria-label="Hand #42"
✓ Buttons: descriptive labels
✓ Time displays: aria-live regions

Screen Reader Support:
✓ Semantic HTML structure
✓ Descriptive text for all actions
✓ Status updates announced
```

## Performance Characteristics

```
Initial Load:
- Video.js bundle: ~250KB gzipped
- Player components: ~15KB total
- First render: < 100ms (after Video.js loads)

Runtime:
- Time updates: 60fps (native Video.js)
- Tooltip render: < 16ms
- Hand detection: O(n) linear search, < 1ms
- Memory usage: ~50MB (Video.js buffer)

Network:
- HLS adaptive bitrate: 500Kbps - 8Mbps
- Segment downloads: 2-10 second chunks
- Cache-Control: max-age=31536000 (video segments)
```

## Browser-Specific Notes

```
Safari (macOS/iOS):
- Native HLS support (no extra libs needed)
- Fullscreen: native controls overlay
- Autoplay: requires user gesture for unmuted

Chrome/Firefox/Edge:
- HLS via Media Source Extensions (MSE)
- @videojs/http-streaming plugin handles playback
- Picture-in-Picture available

Mobile (iOS/Android):
- Touch gestures: tap to play/pause
- Swipe: volume/brightness (native OS)
- Landscape: auto-fullscreen option
```

---

**Visual Design Inspiration**: Netflix Video Player
**Color Palette**: Dark theme optimized for long viewing sessions
**Interaction Model**: Professional video editing software (frame-accurate seeking)
