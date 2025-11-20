# Frontend Routing Issues Fix Guide

**Problem**: React Router warnings and missing route errors
**Date**: 2025-01-20
**Framework**: Next.js 15 + React Router Dom

---

## 📋 Issues Encountered

### Issue 1: Missing Route `/search`

**Error**:
```
No routes matched location "/search"
```

**Root Cause**:
- User manually typed `/search` in browser
- OR Link/Button pointing to undefined route
- No `app/search/page.tsx` file exists

**Impact**: 404-like behavior, no proper error page shown

---

### Issue 2: React Router Future Flag Warnings

**Warning 1: `v7_startTransition`**:
```
⚠️ React Router Future Flag Warning: React Router will begin wrapping state updates
in `React.startTransition` in v7. You can use the `v7_startTransition` future flag
to opt-in early.
```

**Warning 2: `v7_relativeSplatPath`**:
```
⚠️ React Router Future Flag Warning: Relative route resolution within Splat routes
is changing in v7. You can use the `v7_relativeSplatPath` future flag to opt-in early.
```

**Root Cause**:
- React Router Dom preparing for v7 changes
- Future flags not enabled in router configuration
- Warnings indicate upcoming breaking changes

**Impact**: No functional issues, but console warnings clutter development experience

---

## 🔧 Solution

### Solution 1A: Create `/search` Page (If Feature Needed)

If search functionality is planned, create the page:

**File**: `frontend/app/search/page.tsx`

```tsx
'use client'

import { useSearchParams } from 'next/navigation'
import { useState, useEffect } from 'react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Search as SearchIcon } from 'lucide-react'

export default function SearchPage() {
  const searchParams = useSearchParams()
  const [query, setQuery] = useState(searchParams.get('q') || '')
  const [results, setResults] = useState([])

  const handleSearch = async () => {
    // TODO: Implement search logic
    console.log('Searching for:', query)
  }

  return (
    <div className="container mx-auto py-8">
      <h1 className="text-3xl font-bold mb-6">영상 검색</h1>

      <div className="flex gap-2 mb-6">
        <Input
          placeholder="영상 검색..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
        />
        <Button onClick={handleSearch}>
          <SearchIcon className="h-4 w-4 mr-2" />
          검색
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>검색 결과</CardTitle>
        </CardHeader>
        <CardContent>
          {results.length === 0 ? (
            <p className="text-muted-foreground">검색 결과가 없습니다.</p>
          ) : (
            <div>TODO: Display results</div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
```

---

### Solution 1B: Add Custom 404 Page (Recommended)

Create a catch-all not-found page:

**File**: `frontend/app/not-found.tsx`

```tsx
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Home, ArrowLeft } from 'lucide-react'

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <Card className="max-w-md w-full">
        <CardHeader>
          <CardTitle className="text-3xl">404 - 페이지를 찾을 수 없습니다</CardTitle>
          <CardDescription>
            요청하신 페이지가 존재하지 않거나 이동되었습니다.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex gap-4">
          <Link href="/">
            <Button variant="default" className="gap-2">
              <Home className="h-4 w-4" />
              홈으로
            </Button>
          </Link>
          <Button variant="outline" onClick={() => window.history.back()} className="gap-2">
            <ArrowLeft className="h-4 w-4" />
            뒤로 가기
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
```

**Auto-invoked**: Next.js automatically shows this for unmatched routes

---

### Solution 2: Enable React Router Future Flags

**Note**: Next.js 15 uses App Router (NOT React Router Dom for routing). These warnings come from `react-router-dom` package if imported elsewhere.

#### Check if React Router is Actually Used

```bash
# Search for react-router-dom usage
grep -r "react-router-dom" frontend/
```

#### If Found: Enable Future Flags

**File**: `frontend/app/providers.tsx` (or where Router is configured)

```tsx
'use client'

import { BrowserRouter } from 'react-router-dom'

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <BrowserRouter
      future={{
        v7_startTransition: true,        // ✅ Enable automatic startTransition
        v7_relativeSplatPath: true,      // ✅ Enable new splat route behavior
      }}
    >
      {children}
    </BrowserRouter>
  )
}
```

#### If NOT Found: Remove Unused Dependency

```bash
# Remove react-router-dom if not used
npm uninstall react-router-dom

# Or check if accidentally imported
grep -r "from 'react-router-dom'" frontend/
```

**Next.js 15 uses**:
- `next/navigation` (NOT `react-router-dom`)
- `useRouter`, `usePathname`, `useSearchParams` from `next/navigation`

---

## ✅ Verification

### Test 1: Check 404 Page

```bash
# Start dev server
npm run dev

# Visit non-existent route in browser
http://localhost:3000/search
http://localhost:3000/nonexistent
```

**Expected**: Custom 404 page or search page

### Test 2: Check Console Warnings

1. Open browser DevTools console
2. Navigate through app pages
3. Check for React Router warnings

**Expected**: No warnings after future flags enabled

### Test 3: Check Navigation

