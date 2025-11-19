#!/usr/bin/env python3
"""
JSONL to Open Hand History (OHH) v1.4.7 Converter

Converts poker hand data from 3 JSONL files to industry-standard OHH format.

Usage:
    python scripts/convert_to_ohh.py --input output/wsop_complete_day1_table1
    python scripts/convert_to_ohh.py --input output/wsop_complete_day1_table1 --output output/ohh/
"""

import json
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime


class OHHConverter:
    """Converter from JSONL format to Open Hand History v1.4.7"""

    def __init__(self):
        self.spec_version = "1.4.7"
        self.site_name = "WSOP"  # Default, can be overridden

    def convert_directory(self, input_dir: str, video_id: Optional[str] = None) -> List[Dict]:
        """
        Convert 3 JSONL files from a directory to OHH format

        Args:
            input_dir: Directory containing hands.jsonl, hand_players.jsonl, actions.jsonl
            video_id: Optional video ID (extracted from directory name if not provided)

        Returns:
            List of OHH hand objects
        """
        input_path = Path(input_dir)

        if not input_path.exists():
            raise FileNotFoundError(f"Directory not found: {input_dir}")

        # Extract video_id from directory name if not provided
        if not video_id:
            video_id = input_path.name

        # Read JSONL files
        hands = self._read_jsonl(input_path / "hands.jsonl")
        players = self._read_jsonl(input_path / "hand_players.jsonl")
        actions = self._read_jsonl(input_path / "actions.jsonl")

        print(f"[*] Loaded {len(hands)} hands, {len(players)} player records, {len(actions)} actions")

        # Convert each hand
        ohh_hands = []
        for hand in hands:
            ohh_hand = self._convert_hand(hand, players, actions, video_id)
            ohh_hands.append(ohh_hand)

        print(f"[OK] Converted {len(ohh_hands)} hands to OHH format")
        return ohh_hands

    def _read_jsonl(self, file_path: Path) -> List[Dict]:
        """Read JSONL file"""
        if not file_path.exists():
            print(f"[WARNING] File not found: {file_path}, returning empty list")
            return []

        data = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    data.append(json.loads(line))
        return data

    def _convert_hand(
        self,
        hand: Dict,
        all_players: List[Dict],
        all_actions: List[Dict],
        video_id: str
    ) -> Dict:
        """Convert single hand to OHH format"""
        hand_id = hand['hand_id']

        # Filter players and actions for this hand
        hand_players = [p for p in all_players if p['hand_id'] == hand_id]
        hand_actions = [a for a in all_actions if a['hand_id'] == hand_id]

        # Build OHH object
        ohh_hand = {
            "spec_version": self.spec_version,
            "internal_version": "qwen_hand_analysis_v0.5.5",

            # Site info
            "site_name": self.site_name,
            "network_name": "WSOP",

            # Game identification
            "game_number": hand_id,
            "start_date_utc": self._create_timestamp(video_id, hand['start_sec']),

            # Game type
            "game_type": "Hold'em",
            "table_name": video_id,
            "table_size": hand.get('players_count', 9),
            "game_format": "Tournament",  # Assuming tournament

            # Bet limit
            "bet_limit": self._create_bet_limit(),

            # Currency
            "currency": "chips",

            # Button position (dealer seat)
            "dealer_seat": self._estimate_dealer_seat(hand_players),

            # Players
            "players": self._convert_players(hand_players),

            # Rounds (streets)
            "rounds": self._build_rounds(hand, hand_actions),

            # Pots
            "pots": self._build_pots(hand, hand_players)
        }

        return {"ohh": ohh_hand}

    def _create_timestamp(self, video_id: str, start_sec: float) -> str:
        """
        Create ISO 8601 timestamp

        Format: YYYY-MM-DDTHH:MM:SSZ
        Since we don't have real date, use video_id + timestamp
        """
        # Try to extract date from video_id (e.g., wsop_2025_day1_table1)
        # For now, use placeholder
        date_str = "2025-01-18"  # Default

        # Convert seconds to HH:MM:SS
        hours = int(start_sec // 3600)
        minutes = int((start_sec % 3600) // 60)
        seconds = int(start_sec % 60)

        return f"{date_str}T{hours:02d}:{minutes:02d}:{seconds:02d}Z"

    def _create_bet_limit(self) -> Dict:
        """
        Create bet limit object

        Assuming No-Limit with BB=100 chips (1 BB)
        """
        return {
            "limit_type": "NL",  # No-Limit
            "small_blind": 50,
            "big_blind": 100,
            "min_buy_in": 5000,
            "max_buy_in": 10000
        }

    def _estimate_dealer_seat(self, players: List[Dict]) -> int:
        """
        Estimate dealer seat

        Since we don't have button position, estimate from seat_no
        Returns 0 if no seat info available
        """
        seats = [p.get('seat_no') for p in players if p.get('seat_no')]
        if seats:
            return min(seats)  # First seat as default
        return 0

    def _convert_players(self, hand_players: List[Dict]) -> List[Dict]:
        """Convert players to OHH format"""
        ohh_players = []

        for idx, player in enumerate(hand_players, 1):
            player_id = self._normalize_player_name(player['player_name'])

            # Convert stack from BB to chips (multiply by 100)
            starting_stack = 0
            if player.get('starting_stack_bb'):
                starting_stack = int(player['starting_stack_bb'] * 100)

            ohh_player = {
                "id": player_id,
                "seat": player.get('seat_no') or idx,
                "name": player['player_name'],
                "starting_stack": starting_stack,
                "is_sitting_out": False
            }

            ohh_players.append(ohh_player)

        return ohh_players

    def _normalize_player_name(self, name: str) -> str:
        """
        Normalize player name to ID

        Example: "Phil Hellmuth" -> "player_phil_hellmuth"
        """
        normalized = name.lower().replace(' ', '_').replace("'", "")
        return f"player_{normalized}"

    def _build_rounds(self, hand: Dict, actions: List[Dict]) -> List[Dict]:
        """
        Build rounds (streets) with cards and actions

        OHH Format:
        {
          "street": "preflop" | "flop" | "turn" | "river",
          "cards": ["As", "Kd", "7c"],
          "actions": [...]
        }
        """
        rounds = []

        # Group actions by street
        streets = ["PREFLOP", "FLOP", "TURN", "RIVER"]
        street_map = {
            "PREFLOP": "preflop",
            "FLOP": "flop",
            "TURN": "turn",
            "RIVER": "river"
        }

        board_cards = hand.get('board_cards', [])

        for street in streets:
            street_actions = [a for a in actions if a.get('street') == street]

            # Skip empty streets
            if not street_actions and street != "PREFLOP":
                # Check if this street was dealt
                if street == "FLOP" and not hand.get('flop_timestamp'):
                    break
                if street == "TURN" and not hand.get('turn_timestamp'):
                    break
                if street == "RIVER" and not hand.get('river_timestamp'):
                    break

            # Get cards for this street
            cards = []
            if street == "FLOP" and len(board_cards) >= 3:
                cards = board_cards[:3]
            elif street == "TURN" and len(board_cards) >= 4:
                cards = [board_cards[3]]
            elif street == "RIVER" and len(board_cards) >= 5:
                cards = [board_cards[4]]

            # Convert actions
            ohh_actions = []
            for idx, action in enumerate(street_actions, 1):
                ohh_action = self._convert_action(action, idx)
                ohh_actions.append(ohh_action)

            round_obj = {
                "street": street_map[street],
                "cards": cards,
                "actions": ohh_actions
            }

            rounds.append(round_obj)

        return rounds

    def _convert_action(self, action: Dict, action_number: int) -> Dict:
        """
        Convert action to OHH format

        OHH Action:
        {
          "action_number": 1,
          "player_id": "player_phil_hellmuth",
          "action": "fold" | "check" | "bet" | "call" | "raise",
          "amount": 1500,
          "is_allin": false,
          "cards": ["As", "Kd"]  // Optional, for showdown
        }
        """
        player_id = self._normalize_player_name(action['player_name'])
        action_type = action['action_type'].lower()

        # Map action types
        action_map = {
            'fold': 'fold',
            'check': 'check',
            'call': 'call',
            'bet': 'bet',
            'raise': 'raise',
            'all-in': 'raise'  # All-in treated as raise
        }

        ohh_action_type = action_map.get(action_type, action_type)

        # Convert amount from BB to chips
        amount = 0
        if action.get('amount_bb'):
            amount = int(action['amount_bb'] * 100)

        ohh_action = {
            "action_number": action_number,
            "player_id": player_id,
            "action": ohh_action_type,
            "amount": amount,
            "is_allin": action_type == 'all-in'
        }

        return ohh_action

    def _build_pots(self, hand: Dict, players: List[Dict]) -> List[Dict]:
        """
        Build pots array

        OHH Pot:
        {
          "number": 1,
          "amount": 4500,
          "rake": 45,
          "player_wins": [
            {"player_id": "player_green", "win_amount": 4455}
          ]
        }
        """
        pots = []

        # Main pot
        pot_amount = 0
        if hand.get('pot_size_bb'):
            pot_amount = int(hand['pot_size_bb'] * 100)

        # Calculate rake (typically 5% for cash games, 0 for tournaments)
        rake = 0  # Assume tournament (0 rake)

        # Find winners
        winner_name = hand.get('winner')
        player_wins = []

        if winner_name:
            winner_id = self._normalize_player_name(winner_name)
            win_amount = pot_amount - rake

            player_wins.append({
                "player_id": winner_id,
                "win_amount": win_amount
            })

        main_pot = {
            "number": 1,
            "amount": pot_amount,
            "rake": rake,
            "player_wins": player_wins
        }

        pots.append(main_pot)

        return pots

    def save_ohh(self, ohh_hands: List[Dict], output_path: str):
        """
        Save OHH hands to JSON file

        Args:
            ohh_hands: List of OHH hand objects
            output_path: Output file path (.json or .ohh)
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(ohh_hands, f, indent=2, ensure_ascii=False)

        print(f"[OK] Saved {len(ohh_hands)} hands to {output_path}")
        print(f"    File size: {output_file.stat().st_size / 1024:.1f} KB")


def main():
    parser = argparse.ArgumentParser(
        description="Convert JSONL poker hands to Open Hand History (OHH) v1.4.7 format"
    )
    parser.add_argument(
        '--input',
        required=True,
        help="Input directory containing hands.jsonl, hand_players.jsonl, actions.jsonl"
    )
    parser.add_argument(
        '--output',
        help="Output file path (default: {input_dir}.ohh.json)"
    )
    parser.add_argument(
        '--site-name',
        default="WSOP",
        help="Poker site name (default: WSOP)"
    )
    parser.add_argument(
        '--pretty',
        action='store_true',
        help="Pretty print JSON (default: compact)"
    )

    args = parser.parse_args()

    # Create converter
    converter = OHHConverter()
    converter.site_name = args.site_name

    # Determine output path
    if args.output:
        output_path = args.output
    else:
        input_path = Path(args.input)
        output_path = f"output/{input_path.name}.ohh.json"

    print(f"\n{'='*60}")
    print(f"  JSONL → OHH Converter v1.0")
    print(f"{'='*60}\n")
    print(f"Input:  {args.input}")
    print(f"Output: {output_path}\n")

    # Convert
    try:
        ohh_hands = converter.convert_directory(args.input)
        converter.save_ohh(ohh_hands, output_path)

        print(f"\n{'='*60}")
        print(f"  Conversion Complete!")
        print(f"{'='*60}\n")
        print(f"OHH Spec Version: {converter.spec_version}")
        print(f"Total Hands: {len(ohh_hands)}")
        print(f"\nNext steps:")
        print(f"  1. Validate: Open {output_path} and check format")
        print(f"  2. Upload to GCS: gsutil cp {output_path} gs://poker-ohh/")
        print(f"  3. Share with MAM team")

    except Exception as e:
        print(f"\n[ERROR] Conversion failed: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
