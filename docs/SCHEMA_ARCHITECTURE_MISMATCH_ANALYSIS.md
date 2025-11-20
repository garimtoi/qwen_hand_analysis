# Schema-Architecture Mismatch Analysis 🔍

**Problem**: Firestore schema implementation differs from Pydantic data models
**Impact**: Potential runtime errors, data inconsistency, architecture confusion
**Date**: 2025-01-20
**Severity**: ⚠️ High (breaks future projects)

---

## 📋 Problem Summary

### Critical Issue Detected

**FirestoreWriter has TWO conflicting save methods**:

1. **`save_hand_dict()`** (lines 77-172)
   - Input: Dictionary (from Gemini API response)
   - Status: ✅ Latest implementation (Phase 6)
   - Schema: Dynamic dict-based

2. **`save_hand()`** (lines 174-244)
   - Input: Pydantic `Hand` object
   - Status: ❌ Legacy implementation (Phase 1-5)
   - Schema: References non-existent fields

### Undefined Field References

**File**: `backend/storage/firestore_writer.py:217-231`

```python
# ❌ BROKEN - These fields DON'T EXIST in Hand schema
'timestamps': {
    'flop': hand.flop_timestamp,    # ❌ AttributeError
    'turn': hand.turn_timestamp,    # ❌ AttributeError
    'river': hand.river_timestamp   # ❌ AttributeError
},
'players_count': hand.players_count or 0,  # ❌ AttributeError
```

**But** `Hand` schema (`backend/models/schemas.py:92-130`) defines:
```python
class Hand(BaseModel):
    hand_number: int
    start_sec: float
    end_sec: float

    # ✅ EXISTS
    board_cards: List[str] = []
    flop: Optional[StreetCards] = None   # NOT flop_timestamp!
    turn: Optional[StreetCards] = None   # NOT turn_timestamp!
    river: Optional[StreetCards] = None  # NOT river_timestamp!

    players: List[Player] = []           # NOT players_count!
    pot_size_bb: Optional[float] = None
    winner: Optional[str] = None
    # ... NO flop_timestamp, turn_timestamp, river_timestamp
```

---

## 🔍 Root Cause Analysis

### Timeline of Architecture Changes

#### Phase 1-5: Pydantic-Based (Old)
```
Gemini API → Parse → Pydantic Hand → save_hand() → Firestore
```

**Schema**: `backend/models/schemas.py`
- `Hand`, `Player`, `PlayerAction` Pydantic models
- Structured, typed, validated

#### Phase 6: Dict-Based (New)
```
Gemini API → Parse → Dict → save_hand_dict() → Firestore
```

**Schema**: Dynamic dictionaries
- No Pydantic validation
- Direct from Gemini response
- Flexible but untyped

### Why Two Methods Exist?

**Hypothesis**:
1. Phase 1-5 used Pydantic models for JSONL storage
2. Phase 6 added Firestore with dict-based approach
3. Old `save_hand()` method kept for backward compatibility
4. **But never updated** to match actual `Hand` schema

---

## 📊 Schema Comparison

### Pydantic Hand Schema (Actual)

**File**: `backend/models/schemas.py:92-130`

```python
class Hand(BaseModel):
    # ✅ EXISTS
    hand_number: int
    start_sec: float
    end_sec: float
    duration_sec: Optional[float] = None

    board_cards: List[str] = []
    flop: Optional[StreetCards] = None       # Object, not timestamp!
    turn: Optional[StreetCards] = None
    river: Optional[StreetCards] = None

    players: List[Player] = []               # List, not count!
    pot_size_bb: Optional[float] = None
    winner: Optional[str] = None
    win_method: Optional[WinMethod] = None

    tags: List[str] = []
    confidence: float = 0.0
    raw_text: Optional[str] = None

    # ❌ MISSING
    # flop_timestamp: ???
    # turn_timestamp: ???
    # river_timestamp: ???
    # players_count: ???
```

### Firestore Expected Schema (from save_hand)

**File**: `backend/storage/firestore_writer.py:202-244`

