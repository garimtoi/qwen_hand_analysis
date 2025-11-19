# OHH Implementation v0.6.0 (Archived)

**Archived Date**: 2025-01-19
**Reason**: Project purpose correction - OHH implementation violated project essence

---

## Why This Was Archived

### The Mistake

During v0.6.0 development, I (Claude) misunderstood the project's essential purpose and implemented OHH (Open Hand History) v1.4.7 format conversion.

**What went wrong**:
1. **Hardcoded blind conversion**: BB → Chips (× 100) only works for 50/100 blinds
   - 500/1000 blinds need × 1000
   - 1000/2000 blinds need × 2000
   - This violated the principle of dynamic blind structure handling

2. **Data merger**: Combined 3 JSONL files into 1 OHH JSON
   - Destroyed the separation intended for downstream processing flexibility
   - Ignored the fact that separate files serve a specific purpose

3. **Lost sight of project essence**: Focused on "industry standards" without considering the actual project goal

### User Correction

User feedback (critical correction):

> "산업 표준을 생각하느라 이 프로젝트의 본질 목표를 잊어버린것 같은데"
>
> (Translation: "It seems you forgot the essential purpose of this project while thinking about industry standards")

### Correct Project Understanding

**Our Role**:
- Gemini AI video analysis → JSONL 3 files (hands, hand_players, actions) + metadata.json
- Focus: Data quality, accurate analysis, systematic structure
- Provide: Raw data with blind structure metadata

**MAM Team Role**:
- JSONL → Firestore schema design
- BB → Chips conversion (using metadata.json)
- Vertex AI embedding generation
- Vector Search indexing
- Web service development

**Key Insight**: We are a data pipeline, not a data consumer. Our job is to provide high-quality raw data, not to convert it to a specific downstream format.

---

## What Was Archived

### Files Archived

1. **convert_to_ohh.py** - JSONL → OHH v1.4.7 converter
2. **validate_ohh.py** - OHH format validator
3. **upload_ohh_to_gcs.py** - OHH + JSONL → GCS uploader
4. **OHH_MIGRATION_GUIDE.md** - OHH v1.4.7 migration guide
5. **OHH_IMPLEMENTATION_SUMMARY.md** - OHH implementation summary
6. **wsop_complete_day1_table1.ohh.json** - Sample OHH output
7. **wsop_archive_day1_table1.ohh.json** - Sample OHH output

### Implementation Details

**OHH v1.4.7 Features** (no longer used):
- PokerStars-compatible format
- Single JSON file with nested structure
- Absolute chip values (not BB units)
- Compatible with HoldemManager, PokerTracker

**Why it was wrong for this project**:
- Not our responsibility to define output format
- Violated separation of concerns
- Hardcoded conversion logic
- Ignored dynamic blind structures

---

## Correct Approach (v0.5.5+)

### New System

**metadata.json** (introduced):
```json
{
  "video_id": "wsop_complete_day1_table1",
  "blind_structure": {
    "small_blind": 50,
    "big_blind": 100,
    "ante": 0
  },
  "tournament_info": {"level": 1},
  "video_info": {"duration_sec": 286.0},
  "analysis_info": {
    "gemini_model": "gemini-2.5-flash",
    "hands_detected": 3
  }
}
```

**Dynamic Conversion** (MAM team's responsibility):
```python
# They read metadata.json
big_blind = metadata["blind_structure"]["big_blind"]  # 100, 1000, or 2000

# They convert dynamically
pot_chips = hand["pot_size_bb"] * big_blind  # Works for any blind structure
```

**JSONL Separation** (maintained):
- `hands.jsonl` - Hand-level data
- `hand_players.jsonl` - Player-level data
- `actions.jsonl` - Action-level data

**Why this is correct**:
- ✅ Flexible for any downstream format
- ✅ Dynamic blind structure support
- ✅ Separation of concerns maintained
- ✅ MAM team controls DB schema design

---

## Lessons Learned

1. **Always remember project essence**: Don't get distracted by "best practices" that don't fit the project's core purpose

2. **Respect role boundaries**: We provide raw data, others design schemas

3. **Question hardcoded values**: If you're hardcoding × 100, you're probably wrong

4. **Separation of concerns matters**: Don't merge files that were separated for a reason

5. **Ask before converting**: Don't assume downstream format requirements

---

## References

**Correct Documentation**:
- `DB_SCHEMA_HANDOFF.md` - MAM team handoff document
- `docs/PROJECT_PURPOSE_CORRECTION.md` - Detailed explanation of the mistake
- `docs/POKERKIT_ANALYSIS.md` - Industry best practices (for reference only)

**Current Scripts** (v0.5.5+):
- `scripts/create_metadata.py` - Generate metadata.json with blind structure
- `scripts/validate_jsonl_quality.py` - JSONL quality validation

---

**Status**: Archived for reference. Do NOT use these files in production.

**Version History**:
- v0.6.0: OHH implementation (wrong approach)
- v0.5.5: Rollback to JSONL + metadata.json (correct approach)

**Archived By**: Claude Code (self-correction after user feedback)
