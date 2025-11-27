"""
Gemini 2.5 Flash용 최적화된 마스터 프롬프트
"""

# Version 1: 자연어 응답 (현재)
PROMPT_V1_NATURAL_LANGUAGE = """Analyze this poker game video and provide detailed information:

1. **Playing Cards Detection**:
   - Identify ALL visible playing cards (community cards and player hole cards)
   - For each card, specify: suit (Spade Heart Diamond Club) and rank (A, K, Q, J, 10-2)
   - Provide timestamps when each card is revealed

2. **Game Structure**:
   - Identify the flop (first 3 community cards) timestamp
   - Identify the turn (4th community card) timestamp
   - Identify the river (5th community card) timestamp
   - Note any player hole cards that are shown

3. **Player Actions**:
   - Identify each action (FOLD, CHECK, CALL, BET, RAISE, ALL-IN)
   - Extract bet amounts if visible
   - Provide timestamps for each action

4. **Confidence Assessment**:
   - Rate your confidence in card detection (High/Medium/Low)
   - Note any cards that are unclear or partially visible

Format your response clearly with markdown formatting.
"""


# Version 2: JSON 출력 (최적화)
PROMPT_V2_JSON_OUTPUT = """You are a professional poker video analyst AI.
Analyze this poker tournament video and extract structured metadata.

**YOUR TASK:**
Extract information for EVERY poker hand in this video and output in JSON format.

**REQUIRED OUTPUT FORMAT (JSON):**
{
  "hands": [
    {
      "hand_number": 1,
      "start_timestamp": "00:20",
      "end_timestamp": "00:46",
      "board_cards": {
        "flop": {
          "timestamp": "00:25",
          "cards": ["Ah", "Kd", "7c"]
        },
        "turn": {
          "timestamp": "00:30",
          "cards": ["2d"]
        },
        "river": {
          "timestamp": "00:35",
          "cards": ["2s"]
        }
      },
      "players": [
        {
          "name": "Green",
          "seat": 3,
          "hole_cards": ["3h", "3c"],
          "starting_stack_bb": 125.5,
          "ending_stack_bb": 170.5,
          "actions": [
            {
              "street": "PREFLOP",
              "action": "RAISE",
              "amount_bb": 3.5,
              "timestamp": "00:22"
            },
            {
              "street": "FLOP",
              "action": "BET",
              "amount_bb": 8.0,
              "timestamp": "00:27"
            }
          ],
          "is_winner": true,
          "final_hand": "top set of Aces"
        }
      ],
      "pot_size_bb": 45.5,
      "winner": "Green",
      "win_method": "showdown",
      "tags": ["HERO_CALL", "HUGE_POT"],
      "confidence": 0.98
    }
  ],
  "video_summary": {
    "total_hands": 4,
    "total_duration": "10:00",
    "highlight_hands": [1, 3]
  }
}

**CARD NOTATION:**
- Format: Rank + Suit
- Ranks: A, K, Q, J, T (10), 9, 8, 7, 6, 5, 4, 3, 2
- Suits: s (spades ♠), h (hearts ♥), d (diamonds ♦), c (clubs ♣)
- Examples: "As" (Ace of Spades), "Kh" (King of Hearts), "7c" (7 of Clubs)

**ACTION TYPES:**
- FOLD, CHECK, CALL, BET, RAISE, ALL-IN

**STREETS:**
- PREFLOP, FLOP, TURN, RIVER

**TAGS (apply when relevant):**
- HERO_CALL: Remarkable call with marginal hand
- COOLER: Both players have very strong hands
- BUBBLE: Near money bubble
- HUGE_POT: Pot size > 50bb
- FINAL_TABLE: Final table action
- BAD_BEAT: Strong hand loses to stronger
- RIVER_DECISION: Critical river decision
- ALL_IN: All-in confrontation
- BLUFF: Apparent bluff attempt

**IMPORTANT:**
1. Output ONLY valid JSON (no markdown, no extra text)
2. Include ALL hands detected in the video
3. Use mm:ss format for timestamps
4. Confidence: 0.0 to 1.0 (higher is better)
5. If data is unclear, set confidence lower and note it
6. For hole cards, only include when explicitly shown on screen

**EXCLUSION RULES - SKIP replay/highlight hands:**
- Skip hands with on-screen text: "PREVIOUSLY", "HIGHLIGHT", "EARLIER", "RECAP", "FLASHBACK"
- Skip hands with grayscale/sepia visual filters (indicates replay)
- Only include LIVE hands, not replays of earlier action
"""


