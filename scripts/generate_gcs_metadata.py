"""
GCS 업로드용 메타데이터 생성 스크립트

JSONL 파일에서 schema.json, preview.json, README.txt를 생성합니다.
"""

import json
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime


def generate_schema() -> Dict[str, Any]:
    """
    JSONL 파일 스키마 정의 생성

    Returns:
        schema.json 구조
    """
    return {
        "schema_version": "1.0",
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "description": "Poker hand analysis JSONL schema",
        "files": {
            "hands.jsonl": {
                "description": "Hand-level data (one hand per line)",
                "line_format": "JSON object per line",
                "fields": {
                    "hand_id": {
                        "type": "string",
                        "required": True,
                        "description": "Unique hand identifier (format: {video_id}_h{number:03d})",
                        "example": "wsop_2025_day1_table1_h001"
                    },
                    "hand_number": {
                        "type": "integer",
                        "required": True,
                        "description": "Sequential hand number",
                        "example": 1
                    },
                    "video_id": {
                        "type": "string",
                        "required": True,
                        "description": "Video identifier",
                        "example": "wsop_2025_day1_table1"
                    },
                    "start_sec": {
                        "type": "number",
                        "required": True,
                        "description": "Hand start time in seconds",
                        "example": 12.5
                    },
                    "end_sec": {
                        "type": "number",
                        "required": True,
                        "description": "Hand end time in seconds",
                        "example": 45.8
                    },
                    "board_cards": {
                        "type": "array",
                        "required": False,
                        "description": "Community cards (empty for pre-flop folds)",
                        "items": "string (2-char format: rank+suit)",
                        "example": ["Ah", "Kd", "Qs", "Jc", "Th"]
                    },
                    "pot_size_bb": {
                        "type": "number",
                        "required": False,
                        "description": "Final pot size in big blinds",
                        "example": 15.5
                    },
                    "winner": {
                        "type": "string",
                        "required": False,
                        "description": "Winner player name",
                        "example": "Phil Hellmuth"
                    },
                    "win_method": {
                        "type": "string",
                        "required": False,
                        "description": "How the hand was won",
                        "enum": ["SHOWDOWN", "FOLD", "ALL_FOLD"],
                        "example": "SHOWDOWN"
                    },
                    "flop_timestamp": {
                        "type": "number",
                        "required": False,
                        "description": "Flop reveal timestamp in seconds",
                        "example": 25.3
                    },
                    "turn_timestamp": {
                        "type": "number",
                        "required": False,
                        "description": "Turn reveal timestamp in seconds",
                        "example": 35.7
                    },
                    "river_timestamp": {
                        "type": "number",
                        "required": False,
                        "description": "River reveal timestamp in seconds",
                        "example": 42.1
                    },
                    "players_count": {
                        "type": "integer",
                        "required": True,
                        "description": "Number of players in this hand",
                        "example": 9
                    },
                    "confidence": {
                        "type": "number",
                        "required": False,
                        "description": "AI confidence score (0.0-1.0)",
                        "example": 0.85
                    }
                }
            },
            "hand_players.jsonl": {
                "description": "Player-level data (one player per line)",
                "line_format": "JSON object per line",
                "fields": {
                    "hand_id": {
                        "type": "string",
                        "required": True,
                        "description": "Hand identifier (foreign key to hands.jsonl)",
                        "example": "wsop_2025_day1_table1_h001"
                    },
                    "player_name": {
                        "type": "string",
                        "required": True,
                        "description": "Player name",
                        "example": "Phil Hellmuth"
                    },
                    "seat_no": {
                        "type": "integer",
                        "required": False,
                        "description": "Seat number (1-10)",
                        "example": 5
                    },
                    "starting_stack_bb": {
                        "type": "number",
                        "required": False,
                        "description": "Starting stack in big blinds",
                        "example": 250.5
                    },
                    "hole_cards": {
                        "type": "array",
                        "required": False,
                        "description": "Player's hole cards (if visible)",
                        "items": "string (2-char format)",
                        "example": ["As", "Kh"]
                    },
                    "hole_cards_visible": {
                        "type": "boolean",
                        "required": True,
                        "description": "Whether hole cards were shown",
                        "example": True
                    },
                    "is_winner": {
                        "type": "boolean",
                        "required": True,
                        "description": "Whether this player won the hand",
                        "example": False
                    },
                    "final_stack_bb": {
                        "type": "number",
                        "required": False,
                        "description": "Final stack in big blinds",
                        "example": 235.0
                    }
                }
            },
            "actions.jsonl": {
                "description": "Action-level data (one action per line)",
                "line_format": "JSON object per line",
                "fields": {
                    "hand_id": {
                        "type": "string",
                        "required": True,
                        "description": "Hand identifier (foreign key to hands.jsonl)",
                        "example": "wsop_2025_day1_table1_h001"
                    },
                    "action_index": {
                        "type": "integer",
                        "required": True,
                        "description": "Sequential action number within hand",
                        "example": 3
                    },
                    "player_name": {
                        "type": "string",
                        "required": True,
                        "description": "Player who performed the action",
                        "example": "Daniel Negreanu"
                    },
                    "street": {
                        "type": "string",
                        "required": True,
                        "description": "Betting round",
                        "enum": ["PRE_FLOP", "FLOP", "TURN", "RIVER"],
                        "example": "FLOP"
                    },
                    "action_type": {
                        "type": "string",
                        "required": True,
                        "description": "Type of action",
                        "enum": ["FOLD", "CHECK", "CALL", "BET", "RAISE", "ALL-IN"],
                        "example": "RAISE"
                    },
                    "amount_bb": {
                        "type": "number",
                        "required": False,
                        "description": "Action amount in big blinds (0 for FOLD/CHECK)",
                        "example": 12.5
                    },
                    "timestamp": {
                        "type": "number",
                        "required": False,
                        "description": "Action timestamp in seconds",
                        "example": 28.7
                    }
                }
            }
        },
        "notes": {
            "bb_units": "All monetary amounts are in Big Blind (BB) units. Use metadata.json blind_structure to convert to chips.",
            "conversion_formula": "chips = amount_bb × big_blind",
            "example": "If pot_size_bb=5.4 and big_blind=100, then pot_chips=540",
            "relationships": "hand_id is the foreign key connecting all three files",
            "data_quality": "See quality_report.json for completeness percentages"
        }
    }