```bash
# Test all valid routes
http://localhost:3000/              # Home
http://localhost:3000/videos        # GCS Videos
http://localhost:3000/queue         # Batch Queue
http://localhost:3000/dashboard     # Dashboard
```

**Expected**: All routes work without console errors

---

## 🚨 Common Mistakes

### ❌ Wrong: Mixing Next.js Router with React Router

```tsx
// Wrong - Don't mix routers!
import { useNavigate } from 'react-router-dom'  // ❌
import { useRouter } from 'next/navigation'     // ✅

function MyComponent() {
  const navigate = useNavigate()  // ❌ React Router
  navigate('/videos')
}
```

### ✅ Correct: Use Next.js Navigation Only

```tsx
// Correct - Next.js only
import { useRouter } from 'next/navigation'

function MyComponent() {
  const router = useRouter()
  router.push('/videos')  // ✅
}
```

---

### ❌ Wrong: Creating Routes Outside `app/` Directory

```
frontend/
  pages/           # ❌ Old Next.js Pages Router
    search.tsx
  app/             # ✅ New Next.js App Router
    page.tsx
```

### ✅ Correct: App Router Structure

```
frontend/
  app/
    search/        # ✅ Correct location
      page.tsx
    not-found.tsx  # ✅ Custom 404
```

---

## 📊 Next.js 15 vs React Router Comparison

| Feature | Next.js 15 App Router | React Router Dom |
|---------|----------------------|------------------|
| **File-based routing** | ✅ `app/*/page.tsx` | ❌ Manual routes |
| **Nested layouts** | ✅ `layout.tsx` | ⚠️ Manual nesting |
| **Server Components** | ✅ Default | ❌ Client-only |
| **Streaming SSR** | ✅ Built-in | ❌ Not supported |
| **404 handling** | ✅ `not-found.tsx` | ⚠️ Manual fallback |
| **Loading states** | ✅ `loading.tsx` | ⚠️ Manual Suspense |

**Recommendation**: Use Next.js App Router exclusively, remove `react-router-dom` if not needed

---

## 🔍 Debugging Steps

### 1. Check Current Routes

```bash
# List all Next.js routes
find frontend/app -name "page.tsx" -o -name "layout.tsx"
```

### 2. Check for React Router Usage

```bash
# Search for react-router-dom imports
grep -r "react-router-dom" frontend/

# Check package.json
cat frontend/package.json | grep "react-router"
```

### 3. Check Browser Console

```javascript
// In browser console
console.log(window.location.pathname)  // Current route
console.log(document.querySelectorAll('a[href]'))  // All links
```

### 4. Check Next.js Routing Config

```bash
# Check next.config.js
cat frontend/next.config.js

# Check middleware.ts if exists
cat frontend/middleware.ts
```

---

## 🎯 Quick Fix Checklist

- [ ] Create `app/not-found.tsx` for 404 handling
- [ ] Check if `react-router-dom` is actually used
- [ ] If used: Enable v7 future flags
- [ ] If not used: Remove from `package.json`
- [ ] Verify all `<Link>` hrefs point to valid routes
- [ ] Test all navigation paths
- [ ] Check browser console for remaining warnings

---

## 💡 Prevention

### For New Routes

1. **Always create in `app/` directory**:
   ```
   app/
     new-feature/
       page.tsx      # ✅ Route handler
       layout.tsx    # ✅ Optional layout
       loading.tsx   # ✅ Optional loading state
   ```

2. **Use Next.js navigation hooks**:
   ```tsx
   import { useRouter, usePathname } from 'next/navigation'
   ```

3. **Never mix routing libraries**:
   ```
   ✅ next/navigation
   ❌ react-router-dom
   ❌ react-router
   ```

### Code Review Checklist

- [ ] All routes in `app/` directory?
- [ ] Using `next/navigation` imports?
- [ ] No `react-router-dom` imports?
- [ ] All `<Link>` hrefs valid?
- [ ] `not-found.tsx` exists?
- [ ] No console warnings in dev mode?

---

## 📚 Reference Links

- [Next.js App Router Docs](https://nextjs.org/docs/app)
- [Next.js 404 Handling](https://nextjs.org/docs/app/api-reference/file-conventions/not-found)
- [React Router v7 Migration](https://reactrouter.com/en/main/upgrading/v7)
- [Next.js Navigation](https://nextjs.org/docs/app/building-your-application/routing/linking-and-navigating)

---

## 🎓 Related Issues

### Issue 1: Console Warnings Not Cleared

**Problem**: Future flags enabled but warnings persist

**Solution**: Restart dev server
```bash
npm run dev -- --reset-cache
```

### Issue 2: 404 Page Not Showing

**Problem**: `not-found.tsx` created but not working

**Solution**: Check file location (must be in `app/not-found.tsx`)

### Issue 3: Search Page Not Accessible

**Problem**: Created `app/search/page.tsx` but still 404

**Solution**: Clear `.next` cache
```bash
rm -rf .next
npm run dev
```

---

**Last Updated**: 2025-01-20
**Status**: Solution Documented ✅
**Framework**: Next.js 15.1.3