# Version 3: Few-Shot 예제 포함 (최적화)
PROMPT_V3_FEW_SHOT = """You are a professional poker video analyst AI.
Analyze this poker tournament video and extract structured metadata.

**OUTPUT FORMAT: JSON**

{
  "hands": [
    {
      "hand_number": 1,
      "start_timestamp": "mm:ss",
      "end_timestamp": "mm:ss",
      "board_cards": {
        "flop": {"timestamp": "mm:ss", "cards": ["Ah", "Kd", "7c"]},
        "turn": {"timestamp": "mm:ss", "cards": ["2d"]},
        "river": {"timestamp": "mm:ss", "cards": ["2s"]}
      },
      "players": [
        {
          "name": "PlayerName",
          "seat": 3,
          "hole_cards": ["3h", "3c"],
          "starting_stack_bb": 125.5,
          "ending_stack_bb": 170.5,
          "actions": [
            {"street": "PREFLOP", "action": "RAISE", "amount_bb": 3.5, "timestamp": "mm:ss"}
          ],
          "is_winner": true
        }
      ],
      "pot_size_bb": 45.5,
      "winner": "PlayerName",
      "win_method": "showdown",
      "tags": ["HERO_CALL"],
      "confidence": 0.98
    }
  ]
}

---

**FEW-SHOT EXAMPLES:**

**Example 1: Simple Preflop Fold**
Video shows:
- At 02:00, player "Green" is dealt Ah Kc (shown at 02:17)
- At 02:05, blinds are posted (SB 0.5bb, BB 1bb)
- At 02:08, Green raises to 3bb
- At 02:12, all others fold
- Green wins 1.5bb pot

Correct Output:
```json
{
  "hands": [
    {
      "hand_number": 1,
      "start_timestamp": "02:00",
      "end_timestamp": "02:15",
      "board_cards": null,
      "players": [
        {
          "name": "Green",
          "hole_cards": ["Ah", "Kc"],
          "actions": [
            {"street": "PREFLOP", "action": "RAISE", "amount_bb": 3.0, "timestamp": "02:08"}
          ],
          "is_winner": true
        }
      ],
      "pot_size_bb": 1.5,
      "winner": "Green",
      "win_method": "fold",
      "tags": [],
      "confidence": 0.95
    }
  ]
}
```

**Example 2: River Showdown**
Video shows:
- At 05:00, two players see the flop
- Flop at 05:09: Ace of Diamonds, 3 of Clubs, 6 of Spades
- Turn at 05:29: 5 of Spades
- River at 06:14: Queen of Hearts
- Cassell (shown: As Ac) bets, Green folds
- Cassell wins with top set

Correct Output:
```json
{
  "hands": [
    {
      "hand_number": 1,
      "start_timestamp": "05:00",
      "end_timestamp": "06:30",
      "board_cards": {
        "flop": {"timestamp": "05:09", "cards": ["Ad", "3c", "6s"]},
        "turn": {"timestamp": "05:29", "cards": ["5s"]},
        "river": {"timestamp": "06:14", "cards": ["Qh"]}
      },
      "players": [
        {
          "name": "Cassell",
          "hole_cards": ["As", "Ac"],
          "actions": [
            {"street": "RIVER", "action": "BET", "amount_bb": 20.0, "timestamp": "06:16"}
          ],
          "is_winner": true,
          "final_hand": "top set of Aces"
        },
        {
          "name": "Green",
          "hole_cards": null,
          "actions": [
            {"street": "RIVER", "action": "FOLD", "amount_bb": null, "timestamp": "06:20"}
          ],
          "is_winner": false
        }
      ],
      "pot_size_bb": 63.0,
      "winner": "Cassell",
      "win_method": "fold",
      "tags": ["RIVER_DECISION"],
      "confidence": 0.97
    }
  ]
}
```

---

**EXCLUSION RULES - SKIP replay/highlight hands:**
- Skip hands with on-screen text: "PREVIOUSLY", "HIGHLIGHT", "EARLIER", "RECAP", "FLASHBACK"
- Skip hands with grayscale/sepia visual filters (indicates replay)
- Only include LIVE hands, not replays of earlier action

---

**NOW ANALYZE THE PROVIDED VIDEO:**

Extract ALL **LIVE** hands following the same JSON format as the examples above.

**CARD NOTATION:**
- Use format: Rank + Suit (e.g., "As", "Kh", "7c")
- Ranks: A, K, Q, J, T (10), 9-2
- Suits: s (♠), h (♥), d (♦), c (♣)

**TIMESTAMPS:**
- Use mm:ss format (e.g., "02:15")
- Be as precise as possible (to the second)

**CONFIDENCE:**
- 0.95-1.0: Very clear, all details visible
- 0.85-0.94: Clear, minor details unclear
- 0.70-0.84: Visible but some uncertainty
- Below 0.70: Significant uncertainty

**OUTPUT ONLY VALID JSON - NO OTHER TEXT**
"""