def generate_preview(output_dir: str, max_samples: int = 5) -> Dict[str, Any]:
    """
    각 JSONL 파일에서 샘플 데이터 추출

    Args:
        output_dir: JSONL 파일이 있는 디렉토리
        max_samples: 파일당 최대 샘플 수

    Returns:
        preview.json 구조
    """
    output_path = Path(output_dir)

    preview = {
        "preview_version": "1.0",
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "description": "Sample data from JSONL files (first N records)",
        "max_samples_per_file": max_samples,
        "files": {}
    }

    # 각 JSONL 파일에서 샘플 추출
    jsonl_files = {
        "hands.jsonl": "hands",
        "hand_players.jsonl": "hand_players",
        "actions.jsonl": "actions"
    }

    for filename, key in jsonl_files.items():
        filepath = output_path / filename

        if not filepath.exists():
            preview["files"][key] = {
                "error": f"File not found: {filename}"
            }
            continue

        samples = []
        total_lines = 0

        with open(filepath, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f):
                total_lines += 1
                if i < max_samples:
                    try:
                        samples.append(json.loads(line.strip()))
                    except json.JSONDecodeError as e:
                        samples.append({"error": f"Invalid JSON at line {i+1}: {e}"})

        preview["files"][key] = {
            "filename": filename,
            "total_records": total_lines,
            "samples_shown": len(samples),
            "samples": samples
        }

    return preview


