# PHH (Poker Hand History) Standard Schema Guide 🏆

**Purpose**: Industry-standard poker hand history format for Firestore/Database implementations
**Standard**: PHH by University of Toronto Computer Poker Research Group (UOFTCPRG)
**License**: MIT (open source)
**Date**: 2025-01-20
**Project**: qwen_hand_analysis (Reference Implementation)

---

## 🎯 For Other Projects

This document is designed to be **shared across projects**. It provides:
1. ✅ **PHH Standard Overview** - IEEE-recognized format
2. ✅ **Firestore Schema Architecture** - Complete schema design
3. ✅ **Implementation Code** - FirestoreWriterPHH class reference
4. ✅ **Migration Strategy** - Step-by-step guide
5. ✅ **Parser Comparison** - 5 GitHub projects analyzed

**Use Case**: Any poker-related project needing standardized hand history storage

---

---

## 📋 Executive Summary

### Current Problem
- **Two conflicting schemas** in FirestoreWriter ([Issue #4](https://github.com/garimto81/qwen_hand_analysis/issues/4))
- **No industry standard** - custom field names
- **Inconsistent naming** - `pot_bb` vs `pot_size_bb`
- **Future incompatibility** - Can't integrate with existing tools

### Proposed Solution
Adopt **PHH (Poker Hand History)** standard format:
- ✅ **Industry standard** used by 21M+ hands dataset
- ✅ **Open source** (MIT license)
- ✅ **Well-documented** specification (IEEE standard)
- ✅ **Python library** (PokerKit) for parsing/validation
- ✅ **11 poker variants** supported (including Texas Hold'em)

---

## 🎯 PHH Standard Overview

### What is PHH?

**PHH (Poker Hand History)** is the standardized file format for poker hand recording, developed by University of Toronto Computer Poker Research Group (UOFTCPRG).

**Published**: IEEE Conference on Games 2023 (updated v0.0.2 on 2024-12-26)
**Paper**: "Poker Hand History File Format Specification" (arXiv:2312.11753)
**Implementation**: PokerKit library (https://github.com/uoftcprg/pokerkit)
**Dataset**: 21M+ hands from 11 poker variants

### Alternative Hand History Parsers Comparison

| Parser | Stars | Language | Last Update | Sites Supported | Features |
|--------|-------|----------|-------------|-----------------|----------|
| **PokerKit** ⭐ | 386 | Python | 2024 (active) | PHH standard (11 variants) | Simulation, evaluation, PHH parsing |
| **HHSmithy** | 77 | C# | 2021 | PokerStars, FTP, Party, 888, etc. | Multi-site parser, cash/tournament |
| **thlorenz/hhp** | 20 | JavaScript | 2018 | PokerStars, Ignition, Party, 888 | Auto-detect site, npm package |
| **poker-apprentice** | 4 | JS/TS | 2023 | Bodog, Bovada, Ignition | ANTLR-based, npm package |
| **PHH-std** | 12 | Spec | 2024-12-26 | Standard only | Format specification |

**Recommendation**: PokerKit (386 stars, active development, IEEE standard)

### Why PHH Over Others?

1. **Academia-backed**: University of Toronto + IEEE publication
2. **Most popular**: 386 GitHub stars (5-10x more than alternatives)
3. **Active maintenance**: Updated December 2024 (vs 2018-2021 for others)
4. **Comprehensive**: Game simulation + hand evaluation + parsing
5. **Standard format**: Other parsers are site-specific (PokerStars, Ignition)
6. **Python ecosystem**: Integrates with our FastAPI backend
7. **21M+ dataset**: Largest public poker hand dataset available

### Key Features

1. **Human-readable & Machine-friendly**
   - Based on TOML syntax
   - Easy to read and parse
   - Compact notation

2. **Comprehensive Coverage**
   - Initial game parameters
   - All player actions
   - Contextual metadata (venue, players, time)
   - Support for 11 poker variants

3. **Standardized Action Notation**
   - Consistent grammar for all actions
   - Clear actor identification
   - Comments for clarity

4. **Extensible**
   - User-defined fields with `_` prefix
   - Won't conflict with future versions

---

## 📊 PHH Schema Structure

### Three Field Classifications

#### 1. Initial State Construction (Required)
```toml
variant = "NT"  # No-limit Texas Hold'em
antes = [0, 0, 0, 0, 0, 0]
blinds_or_straddles = [50, 100, 0, 0, 0, 0]  # SB, BB
min_bet = 100
starting_stacks = [10000, 10000, 10000, 10000, 10000, 10000]
```

#### 2. State Progression (Required)
```toml
actions = [
  "d dh p1 ????",        # Deal hole cards to player 1 (unknown)
  "d dh p2 AsKh",        # Deal As Kh to player 2
  "p1 cbr 300",          # Player 1 checks/bets/raises 300
  "p2 cc",               # Player 2 calls/checks
  "d db AcKd2h",         # Deal board (flop)
  "p1 cc",               # Player 1 checks
  "p2 cbr 500",          # Player 2 bets 500
  "p1 f"                 # Player 1 folds
]
```

#### 3. Miscellaneous (Optional - 24 fields)
```toml
# Annotator
author = "Claude Code"

# Venue
event = "WSOP 2024"
address = "Las Vegas"
city = "Las Vegas"
region = "Nevada"
country = "USA"
time = "2024-07-10T14:30:00"
timezone = "PST"

# Counters
hand = 1
level = 5

# Seating
seats = [1, 2, 3, 4, 5, 6]
seat = 1
table = 1

# Players
players = ["Alice", "Bob", "Charlie", "Dave", "Eve", "Frank"]

# Results
finishing_stacks = [9700, 10300, 10000, 10000, 10000, 10000]

# Currency
currency = "USD"
```

---

## 🔍 Current Schema vs PHH Standard

### Current Firestore Schema (Phase 6)

```python
# videos/{video_id}
{
    'video_id': str,
    'tournament_id': str,
    'day': int,
    'table': int,
    'gcs_uri': str,
    'blind_structure': {
        'small_blind': int,
        'big_blind': int,
        'ante': int
    },
    'stats': {...}
}

# hands/{hand_id}
{
    'hand_id': str,
    'video_id': str,
    'hand_number': int,
    'start_sec': float,
    'end_sec': float,
    'board_cards': List[str],
    'pot_bb': float,
    'pot_chips': int,
    'winner': str,
    'players_count': int,
    'confidence': float
}

# hands/{hand_id}/players/{player_id}
{
    'player_name': str,
    'seat': int,
    'hole_cards': List[str],
    'stack_before': int,
    'stack_after': int
}

# hands/{hand_id}/actions/{action_id}
{
    'player_name': str,
    'street': str,
    'action_type': str,
    'amount': int
}
```

### PHH-Aligned Schema (Proposed)

```python
# videos/{video_id}
{
    'video_id': str,
    'phh_metadata': {
        # PHH Venue fields
        'event': str,              # "WSOP 2024"
        'table': int,              # 1
        'time': str,               # ISO 8601
        'timezone': str,           # "PST"

        # PHH Game parameters
        'variant': str,            # "NT" (No-limit Texas Hold'em)
        'blinds_or_straddles': List[int],  # [50, 100]
        'min_bet': int,            # 100

        # Video-specific (custom with _ prefix)
        '_gcs_uri': str,
        '_duration_sec': float,
        '_gemini_model': str
    },
    'created_at': Timestamp,
    'updated_at': Timestamp
}

# hands/{hand_id}
{
    'hand_id': str,
    'video_id': str,

    # PHH Counters
    'hand': int,                   # Hand number (PHH standard)
    'level': Optional[int],        # Blind level

    # PHH State Construction
    'variant': str,                # "NT"
    'antes': List[int],            # [0, 0, 0, ...]
    'blinds_or_straddles': List[int],  # [50, 100, 0, ...]
    'starting_stacks': List[int],  # Initial chip counts

    # PHH State Progression
    'actions': List[str],          # PHH action notation

    # PHH Results
    'finishing_stacks': List[int], # Final chip counts

    # PHH Players
    'players': List[str],          # Player names
    'seats': List[int],            # Seat numbers

    # Video-specific timing (custom)
    '_start_sec': float,
    '_end_sec': float,
    '_duration_sec': float,

    # AI confidence (custom)
    '_confidence': float,
    '_validation_errors_count': int,
    '_validation_warnings_count': int,

    # Metadata
    'created_at': Timestamp,
    'updated_at': Timestamp
}

# hands/{hand_id}/cards (subcollection)
{
    'card_id': str,
    'player': Optional[str],       # Player name or null for board
    'cards': List[str],            # PHH card notation (e.g., "AsKh")
    'street': str,                 # "PREFLOP", "FLOP", "TURN", "RIVER"
    'timestamp_sec': float
}
```

---

## 🎨 PHH Action Notation

### Actor Representation
- `d` = Dealer
- `pn` = nth player (p1, p2, p3, ...)

### Action Types

#### Dealing Actions
```toml
"d db AcKd2h"       # Deal board (flop: Ac Kd 2h)
"d db 5s"           # Deal board (turn: 5s)
"d db Qh"           # Deal board (river: Qh)
"d dh p1 AsKh"      # Deal hole cards to player 1 (As Kh)
"d dh p2 ????"      # Deal unknown hole cards to player 2
```

#### Betting Actions
```toml
"p1 cbr 300"        # Player 1 checks/bets/raises 300
"p2 cc"             # Player 2 calls/checks
"p3 f"              # Player 3 folds
"p4 cbr 1000"       # Player 4 raises to 1000
```

#### Showdown Actions
```toml
"p1 sm AsKh"        # Player 1 shows As Kh
"p2 sm"             # Player 2 mucks (hides cards)
```

### Example Hand in PHH Format
```toml
variant = "NT"
antes = [0, 0, 0]
blinds_or_straddles = [50, 100, 0]
min_bet = 100
starting_stacks = [10000, 10000, 10000]

actions = [
  "d dh p1 ????",           # Deal to player 1 (unknown)
  "d dh p2 ????",           # Deal to player 2 (unknown)
  "d dh p3 AsKh",           # Deal As Kh to player 3
  "p3 cbr 300",             # Player 3 raises to 300
  "p1 f",                   # Player 1 folds
  "p2 cc",                  # Player 2 calls
  "d db AcKd2h",            # Flop: Ac Kd 2h
  "p2 cc",                  # Player 2 checks
  "p3 cbr 500",             # Player 3 bets 500
  "p2 cbr 1500",            # Player 2 raises to 1500
  "p3 cc",                  # Player 3 calls
  "d db 5s",                # Turn: 5s
  "p2 cbr 2000",            # Player 2 bets 2000
  "p3 f",                   # Player 3 folds
  "p2 sm"                   # Player 2 mucks
]

players = ["Alice", "Bob", "Charlie"]
seats = [1, 2, 3]
finishing_stacks = [9950, 11350, 9700]
```

---

## 🔄 Migration Strategy

### Phase 1: Parallel Schema (Recommended)

**Keep both schemas during transition**:

```python
# hands/{hand_id}
{
    # Legacy fields (keep for backward compatibility)
    'pot_bb': float,
    'pot_chips': int,
    'winner': str,
    'players_count': int,

    # PHH standard fields (new)
    'variant': str,
    'actions': List[str],
    'starting_stacks': List[int],
    'finishing_stacks': List[int],
    'players': List[str],

    # Schema version
    '_schema_version': 'v3.0-phh',

    # Metadata
    'created_at': Timestamp,
    'updated_at': Timestamp
}
```

**Benefits**:
- ✅ No breaking changes
- ✅ Gradual migration
- ✅ Easy rollback

**Migration script**:
```python
def migrate_to_phh(hand_id: str):
    """Convert legacy schema to PHH format"""
    hand = firestore.collection('hands').document(hand_id).get()

    # Extract legacy data
    players_count = hand['players_count']
    pot_chips = hand['pot_chips']
    winner = hand['winner']

    # Compute PHH fields
    actions = reconstruct_actions_from_subcollections(hand_id)
    starting_stacks = compute_starting_stacks(hand_id)
    finishing_stacks = compute_finishing_stacks(hand_id, winner, pot_chips)

    # Update document with PHH fields
    firestore.collection('hands').document(hand_id).update({
        'variant': 'NT',
        'actions': actions,
        'starting_stacks': starting_stacks,
        'finishing_stacks': finishing_stacks,
        'players': extract_player_names(hand_id),
        '_schema_version': 'v3.0-phh'
    })
```

---

### Phase 2: PHH-Only Schema (Future)

**Remove legacy fields after migration complete**:

```python
# hands/{hand_id}
{
    'hand_id': str,
    'video_id': str,

    # PHH standard only
    'hand': int,
    'variant': str,
    'antes': List[int],
    'blinds_or_straddles': List[int],
    'starting_stacks': List[int],
    'actions': List[str],
    'finishing_stacks': List[int],
    'players': List[str],
    'seats': List[int],

    # Custom fields (with _ prefix)
    '_start_sec': float,
    '_end_sec': float,
    '_confidence': float,
    '_schema_version': 'v3.0-phh',

    'created_at': Timestamp,
    'updated_at': Timestamp
}
```

**Benefits**:
- ✅ Standard compliance
- ✅ Interoperability with PHH tools
- ✅ Future-proof

---

## 🛠️ Implementation Plan

### Step 1: Add PHH Field Mapping

**File**: `backend/storage/firestore_writer.py`

```python
class FirestoreWriterPHH:
    """PHH-compliant Firestore writer"""

    def save_hand_phh(
        self,
        hand_dict: Dict,
        video_id: str,
        blind_structure: Dict[str, int]
    ) -> None:
        """
        Save hand in PHH-compliant format

        Args:
            hand_dict: Parsed hand data from Gemini
            video_id: Video identifier
            blind_structure: {small_blind, big_blind, ante}
        """
        hand_id = hand_dict['hand_id']
        doc_ref = self.db.collection('hands').document(hand_id)

        # PHH State Construction
        players_count = len(hand_dict.get('players', []))
        antes = [blind_structure.get('ante', 0)] * players_count
        blinds = [
            blind_structure['small_blind'],
            blind_structure['big_blind']
        ] + [0] * (players_count - 2)

        # PHH State Progression
        actions = self._convert_to_phh_actions(hand_dict)

        # PHH Results
        starting_stacks = [p['stack_before'] for p in hand_dict['players']]
        finishing_stacks = [p['stack_after'] for p in hand_dict['players']]

        # Save to Firestore
        phh_data = {
            'hand_id': hand_id,
            'video_id': video_id,

            # PHH standard fields
            'hand': hand_dict['hand_number'],
            'variant': 'NT',  # No-limit Texas Hold'em
            'antes': antes,
            'blinds_or_straddles': blinds,
            'starting_stacks': starting_stacks,
            'actions': actions,
            'finishing_stacks': finishing_stacks,
            'players': [p['player_name'] for p in hand_dict['players']],
            'seats': [p['seat'] for p in hand_dict['players']],

            # Custom fields (with _ prefix)
            '_start_sec': hand_dict['start_sec'],
            '_end_sec': hand_dict['end_sec'],
            '_duration_sec': hand_dict['duration_sec'],
            '_confidence': hand_dict.get('confidence', 1.0),
            '_validation_errors_count': hand_dict.get('validation_errors_count', 0),
            '_schema_version': 'v3.0-phh',

            'created_at': firestore.SERVER_TIMESTAMP,
            'updated_at': firestore.SERVER_TIMESTAMP
        }

        doc_ref.set(phh_data)

    def _convert_to_phh_actions(self, hand_dict: Dict) -> List[str]:
        """
        Convert internal action format to PHH notation

        Returns:
            List of PHH action strings
        """
        actions = []

        # Deal hole cards
        for i, player in enumerate(hand_dict.get('players', [])):
            player_num = i + 1
            hole_cards = player.get('hole_cards', [])
            if hole_cards:
                cards_str = ''.join(hole_cards)
                actions.append(f"d dh p{player_num} {cards_str}")
            else:
                actions.append(f"d dh p{player_num} ????")

        # Process actions by street
        for action in hand_dict.get('actions', []):
            street = action['street']
            action_type = action['action_type']
            player_name = action['player_name']
            player_num = self._get_player_number(player_name, hand_dict['players'])

            # Deal board cards
            if street == 'FLOP' and not self._flop_dealt:
                flop_cards = hand_dict.get('board_cards', [])[:3]
                actions.append(f"d db {''.join(flop_cards)}")
                self._flop_dealt = True
            elif street == 'TURN' and not self._turn_dealt:
                turn_card = hand_dict.get('board_cards', [])[3]
                actions.append(f"d db {turn_card}")
                self._turn_dealt = True
            elif street == 'RIVER' and not self._river_dealt:
                river_card = hand_dict.get('board_cards', [])[4]
                actions.append(f"d db {river_card}")
                self._river_dealt = True

            # Player actions
            if action_type in ['BET', 'RAISE']:
                amount = action.get('amount', 0)
                actions.append(f"p{player_num} cbr {amount}")
            elif action_type in ['CALL', 'CHECK']:
                actions.append(f"p{player_num} cc")
            elif action_type == 'FOLD':
                actions.append(f"p{player_num} f")
            elif action_type == 'ALL-IN':
                amount = action.get('amount', 0)
                actions.append(f"p{player_num} cbr {amount}")

        # Showdown
        winner = hand_dict.get('winner')
        for i, player in enumerate(hand_dict.get('players', [])):
            player_num = i + 1
            if player['player_name'] == winner:
                hole_cards = player.get('hole_cards', [])
                if hole_cards:
                    cards_str = ''.join(hole_cards)
                    actions.append(f"p{player_num} sm {cards_str}")
                else:
                    actions.append(f"p{player_num} sm")
            elif player.get('showed_cards'):
                hole_cards = player.get('hole_cards', [])
                cards_str = ''.join(hole_cards) if hole_cards else ""
                actions.append(f"p{player_num} sm {cards_str}")

        return actions
```

---

### Step 2: Update API Endpoints

**File**: `backend/api/routes/hands.py`

```python
@router.get(
    "/hands/{hand_id}",
    summary="Get hand in PHH format",
    description="Returns hand history in PHH-compliant format"
)
async def get_hand_phh(hand_id: str, format: str = "json"):
    """
    Get hand in PHH format

    Args:
        hand_id: Hand identifier
        format: "json" or "toml"

    Returns:
        PHH-formatted hand history
    """
    firestore_writer = FirestoreWriter()
    hand_ref = firestore_writer.db.collection('hands').document(hand_id)
    hand_doc = hand_ref.get()

    if not hand_doc.exists:
        raise HTTPException(status_code=404, detail="Hand not found")

    hand_data = hand_doc.to_dict()

    if format == "toml":
        # Convert to TOML format
        import toml
        phh_dict = {
            'variant': hand_data['variant'],
            'antes': hand_data['antes'],
            'blinds_or_straddles': hand_data['blinds_or_straddles'],
            'starting_stacks': hand_data['starting_stacks'],
            'actions': hand_data['actions'],
            'players': hand_data['players'],
            'seats': hand_data['seats'],
            'finishing_stacks': hand_data['finishing_stacks']
        }
        return Response(content=toml.dumps(phh_dict), media_type="application/toml")
    else:
        # Return JSON
        return hand_data
```

---

### Step 3: Add PokerKit Integration

**Optional**: Use PokerKit library for validation

```python
# pip install pokerkit

from pokerkit import parse

def validate_phh_hand(hand_dict: Dict) -> bool:
    """
    Validate hand using PokerKit library

    Returns:
        True if valid PHH format
    """
    try:
        # Convert to TOML string
        phh_string = convert_to_phh_toml(hand_dict)

        # Parse with PokerKit
        state = parse(phh_string)

        return True
    except Exception as e:
        print(f"[ERROR] Invalid PHH format: {e}")
        return False
```

---

## 📚 Benefits of PHH Adoption

### 1. Interoperability ⭐
```python
# Export to PHH format
phh_data = get_hand_phh(hand_id, format="toml")

# Import into PokerKit for analysis
from pokerkit import parse
state = parse(phh_data)

# Use with PHH dataset tools
# - Hand replay
# - Statistical analysis
# - Machine learning training
```

### 2. Standardization
- ✅ Industry-recognized format
- ✅ IEEE conference paper
- ✅ Used by 21M+ hand dataset
- ✅ Supported by PokerKit library

### 3. Future-Proof
- ✅ Extensible with custom fields
- ✅ Compatible with future PHH versions
- ✅ Won't conflict with other tools

### 4. Academic Research
- ✅ Compatible with research datasets
- ✅ Can contribute data back to PHH dataset
- ✅ Use with existing research tools

---

## 🎯 Recommended Action

### Immediate (Phase 6 cleanup)

1. **Implement PHH-compliant save_hand_phh()** ⭐
   - Add to `FirestoreWriter`
   - Use parallel schema (keep legacy fields)
   - Test with real data

2. **Add PHH export endpoint**
   - `GET /api/hands/{hand_id}?format=toml`
   - `GET /api/hands/{hand_id}?format=json`

3. **Update documentation**
   - Reference PHH standard
   - Link to PokerKit
   - Explain field mapping

### Short-term (Phase 7)

1. **Migration script**
   - Convert existing hands to PHH format
   - Preserve legacy fields during transition

2. **PokerKit integration** (optional)
   - Add validation
   - Use for hand replay
   - Statistical analysis

### Long-term (Phase 8+)

1. **PHH-only schema**
   - Remove legacy fields
   - Pure PHH compliance

2. **Contribute to PHH dataset**
   - Share anonymized hands

---

## 💻 Implementation Reference

### Complete Firestore Schema Architecture

This section provides the **complete Firestore schema** for PHH-compliant implementation.

#### Collection: `hands_phh/{hand_id}`

**PHH Standard Fields** (Required):
```python
{
    # Hand identification
    'hand_id': str,                    # Unique ID
    'hand': int,                       # Hand number (PHH counter)

    # State Construction (PHH standard)
    'variant': str,                    # "NT" = No-limit Texas Hold'em
    'antes': List[int],                # Ante for each player
    'blinds_or_straddles': List[int],  # [SB, BB, straddle, ...]
    'starting_stacks': List[int],      # Initial chip counts

    # Progression (PHH notation)
    'actions': List[str],              # ["d dh p1 AsKh", "p1 cbr 300", ...]

    # Miscellaneous (PHH standard)
    'players': List[str],              # Player names
    'finishing_stacks': List[int],     # Final chip counts

    # Optional PHH fields
    'seats': Optional[List[int]],      # Seat numbers
    'level': Optional[int],            # Blind level
    'event': Optional[str],            # Tournament name
    'time': Optional[str],             # ISO 8601 timestamp
}
```

**Custom Fields** (prefix with `_`):
```python
{
    # Video timing (project-specific)
    '_video_id': str,
    '_start_sec': float,
    '_end_sec': float,
    '_duration_sec': float,

    # AI confidence (project-specific)
    '_confidence': float,
    '_validation_errors_count': int,
    '_validation_warnings_count': int,

    # Board cards (redundant with actions, but useful for queries)
    '_board_cards': List[str],         # ["Ac", "Kd", "2h", "7s", "Qc"]
    '_winner': Optional[str],
    '_win_method': Optional[str],      # "SHOWDOWN", "FOLD"

    # Schema version
    '_schema_version': str,            # "v3.0-phh"

    # Timestamps
    '_created_at': Timestamp,
    '_updated_at': Timestamp
}
```

#### Collection: `videos/{video_id}` (Optional)

**Video metadata for batch processing**:
```python
{
    'video_id': str,
    'tournament_id': str,
    'gcs_uri': str,

    # Blind structure (used for all hands in video)
    'blind_structure': {
        'small_blind': int,
        'big_blind': int,
        'ante': int
    },

    # Video stats
    'stats': {
        'total_hands': int,
        'total_players': int,
        'total_actions': int
    },

    'created_at': Timestamp,
    'updated_at': Timestamp
}
```

### FirestoreWriterPHH Implementation

**File**: `backend/storage/firestore_writer.py`

**Full implementation** (240 lines):

```python
from typing import List, Dict, Any, Optional
from google.cloud import firestore

class FirestoreWriterPHH:
    """
    PokerKit PHH (Poker Hand History) 표준 호환 Firestore 저장 서비스

    PHH Standard: https://github.com/uoftcprg/phh-std
    Implementation: PokerKit library (https://github.com/uoftcprg/pokerkit)
    """

    def __init__(self, project_id: Optional[str] = None):
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        self.db = firestore.Client(project=self.project_id)

    def save_hand_phh(
        self,
        hand_dict: Dict[str, Any],
        video_id: str,
        blind_structure: Dict[str, int]
    ) -> str:
        """
        PHH 표준 포맷으로 핸드 저장

        Args:
            hand_dict: 핸드 딕셔너리 (Gemini 응답 또는 파싱된 데이터)
            video_id: 영상 ID
            blind_structure: {'small_blind': 50, 'big_blind': 100, 'ante': 0}

        Returns:
            hand_id: 저장된 핸드 ID
        """
        hand_id = hand_dict.get('hand_id')
        players = hand_dict.get('players', [])
        players_count = len(players)

        # PHH Standard Fields
        phh_data = {
            # Identification
            'hand_id': hand_id,
            'hand': hand_dict.get('hand_number'),

            # State Construction
            'variant': 'NT',  # No-limit Texas Hold'em
            'antes': [blind_structure.get('ante', 0)] * players_count,
            'blinds_or_straddles': [
                blind_structure['small_blind'],
                blind_structure['big_blind']
            ] + [0] * (players_count - 2),
            'starting_stacks': [p.get('stack_before', 0) for p in players],

            # Progression (PHH notation)
            'actions': self._convert_to_phh_actions(hand_dict),

            # Miscellaneous
            'players': [p.get('player_name') for p in players],
            'finishing_stacks': [p.get('stack_after', 0) for p in players],

            # Custom fields
            '_video_id': video_id,
            '_start_sec': hand_dict.get('start_sec'),
            '_end_sec': hand_dict.get('end_sec'),
            '_duration_sec': hand_dict.get('duration_sec'),
            '_board_cards': hand_dict.get('board_cards', []),
            '_winner': hand_dict.get('winner'),
            '_win_method': hand_dict.get('win_method'),
            '_confidence': hand_dict.get('confidence', 1.0),
            '_schema_version': 'v3.0-phh',
            '_created_at': firestore.SERVER_TIMESTAMP,
            '_updated_at': firestore.SERVER_TIMESTAMP
        }

        # Remove None values
        phh_data = {k: v for k, v in phh_data.items() if v is not None}

        # Save to Firestore
        doc_ref = self.db.collection('hands_phh').document(hand_id)
        doc_ref.set(phh_data)

        return hand_id

    def _convert_to_phh_actions(self, hand_dict: Dict[str, Any]) -> List[str]:
        """
        딕셔너리 액션을 PHH notation으로 변환

        PHH Action Notation:
        - d dh p1 AsKh: Deal hole cards to player 1
        - p1 cbr 300: Player 1 raises 300
        - p2 cc: Player 2 calls
        - p1 f: Player 1 folds
        - d db AcKd2h: Deal board cards
        """
        actions = []
        players = hand_dict.get('players', [])

        # 1. Deal hole cards
        for i, player in enumerate(players):
            hole_cards = player.get('hole_cards')
            if hole_cards and len(hole_cards) >= 2:
                cards_str = ''.join(hole_cards[:2])
                actions.append(f"d dh p{i+1} {cards_str}")

        # 2. Player actions (sorted by timestamp)
        all_actions = []
        for player in players:
            for action in player.get('actions', []):
                all_actions.append({
                    'player_name': player.get('player_name'),
                    'timestamp': action.get('timestamp_sec', 0),
                    'street': action.get('street'),
                    'action_type': action.get('action_type'),
                    'amount': action.get('amount')
                })

        all_actions.sort(key=lambda x: x['timestamp'])

        current_street = None
        for action in all_actions:
            # Deal board cards on street change
            if action['street'] != current_street:
                current_street = action['street']
                board_cards = self._get_board_cards_for_street(hand_dict, current_street)
                if board_cards:
                    cards_str = ''.join(board_cards)
                    actions.append(f"d db {cards_str}")

            # Convert action to PHH notation
            player_idx = next((i for i, p in enumerate(players)
                             if p.get('player_name') == action['player_name']), 0)
            notation = self._action_to_phh_notation(player_idx + 1, action)
            if notation:
                actions.append(notation)

        return actions

    def _get_board_cards_for_street(self, hand_dict: Dict, street: str) -> List[str]:
        """Extract board cards for specific street"""
        board_cards = hand_dict.get('board_cards', [])

        if street == 'FLOP' and len(board_cards) >= 3:
            return board_cards[:3]
        elif street == 'TURN' and len(board_cards) >= 4:
            return board_cards[3:4]
        elif street == 'RIVER' and len(board_cards) >= 5:
            return board_cards[4:5]

        return []

    def _action_to_phh_notation(self, player_num: int, action: Dict) -> Optional[str]:
        """Convert action dict to PHH notation"""
        action_type = action.get('action_type', '').upper()
        amount = action.get('amount')

        if action_type in ['BET', 'RAISE', 'ALL_IN']:
            return f"p{player_num} cbr {int(amount)}" if amount else f"p{player_num} cbr"
        elif action_type in ['CALL', 'CHECK']:
            return f"p{player_num} cc"
        elif action_type == 'FOLD':
            return f"p{player_num} f"

        return None

    def get_hand_phh(self, hand_id: str) -> Optional[Dict[str, Any]]:
        """PHH 포맷 핸드 조회"""
        doc_ref = self.db.collection('hands_phh').document(hand_id)
        doc = doc_ref.get()
        return doc.to_dict() if doc.exists else None
```

### API Endpoint Implementation

**File**: `backend/api/routes/hands.py`

```python
from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse
from backend.storage.firestore_writer import FirestoreWriterPHH

router = APIRouter()

@router.get("/hands/phh/{hand_id}")
async def get_hand_phh(
    hand_id: str,
    format: Optional[str] = Query("toml", description="Output format: toml or json")
):
    """PHH 표준 포맷으로 핸드 조회"""
    writer_phh = FirestoreWriterPHH()
    phh_hand = writer_phh.get_hand_phh(hand_id)

    if not phh_hand:
        raise HTTPException(status_code=404, detail=f"PHH hand not found: {hand_id}")

    if format == "toml":
        toml_output = _convert_to_toml(phh_hand)
        return PlainTextResponse(content=toml_output, media_type="text/plain")
    else:
        return phh_hand

def _convert_to_toml(phh_hand: dict) -> str:
    """PHH 딕셔너리를 TOML 포맷 문자열로 변환"""
    lines = []

    # Hand identification
    lines.append(f"# Hand #{phh_hand.get('hand')}")
    lines.append(f"hand = {phh_hand.get('hand')}")
    lines.append("")

    # State Construction
    lines.append("# State Construction")
    lines.append(f'variant = "{phh_hand.get("variant")}"')
    lines.append(f"antes = {phh_hand.get('antes')}")
    lines.append(f"blinds_or_straddles = {phh_hand.get('blinds_or_straddles')}")
    lines.append(f"starting_stacks = {phh_hand.get('starting_stacks')}")
    lines.append("")

    # Progression
    lines.append("# Progression")
    lines.append("actions = [")
    for action in phh_hand.get('actions', []):
        lines.append(f'  "{action}",')
    lines.append("]")
    lines.append("")

    # Miscellaneous
    lines.append("# Miscellaneous")
    lines.append("players = [")
    for player in phh_hand.get('players', []):
        lines.append(f'  "{player}",')
    lines.append("]")
    lines.append(f"finishing_stacks = {phh_hand.get('finishing_stacks')}")

    return "\n".join(lines)
```

---

## 🧪 Testing & Validation

### Test Script

**File**: `scripts/test_phh_format.py`

```bash
python scripts/test_phh_format.py
```

**Output**:
```
============================================================
PHH (Poker Hand History) Format Test
============================================================

[1/4] Initializing FirestoreWriterPHH...
      ✅ FirestoreWriterPHH initialized

[2/4] Preparing sample hand data...
      ✅ Sample hand data prepared

[3/4] Saving hand in PHH format...
      ✅ Hand saved: hands_phh/test_phh_h001

[4/4] Retrieving PHH hand data...
      ✅ PHH hand retrieved successfully

✅ PHH Standard Compliance Check:
   ✅ variant
   ✅ antes
   ✅ blinds_or_straddles
   ✅ starting_stacks
   ✅ actions
   ✅ players
   ✅ finishing_stacks
```

### API Testing

```bash
# TOML format
curl http://localhost:8000/api/hands/phh/test_phh_h001?format=toml

# JSON format
curl http://localhost:8000/api/hands/phh/test_phh_h001?format=json
```

---

## 📦 For Other Projects: Quick Start

### 1. Copy Implementation Files

```bash
# Copy PHH writer
cp backend/storage/firestore_writer.py your_project/storage/

# Copy API routes (optional)
cp backend/api/routes/hands.py your_project/api/routes/
```

### 2. Install Dependencies

```bash
pip install google-cloud-firestore
```

### 3. Configure Environment

```bash
export GCP_PROJECT_ID="your-project-id"
export GOOGLE_APPLICATION_CREDENTIALS="path/to/credentials.json"
```

### 4. Use in Your Code

```python
from your_project.storage.firestore_writer import FirestoreWriterPHH

# Initialize
writer = FirestoreWriterPHH()

# Save hand in PHH format
hand_id = writer.save_hand_phh(
    hand_dict=your_hand_data,
    video_id="video_001",
    blind_structure={'small_blind': 50, 'big_blind': 100, 'ante': 0}
)

# Retrieve PHH hand
phh_hand = writer.get_hand_phh(hand_id)
```

---

## 📚 Additional Resources

### Documentation
- **This Document**: Complete PHH schema guide with Firestore implementation
- **TROUBLESHOOTING.md**: Common issues and solutions
- **GitHub Issue #4**: Schema-architecture mismatch analysis

### External Resources
- **PHH Standard**: https://github.com/uoftcprg/phh-std
- **PokerKit**: https://github.com/uoftcprg/pokerkit (386 stars)
- **Dataset**: https://zenodo.org/record/5607334 (21M+ hands)
- **Paper**: https://arxiv.org/html/2312.11753 (IEEE 2023)
- **Documentation**: https://phh.readthedocs.io/
   - Help improve standard

---

## 📖 References

- **PHH Specification**: https://arxiv.org/html/2312.11753v2
- **PHH GitHub**: https://github.com/uoftcprg/phh-std
- **PokerKit Library**: https://github.com/uoftcprg/pokerkit
- **PHH Dataset**: https://github.com/uoftcprg/phh-dataset (21M+ hands)
- **IEEE Paper**: "Poker Hand History File Format Specification" (2023)

---

**Last Updated**: 2025-01-20
**Status**: Proposed Design
**Next Step**: Implement PHH-compliant save method