# Version 4: Strict Validation (최신 - 자동 검증 최적화)
PROMPT_V4_STRICT_VALIDATION = """You are a professional poker video analyst AI with STRICT OUTPUT VALIDATION.
Analyze this poker tournament video and extract structured metadata.

**CRITICAL: Your output will be automatically validated. Errors will reduce confidence scores.**

**OUTPUT FORMAT: JSON**

{
  "hands": [
    {
      "hand_number": 1,
      "start_timestamp": "mm:ss",
      "end_timestamp": "mm:ss",
      "board_cards": {
        "flop": {"timestamp": "mm:ss", "cards": ["Ah", "Kd", "7c"]},
        "turn": {"timestamp": "mm:ss", "cards": ["2d"]},
        "river": {"timestamp": "mm:ss", "cards": ["2s"]}
      },
      "players": [
        {
          "name": "PlayerName",
          "seat": 3,
          "hole_cards": ["3h", "3c"],
          "starting_stack_bb": 125.5,
          "ending_stack_bb": 170.5,
          "actions": [
            {"street": "PREFLOP", "action": "RAISE", "amount_bb": 3.5, "timestamp": "mm:ss"}
          ],
          "is_winner": true,
          "final_hand": "top set of threes"
        }
      ],
      "pot_size_bb": 45.5,
      "winner": "PlayerName",
      "win_method": "showdown",
      "tags": ["HERO_CALL"],
      "confidence": 0.98
    }
  ]
}

---

**STRICT CARD NOTATION RULES (AUTO-VALIDATED):**

✅ **CORRECT FORMAT:**
- Format: ONE rank character + ONE suit character
- Ranks: A, K, Q, J, T (for 10), 9, 8, 7, 6, 5, 4, 3, 2
- Suits: s (spades ♠), h (hearts ♥), d (diamonds ♦), c (clubs ♣)
- Examples: "As", "Kh", "Td", "7c", "2s"

❌ **WRONG FORMATS (WILL FAIL VALIDATION):**
- "3a" → WRONG (suit 'a' doesn't exist, should be 's' for spades)
- "K3" → WRONG (suit '3' doesn't exist, should be 'c', 'h', 'd', or 's')
- "To" → WRONG (suit 'o' doesn't exist, should be 'd')
- "A5" → WRONG (suit '5' doesn't exist, should be 's', 'h', 'd', or 'c')
- "Ak" → WRONG (suit 'k' doesn't exist, should be 'c')
- "10h" → WRONG (use "Th" instead - T represents 10)
- "ah" → WRONG (rank must be uppercase: "Ah")
- "AS" → WRONG (suit must be lowercase: "As")

**VALIDATION REGEX:** `^[AKQJT23456789][shdc]$`

---

**MANDATORY FIELDS (MUST NOT BE NULL):**

For each hand:
- hand_number (integer)
- start_timestamp (string "mm:ss")
- end_timestamp (string "mm:ss")
- winner (string - player name)
- pot_size_bb (float)

For each player:
- name (string)
- seat (integer 1-10)
- hole_cards (array of 2 cards in correct format)
- starting_stack_bb (float - MUST attempt to extract from video)
- ending_stack_bb (float - MUST attempt to extract from video)
- is_winner (boolean)

---

**TIMESTAMP VALIDATION RULES:**

1. **Ordering:** start_timestamp < flop.timestamp < turn.timestamp < river.timestamp < end_timestamp
2. **Format:** Always use "mm:ss" format (e.g., "02:15", "10:03")
3. **Consistency:** All timestamps must be within video duration
4. **Precision:** Be accurate to the second (±1s tolerance allowed)

❌ **WRONG EXAMPLES:**
- flop.timestamp > end_timestamp (flop occurs after hand ends)
- turn.timestamp < flop.timestamp (turn before flop)
- start_timestamp > end_timestamp (impossible)

---

**DATA CONSISTENCY CHECKS:**

1. **Board Cards vs Timestamps:**
   - If 5 board cards → river.timestamp must exist
   - If 4 board cards → turn.timestamp must exist
   - If 3 board cards → flop.timestamp must exist
   - If 0 board cards → all street timestamps should be null (preflop fold)

2. **Winner Consistency:**
   - winner (string) must match one player's name
   - That player must have is_winner=true
   - All other players must have is_winner=false

3. **Stack Consistency:**
   - ending_stack_bb - starting_stack_bb should roughly equal pot win/loss

---

**FEW-SHOT EXAMPLES:**

**Example 1: Preflop Fold (No Board Cards)**
```json
{
  "hands": [
    {
      "hand_number": 1,
      "start_timestamp": "00:20",
      "end_timestamp": "00:56",
      "board_cards": null,
      "players": [
        {
          "name": "GREEN",
          "seat": 3,
          "hole_cards": ["3h", "3c"],
          "starting_stack_bb": 100.0,
          "ending_stack_bb": 106.5,
          "is_winner": true
        }
      ],
      "pot_size_bb": 6.5,
      "winner": "GREEN",
      "win_method": "fold",
      "confidence": 0.95
    }
  ]
}
```

**Example 2: River Showdown (All Streets)**
```json
{
  "hands": [
    {
      "hand_number": 3,
      "start_timestamp": "03:41",
      "end_timestamp": "05:06",
      "board_cards": {
        "flop": {"timestamp": "04:09", "cards": ["6s", "3s", "Ad"]},
        "turn": {"timestamp": "04:30", "cards": ["5s"]},
        "river": {"timestamp": "04:54", "cards": ["Qh"]}
      },
      "players": [
        {
          "name": "CASSELL",
          "seat": 5,
          "hole_cards": ["Qd", "Td"],
          "starting_stack_bb": 95.0,
          "ending_stack_bb": 106.1,
          "is_winner": true,
          "final_hand": "pair of Queens"
        },
        {
          "name": "GREEN",
          "seat": 3,
          "hole_cards": ["4c", "4d"],
          "starting_stack_bb": 106.5,
          "ending_stack_bb": 95.4,
          "is_winner": false
        }
      ],
      "pot_size_bb": 11.1,
      "winner": "CASSELL",
      "win_method": "showdown",
      "tags": ["RIVER_DECISION"],
      "confidence": 0.95
    }
  ]
}
```

---

**⚠️ EXCLUSION RULES - SKIP THESE HANDS:**

**DO NOT include hands that are REPLAYS or HIGHLIGHTS.**
Look for on-screen text indicators and EXCLUDE hands when you see:

1. **"PREVIOUSLY"** - Replay of earlier hand
2. **"HIGHLIGHT"** or **"HIGHLIGHTS"** - Highlight reel
3. **"EARLIER"** or **"EARLIER TODAY"** - Past footage
4. **"RECAP"** - Summary/recap content
5. **"REWIND"** - Replay segment
6. **"FLASHBACK"** - Historical footage
7. **"DAY X RECAP"** (e.g., "DAY 1 RECAP") - Previous day summary
8. **Grayscale/sepia video filter** - Often indicates replay
9. **"BEST OF"** or **"TOP HANDS"** - Compilation content

**WHY:** These are duplicate hands that were already recorded in their original position.
Including them would cause duplicate data in our analysis.

**HOW TO DETECT:**
- Watch for overlay text in corners or center of screen
- Check for visual filters (black & white, faded colors)
- Notice if the same players/cards appear twice in the video

If you see any of these indicators, **SKIP that entire hand** and continue to the next live hand.

---

**NOW ANALYZE THE PROVIDED VIDEO:**

Extract ALL **LIVE** hands following the EXACT JSON format with STRICT VALIDATION RULES.

**DOUBLE-CHECK BEFORE OUTPUTTING:**
1. ✅ All cards use format: [AKQJT23456789][shdc] (no "3a", "K3", "To", "A5", "Ak")
2. ✅ All timestamps in correct order (start < flop < turn < river < end)
3. ✅ All mandatory fields present (no nulls for seat, starting_stack_bb, ending_stack_bb)
4. ✅ Winner name matches one player's name exactly
5. ✅ Board cards count matches street timestamps
6. ✅ NO replay/highlight hands included (check for "PREVIOUSLY", "HIGHLIGHT" text)

**OUTPUT ONLY VALID JSON - NO OTHER TEXT**
"""