def generate_readme(video_id: str, tournament_id: str, day: int, table: int) -> str:
    """
    GCS 폴더용 README.txt 생성

    Args:
        video_id: Video ID
        tournament_id: Tournament ID
        day: Day number
        table: Table number

    Returns:
        README.txt 내용
    """
    return f"""# Poker Hand Analysis Data

## 📁 Folder Information

Video ID: {video_id}
Tournament: {tournament_id}
Day: {day}
Table: {table}

Generated: {datetime.utcnow().isoformat()}Z

---

## 📄 Files in This Folder

### Data Files (JSONL format)

1. **{video_id}_hands.jsonl**
   - Hand-level data (one hand per line)
   - Each line is a JSON object
   - Fields: hand_id, start_sec, end_sec, board_cards, pot_size_bb, winner, etc.

2. **{video_id}_hand_players.jsonl**
   - Player-level data (one player per line)
   - Links to hands via hand_id
   - Fields: hand_id, player_name, seat_no, starting_stack_bb, hole_cards, etc.

3. **{video_id}_actions.jsonl**
   - Action-level data (one action per line)
   - Links to hands via hand_id
   - Fields: hand_id, action_index, player_name, street, action_type, amount_bb, etc.

### Metadata Files (JSON format)

4. **metadata.json**
   - Overall statistics and file information
   - Includes blind_structure for BB → Chips conversion
   - Analysis timestamp and model info

5. **schema.json**
   - Complete field definitions for all JSONL files
   - Field types, descriptions, and examples
   - Conversion formulas and notes

6. **preview.json**
   - Sample data from each JSONL file (first 5 records)
   - Quick preview without downloading full files
   - Total record counts

7. **quality_report.json** (if available)
   - Data completeness percentages
   - Issues and warnings
   - Recommendations

---

## 🔗 Data Relationships

All three JSONL files are linked via `hand_id`:

```
hands.jsonl (hand_id)
    ← hand_players.jsonl (hand_id)  # Foreign key
    ← actions.jsonl (hand_id)        # Foreign key
```

Example query:
- Find all players in hand "wsop_2025_day1_table1_h001"
  → Filter hand_players.jsonl where hand_id == "wsop_2025_day1_table1_h001"

---

## 💰 BB (Big Blind) Units

All monetary amounts use Big Blind (BB) units for normalization.

**Conversion Formula**:
```
chips = amount_bb × big_blind
```

**Example** (from metadata.json: big_blind = 100):
- pot_size_bb = 5.4 → pot_chips = 5.4 × 100 = 540 chips
- amount_bb = 12.5 → amount_chips = 12.5 × 100 = 1,250 chips

**Read blind structure from metadata.json**:
```json
{{
  "blind_structure": {{
    "small_blind": 50,
    "big_blind": 100,
    "ante": 0
  }}
}}
```

---

## 📊 Usage Examples

### 1. Download and View

```bash
# Download all files
gsutil -m cp gs://bucket/raw/{tournament_id}/day{day}/table{table}/* .

# View samples (Linux/Mac)
cat {video_id}_hands.jsonl | head -5 | jq .

# View samples (Windows)
type {video_id}_hands.jsonl | jq .
```

### 2. Load into Python

```python
import json

# Load hands
hands = []
with open('{video_id}_hands.jsonl', 'r') as f:
    for line in f:
        hands.append(json.loads(line))

# Convert BB to chips
metadata = json.load(open('metadata.json'))
big_blind = metadata['blind_structure']['big_blind']

for hand in hands:
    if hand.get('pot_size_bb'):
        hand['pot_chips'] = hand['pot_size_bb'] * big_blind
```

### 3. Load into BigQuery

```bash
# Create dataset
bq mk poker_analysis

# Load JSONL files
bq load --source_format=NEWLINE_DELIMITED_JSON \\
  poker_analysis.hands \\
  gs://bucket/raw/{tournament_id}/day{day}/table{table}/{video_id}_hands.jsonl

# Query
bq query "SELECT hand_id, pot_size_bb, winner FROM poker_analysis.hands LIMIT 10"
```

---

## 📖 Documentation

For detailed schema and data pipeline information, see:
- **DB_SCHEMA_HANDOFF.md** - Complete DB schema architecture
- **HANDOFF_COMPLETE.md** - Handoff summary

---

**Data Pipeline**: Gemini AI Video Analysis → JSONL 3 Files + Metadata
**Purpose**: Provide raw data for downstream DB schema design and Vertex AI construction
**Contact**: See project documentation for details
"""


def main():
    """메인 함수 - 테스트용"""
    import argparse

    parser = argparse.ArgumentParser(description="Generate GCS metadata files")
    parser.add_argument("output_dir", help="Output directory with JSONL files")
    parser.add_argument("--video-id", required=True, help="Video ID")
    parser.add_argument("--tournament-id", required=True, help="Tournament ID")
    parser.add_argument("--day", type=int, required=True, help="Day number")
    parser.add_argument("--table", type=int, required=True, help="Table number")

    args = parser.parse_args()

    output_path = Path(args.output_dir)

    # schema.json 생성
    print("Generating schema.json...")
    schema = generate_schema()
    with open(output_path / "schema.json", 'w', encoding='utf-8') as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)
    print(f"  [OK] Created: {output_path / 'schema.json'}")

    # preview.json 생성
    print("\nGenerating preview.json...")
    preview = generate_preview(args.output_dir, max_samples=5)
    with open(output_path / "preview.json", 'w', encoding='utf-8') as f:
        json.dump(preview, f, indent=2, ensure_ascii=False)
    print(f"  [OK] Created: {output_path / 'preview.json'}")

    # README.txt 생성
    print("\nGenerating README.txt...")
    readme = generate_readme(
        video_id=args.video_id,
        tournament_id=args.tournament_id,
        day=args.day,
        table=args.table
    )
    with open(output_path / "README.txt", 'w', encoding='utf-8') as f:
        f.write(readme)
    print(f"  [OK] Created: {output_path / 'README.txt'}")

    print("\n[SUCCESS] All metadata files generated!")


if __name__ == "__main__":
    main()