```python
hand_data = {
    'hand_id': hand_id,
    'video_id': video_id,
    'hand_number': hand.hand_number,        # ✅ EXISTS
    'start_sec': hand.start_sec,            # ✅ EXISTS
    'end_sec': hand.end_sec,                # ✅ EXISTS
    'board_cards': hand.board_cards,        # ✅ EXISTS

    'timestamps': {
        'flop': hand.flop_timestamp,        # ❌ UNDEFINED
        'turn': hand.turn_timestamp,        # ❌ UNDEFINED
        'river': hand.river_timestamp       # ❌ UNDEFINED
    },

    'pot_size_bb': hand.pot_size_bb,        # ✅ EXISTS
    'pot_size_chips': pot_size_chips,       # ✅ COMPUTED

    'winner': hand.winner,                  # ✅ EXISTS
    'win_method': hand.win_method,          # ✅ EXISTS
    'players_count': hand.players_count,    # ❌ UNDEFINED (should be len(players))
    'confidence': hand.confidence,          # ✅ EXISTS
}
```

### Firestore Actual Schema (from save_hand_dict)

**File**: `backend/storage/firestore_writer.py:106-130`

```python
hand_data = {
    'hand_id': hand_id,
    'video_id': video_id,
    'tournament_id': video_id.split('_')[0],
    'hand_number': hand_dict.get('hand_number'),
    'start_sec': hand_dict.get('start_sec'),
    'end_sec': hand_dict.get('end_sec'),
    'duration_sec': hand_dict.get('duration_sec'),
    'board_cards': hand_dict.get('board_cards', []),

    # ✅ CORRECT - Uses BB & Chips
    'pot_bb': pot_bb,
    'pot_chips': pot_chips,

    'winner': hand_dict.get('winner'),
    'win_method': hand_dict.get('win_method'),

    # ✅ CORRECT - Computes from players list
    'players_count': hand_dict.get('players_count') or len(hand_dict.get('players', [])),

    'confidence': hand_dict.get('confidence', 1.0),
    'validation_errors_count': hand_dict.get('validation_errors_count', 0),
    'validation_warnings_count': hand_dict.get('validation_warnings_count', 0),
    'tags': hand_dict.get('tags', []),
    'summary': summary,
    'embedding': embedding,
}

# ❌ NO timestamps field!
# ❌ NO flop_timestamp, turn_timestamp, river_timestamp!
```

---

## 🚨 Impact Analysis

### Immediate Risks

#### 1. Runtime Errors (AttributeError)
```python
# If anyone calls save_hand() with a Hand object:
>>> hand = Hand(hand_number=1, start_sec=0.0, end_sec=10.0, ...)
>>> firestore_writer.save_hand(hand, "h001", "video_001", big_blind=100)
AttributeError: 'Hand' object has no attribute 'flop_timestamp'
```

#### 2. Data Inconsistency
```
save_hand_dict() → Firestore:
  pot_bb, pot_chips, players_count (computed)

save_hand() → Firestore:
  pot_size_bb, pot_size_chips, players_count (from undefined field)

→ Different field names! (pot_bb vs pot_size_bb)
```

#### 3. Architecture Confusion
```
✅ API uses save_hand_dict() (Phase 6)
❌ Tests may use save_hand() (Phase 1-5)
❌ Documentation references old schema
→ Future developers confused about which method to use
```

### Future Project Risks

#### Risk 1: Copy-Paste Errors
```python
# Developer copies save_hand() to new project
def new_save_function(hand: Hand):
    data = {
        'timestamp': hand.flop_timestamp  # ❌ CRASHES!
    }
```

#### Risk 2: Schema Migration Failures
```
Old: pot_size_bb, pot_size_chips
New: pot_bb, pot_chips

→ Migration scripts break
→ API queries fail (field name mismatch)
```

#### Risk 3: Documentation Drift
```
Docs say: "Use Hand.flop_timestamp"
Reality: Hand has no flop_timestamp
→ Developers waste hours debugging
```

---

## 🔧 Solutions

### Solution 1: Remove Legacy save_hand() ⭐ (Recommended)

**Why**:
- Not used in current codebase (API uses `save_hand_dict()`)
- Contains bugs (undefined field references)
- Causes confusion