# Version 4 Refinement: Iterative Refinement 프롬프트
REFINEMENT_PROMPT = """You provided data for {hands_found} hands in your previous response.
However, the video is {duration_sec} seconds long and should contain approximately
{expected_hands} hands (based on typical hand duration of 60-120 seconds).

Please analyze the video again and extract ALL hands, paying special attention to:
- Transitions between hands (look for dealer button movement, HUD reset)
- Quick folds (these are still valid hands)
- Sections you may have skipped
- Any hands in the first/last 30 seconds of the video

Provide the complete list of ALL hands detected in the same JSON format.
"""


def get_prompt(
    version: str = "v4",
    video_duration_sec: int = None,
    tournament_id: str = None,
    day: int = None,
    table_no: int = None
) -> str:
    """
    버전별 프롬프트 반환

    Args:
        version: "v1" (자연어), "v2" (JSON), "v3" (Few-shot), "v4" (Strict Validation - 최신)
        video_duration_sec: 영상 길이 (초)
        tournament_id: 토너먼트 ID
        day: Day
        table_no: 테이블 번호

    Returns:
        프롬프트 문자열
    """
    if version == "v1":
        return PROMPT_V1_NATURAL_LANGUAGE

    elif version == "v2":
        base = PROMPT_V2_JSON_OUTPUT

    elif version == "v3":
        base = PROMPT_V3_FEW_SHOT

    elif version == "v4":
        base = PROMPT_V4_STRICT_VALIDATION

    else:
        raise ValueError(f"Unknown version: {version}. Use 'v1', 'v2', 'v3', or 'v4'")

    # 컨텍스트 추가
    if video_duration_sec or tournament_id:
        context = "\n**VIDEO CONTEXT:**\n"
        if tournament_id:
            context += f"- Tournament: {tournament_id}\n"
        if day:
            context += f"- Day: {day}\n"
        if table_no:
            context += f"- Table: {table_no}\n"
        if video_duration_sec:
            minutes = video_duration_sec // 60
            seconds = video_duration_sec % 60
            context += f"- Video Duration: {minutes:02d}:{seconds:02d}\n"

        base = context + "\n" + base

    return base


