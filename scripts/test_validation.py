"""
Test validation pipeline on existing analysis results
"""

import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.validation.validators import ValidationPipeline
from backend.validation.post_processor import PostProcessor


def load_hands_from_jsonl(jsonl_path: str):
    """Load hands from JSONL file"""
    hands = []
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                hand = json.loads(line)
                hands.append(hand)
    return hands


def load_players_from_jsonl(jsonl_path: str):
    """Load players from JSONL file"""
    players = []
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                player = json.loads(line)
                players.append(player)
    return players


def merge_hands_and_players(hands, players):
    """Merge hands and players data"""
    # Group players by hand_id
    players_by_hand = {}
    for player in players:
        hand_id = player['hand_id']
        if hand_id not in players_by_hand:
            players_by_hand[hand_id] = []
        players_by_hand[hand_id].append(player)

    # Add players to hands
    for hand in hands:
        hand_id = hand['hand_id']
        hand['players'] = players_by_hand.get(hand_id, [])

        # Convert field names for validation
        # Rename player fields
        for player in hand['players']:
            player['name'] = player.pop('player_name')
            player['seat'] = player.pop('seat_no')

    return hands


def main():
    # Load existing data
    output_dir = Path("output/wsop_archive_day1_table1")
    hands_path = output_dir / "hands.jsonl"
    players_path = output_dir / "hand_players.jsonl"

    print(f"\n{'='*60}")
    print(f"TESTING VALIDATION PIPELINE")
    print(f"{'='*60}\n")

    print(f"[1/4] Loading existing data...")
    hands = load_hands_from_jsonl(str(hands_path))
    players = load_players_from_jsonl(str(players_path))
    print(f"      Loaded {len(hands)} hands and {len(players)} player records")

    print(f"\n[2/4] Merging hands and players...")
    merged_hands = merge_hands_and_players(hands, players)
    print(f"      Merged {len(merged_hands)} hands")

    # Post-processing
    print(f"\n[3/4] Applying post-processing fixes...")
    post_processor = PostProcessor()
    hands_with_fixes = post_processor.process(merged_hands)

    total_fixes = sum(h.get('auto_fixes_count', 0) for h in hands_with_fixes)
    print(f"      Applied {total_fixes} automatic fixes")

    if total_fixes > 0:
        print(f"\n      Fixes details:")
        for hand in hands_with_fixes:
            fixes = hand.get('auto_fixes_applied', [])
            if fixes:
                print(f"        Hand #{hand.get('hand_number')}:")
                for fix in fixes:
                    print(f"          - {fix}")

    # Validation
    print(f"\n[4/4] Running validation pipeline...")
    validator = ValidationPipeline()
    validated_hands = validator.validate(hands_with_fixes)

    total_errors = sum(h.get('validation_errors_count', 0) for h in validated_hands)
    total_warnings = sum(h.get('validation_warnings_count', 0) for h in validated_hands)
    avg_confidence = sum(h.get('confidence', 0) for h in validated_hands) / len(validated_hands) if validated_hands else 0

    print(f"      Validation complete:")
    print(f"        Total errors: {total_errors}")
    print(f"        Total warnings: {total_warnings}")
    print(f"        Avg confidence: {avg_confidence:.2f}")

    # Results
    print(f"\n{'='*60}")
    print(f"VALIDATION RESULTS")
    print(f"{'='*60}")

    for hand in validated_hands:
        hand_num = hand.get('hand_number', '?')
        confidence = hand.get('confidence', 0)
        errors = hand.get('validation_errors_count', 0)
        warnings = hand.get('validation_warnings_count', 0)
        fixes = hand.get('auto_fixes_count', 0)

        print(f"\nHand #{hand_num}:")
        print(f"  Confidence: {confidence:.2f}")
        print(f"  Errors: {errors}, Warnings: {warnings}, Fixes: {fixes}")

        # Show issues
        issues = hand.get('validation_issues', [])
        if issues:
            print(f"  Issues:")
            for issue in issues:
                severity_icon = "[ERROR]" if issue['severity'] == 'error' else "[WARN]"
                print(f"    {severity_icon} [{issue['category']}] {issue['message']}")
                if issue.get('suggestion'):
                    print(f"       -> Suggested fix: {issue['suggestion']}")

    # Low confidence warning
    low_confidence = [h for h in validated_hands if h.get('confidence', 1.0) < 0.7]
    if low_confidence:
        print(f"\n{'='*60}")
        print(f"[WARNING] {len(low_confidence)} hands have confidence < 0.7")
        print(f"{'='*60}")
        print("These hands require manual QC review:")
        for h in low_confidence:
            print(f"  - Hand #{h.get('hand_number')}: {h.get('confidence', 0):.2f}")

    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"Total hands: {len(validated_hands)}")
    print(f"Auto-fixes: {total_fixes}")
    print(f"Errors: {total_errors}")
    print(f"Warnings: {total_warnings}")
    print(f"Avg confidence: {avg_confidence:.2f}")
    print(f"Needs QC review: {len(low_confidence)} hands")
    print()


if __name__ == "__main__":
    main()