**Action**:
```python
# backend/storage/firestore_writer.py

# ❌ DELETE this method entirely
def save_hand(self, hand: Hand, ...):
    # ... REMOVE ALL 70 LINES ...
    pass

# ✅ KEEP only save_hand_dict()
def save_hand_dict(self, hand_dict: Dict, ...):
    # ... CURRENT IMPLEMENTATION ...
```

**Benefits**:
- ✅ Removes conflicting schema
- ✅ Single source of truth
- ✅ No AttributeError risk

---

### Solution 2: Fix save_hand() to Match Schema

**If backward compatibility needed**:

```python
def save_hand(self, hand: Hand, hand_id: str, video_id: str, big_blind: int, ...):
    """Updated to match actual Hand schema"""

    doc_ref = self.db.collection('hands').document(hand_id)

    # ✅ FIX: Compute timestamps from StreetCards objects
    timestamps = {}
    if hand.flop:
        timestamps['flop'] = hand.flop.timestamp_sec
    if hand.turn:
        timestamps['turn'] = hand.turn.timestamp_sec
    if hand.river:
        timestamps['river'] = hand.river.timestamp_sec

    # ✅ FIX: Compute players_count from list
    players_count = len(hand.players)

    # ✅ FIX: Use pot_bb (not pot_size_bb) for consistency
    pot_bb = hand.pot_size_bb
    pot_chips = int(pot_bb * big_blind) if pot_bb is not None else None

    hand_data = {
        'hand_id': hand_id,
        'video_id': video_id,
        'hand_number': hand.hand_number,
        'start_sec': hand.start_sec,
        'end_sec': hand.end_sec,
        'duration_sec': hand.duration_sec or (hand.end_sec - hand.start_sec),
        'board_cards': hand.board_cards,

        # ✅ FIXED: Extracted from StreetCards
        'timestamps': timestamps if timestamps else None,

        # ✅ FIXED: Use pot_bb for consistency with save_hand_dict
        'pot_bb': pot_bb,
        'pot_chips': pot_chips,

        'winner': hand.winner,
        'win_method': hand.win_method.value if hand.win_method else None,

        # ✅ FIXED: Computed from players list
        'players_count': players_count,

        'confidence': hand.confidence,
        'tags': hand.tags,
        'created_at': firestore.SERVER_TIMESTAMP,
        'updated_at': firestore.SERVER_TIMESTAMP
    }

    # Remove None values
    hand_data = {k: v for k, v in hand_data.items() if v is not None}

    doc_ref.set(hand_data)

    # Players subcollection
    players_ref = doc_ref.collection('players')
    for i, player in enumerate(hand.players):
        player_id = f"{hand_id}_p{i}"
        player_data = {
            'player_id': player_id,
            'player_name': player.name,
            'seat': player.seat_no,
            'hole_cards': player.hole_cards or [],
            'stack_before': int(player.starting_stack_bb * big_blind) if player.starting_stack_bb else None,
            'stack_after': int(player.ending_stack_bb * big_blind) if player.ending_stack_bb else None,
            'is_winner': player.is_winner,
        }
        player_data = {k: v for k, v in player_data.items() if v is not None}
        players_ref.document(player_id).set(player_data)

    # Actions subcollection
    action_index = 0
    for player in hand.players:
        for action in player.actions:
            action_id = f"{hand_id}_a{action_index}"
            action_data = {
                'action_id': action_id,
                'action_index': action_index,
                'player_name': player.name,
                'seat': player.seat_no,
                'street': action.street.value,
                'action_type': action.action_type.value,
                'amount': int(action.amount_bb * big_blind) if action.amount_bb else None,
                'timestamp_sec': action.timestamp_sec
            }
            action_data = {k: v for k, v in action_data.items() if v is not None}
            doc_ref.collection('actions').document(action_id).set(action_data)
            action_index += 1
```

---

### Solution 3: Deprecate Pydantic Models Entirely

**For Phase 6+**: Use dict-based approach exclusively

**Benefits**:
- ✅ No schema drift
- ✅ Flexible for Gemini API changes
- ✅ Simpler code