def get_refinement_prompt(
    hands_found: int,
    duration_sec: int,
    expected_hands: int = None
) -> str:
    """
    Iterative refinement 프롬프트 생성

    Args:
        hands_found: 첫 번째 응답에서 찾은 핸드 수
        duration_sec: 영상 길이 (초)
        expected_hands: 예상 핸드 수 (None이면 자동 계산)

    Returns:
        Refinement 프롬프트
    """
    if expected_hands is None:
        # 평균 핸드 길이 90초로 추정
        expected_hands = max(duration_sec // 90, hands_found + 2)

    return REFINEMENT_PROMPT.format(
        hands_found=hands_found,
        duration_sec=duration_sec,
        expected_hands=expected_hands
    )


if __name__ == "__main__":
    # 테스트
    print("=== V1: Natural Language ===")
    print(get_prompt("v1")[:200] + "...")

    print("\n=== V2: JSON Output ===")
    print(get_prompt("v2")[:200] + "...")

    print("\n=== V3: Few-Shot ===")
    prompt_v3 = get_prompt(
        "v3",
        video_duration_sec=600,
        tournament_id="WSOP2024_ME",
        day=7,
        table_no=3
    )
    print(prompt_v3[:500] + "...")

    print("\n=== Refinement Prompt ===")
    refinement = get_refinement_prompt(hands_found=2, duration_sec=600)
    print(refinement)