**Drawbacks**:
- ❌ No type validation
- ❌ No IDE autocomplete
- ❌ Runtime errors possible

---

## 🎯 Recommended Action Plan

### Immediate (Phase 6 cleanup)

1. **Remove `save_hand()` method** ⭐
   ```bash
   # Edit: backend/storage/firestore_writer.py
   # Delete lines 174-280 (save_hand method)
   ```

2. **Update tests to use `save_hand_dict()`**
   ```bash
   grep -r "save_hand(" tests/
   # Replace all with save_hand_dict()
   ```

3. **Document in CLAUDE.md**
   ```markdown
   ## Firestore Storage

   **Primary Method**: `save_hand_dict()` (dict-based)
   **Deprecated**: `save_hand()` (removed in Phase 6)

   Always use `save_hand_dict()` for new code.
   ```

### Short-term (Phase 7 prep)

1. **Create schema migration guide**
   - Document pot_size_bb → pot_bb change
   - Document timestamp extraction process
   - Provide conversion utilities

2. **Add type hints to dict-based approach**
   ```python
   from typing import TypedDict

   class HandDict(TypedDict, total=False):
       hand_id: str
       video_id: str
       hand_number: int
       pot_bb: float
       # ...
   ```

3. **Write integration tests**
   - Test save_hand_dict() with real Gemini responses
   - Verify Firestore schema consistency
   - Check subcollection creation

### Long-term (Phase 8+)

1. **Consider Pydantic v2 for validation**
   ```python
   # Keep dict-based, add validation layer
   hand_dict = parse_gemini_response(...)
   validated = HandDict.model_validate(hand_dict)  # Optional
   firestore_writer.save_hand_dict(hand_dict)
   ```

2. **Schema versioning in Firestore**
   ```python
   hand_data = {
       'schema_version': 'v2.0',
       'pot_bb': pot_bb,  # Not pot_size_bb
       # ...
   }
   ```

---

## 📚 Documentation Updates Needed

### 1. CLAUDE.md
```markdown
## Firestore Schema (Phase 6+)

**Primary Storage Method**: `save_hand_dict()` (dict-based)
**Deprecated Methods**: `save_hand()` (removed)

### Field Naming Conventions
- **Pot Size**: `pot_bb`, `pot_chips` (NOT pot_size_bb)
- **Players**: `players_count` (computed from list length)
- **Timestamps**: No separate timestamp fields (use StreetCards)
```

### 2. FIRESTORE_SCHEMA_DESIGN.md (Create)
```markdown
# Firestore Schema Design (v2.0)

## Collections

### hands/{hand_id}
- hand_id: string
- video_id: string
- pot_bb: number
- pot_chips: number (computed: pot_bb * big_blind)
- players_count: number (computed: len(players))
- timestamps: NOT USED (legacy)

### hands/{hand_id}/players/{player_id}
- player_name: string
- stack_before: number (in chips)
- stack_after: number (in chips)

### hands/{hand_id}/actions/{action_id}
- action_index: number
- player_name: string
- action_type: string
- amount: number (in chips)
```

### 3. API Documentation
```markdown
## POST /api/analyze

Returns: JSON with hand data

Schema: Uses `save_hand_dict()` internally
Fields: pot_bb, pot_chips, players_count
```

---

## 🧪 Verification Checklist

After implementing solution:

- [ ] `save_hand()` method removed
- [ ] Tests updated to use `save_hand_dict()`
- [ ] No references to `hand.flop_timestamp`
- [ ] No references to `hand.players_count`
- [ ] Firestore queries use `pot_bb` (not `pot_size_bb`)
- [ ] Documentation updated
- [ ] Schema versioning added (optional)

---

## 📖 Related Issues

- Phase 6 Firestore implementation (commit eb5f56d)
- Frontend API integration (commit 6b16a6d)
- JSONL to Firestore migration scripts

---

**Last Updated**: 2025-01-20
**Status**: ⚠️ Critical - Action Required
**Impact**: High (breaks future projects)
**Recommended Solution**: Remove `save_hand()` method
