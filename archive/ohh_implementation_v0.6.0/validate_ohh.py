#!/usr/bin/env python3
"""
OHH Format Validator

Validates JSON file against Open Hand History v1.4.7 specification.

Usage:
    python scripts/validate_ohh.py output/wsop_complete_day1_table1.ohh.json
"""

import json
import argparse
from pathlib import Path
from typing import List, Dict, Any


class OHHValidator:
    """Validator for Open Hand History v1.4.7 format"""

    def __init__(self):
        self.errors = []
        self.warnings = []
        self.validated_hands = 0

    def validate_file(self, file_path: str) -> bool:
        """
        Validate OHH JSON file

        Returns:
            True if valid, False otherwise
        """
        path = Path(file_path)

        if not path.exists():
            self.errors.append(f"File not found: {file_path}")
            return False

        # Load JSON
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            self.errors.append(f"Invalid JSON: {e}")
            return False

        # Validate structure
        if not isinstance(data, list):
            self.errors.append("Root must be an array of hands")
            return False

        # Validate each hand
        for idx, hand_obj in enumerate(data, 1):
            self._validate_hand(hand_obj, idx)

        return len(self.errors) == 0

    def _validate_hand(self, hand_obj: Dict, hand_index: int):
        """Validate single hand object"""
        # Check OHH wrapper
        if 'ohh' not in hand_obj:
            self.errors.append(f"Hand {hand_index}: Missing 'ohh' wrapper")
            return

        ohh = hand_obj['ohh']

        # Required fields
        required_fields = [
            'spec_version',
            'site_name',
            'game_number',
            'start_date_utc',
            'game_type',
            'bet_limit',
            'players',
            'rounds',
            'pots'
        ]

        for field in required_fields:
            if field not in ohh:
                self.errors.append(f"Hand {hand_index}: Missing required field '{field}'")

        # Validate spec version
        if ohh.get('spec_version') != '1.4.7':
            self.warnings.append(f"Hand {hand_index}: Spec version '{ohh.get('spec_version')}' (expected '1.4.7')")

        # Validate bet_limit
        if 'bet_limit' in ohh:
            self._validate_bet_limit(ohh['bet_limit'], hand_index)

        # Validate players
        if 'players' in ohh:
            if not isinstance(ohh['players'], list) or len(ohh['players']) == 0:
                self.errors.append(f"Hand {hand_index}: 'players' must be non-empty array")
            else:
                for pidx, player in enumerate(ohh['players'], 1):
                    self._validate_player(player, hand_index, pidx)

        # Validate rounds
        if 'rounds' in ohh:
            if not isinstance(ohh['rounds'], list):
                self.errors.append(f"Hand {hand_index}: 'rounds' must be array")
            else:
                for ridx, round_obj in enumerate(ohh['rounds'], 1):
                    self._validate_round(round_obj, hand_index, ridx)

        # Validate pots
        if 'pots' in ohh:
            if not isinstance(ohh['pots'], list) or len(ohh['pots']) == 0:
                self.errors.append(f"Hand {hand_index}: 'pots' must be non-empty array")
            else:
                for pidx, pot in enumerate(ohh['pots'], 1):
                    self._validate_pot(pot, hand_index, pidx)

        self.validated_hands += 1

    def _validate_bet_limit(self, bet_limit: Dict, hand_index: int):
        """Validate bet_limit object"""
        required = ['limit_type', 'small_blind', 'big_blind']
        for field in required:
            if field not in bet_limit:
                self.errors.append(f"Hand {hand_index}: bet_limit missing '{field}'")

        # Validate limit_type
        valid_types = ['NL', 'PL', 'FL']
        if bet_limit.get('limit_type') not in valid_types:
            self.errors.append(f"Hand {hand_index}: Invalid limit_type '{bet_limit.get('limit_type')}' (must be NL/PL/FL)")

    def _validate_player(self, player: Dict, hand_index: int, player_index: int):
        """Validate player object"""
        required = ['id', 'seat', 'name', 'starting_stack']
        for field in required:
            if field not in player:
                self.errors.append(f"Hand {hand_index}, Player {player_index}: Missing '{field}'")

        # Validate starting_stack is number
        if 'starting_stack' in player and not isinstance(player['starting_stack'], (int, float)):
            self.errors.append(f"Hand {hand_index}, Player {player_index}: starting_stack must be number")

    def _validate_round(self, round_obj: Dict, hand_index: int, round_index: int):
        """Validate round object"""
        required = ['street', 'cards', 'actions']
        for field in required:
            if field not in round_obj:
                self.errors.append(f"Hand {hand_index}, Round {round_index}: Missing '{field}'")

        # Validate street
        valid_streets = ['preflop', 'flop', 'turn', 'river']
        if round_obj.get('street') not in valid_streets:
            self.errors.append(f"Hand {hand_index}, Round {round_index}: Invalid street '{round_obj.get('street')}'")

        # Validate cards is array
        if 'cards' in round_obj and not isinstance(round_obj['cards'], list):
            self.errors.append(f"Hand {hand_index}, Round {round_index}: 'cards' must be array")

        # Validate actions
        if 'actions' in round_obj:
            if not isinstance(round_obj['actions'], list):
                self.errors.append(f"Hand {hand_index}, Round {round_index}: 'actions' must be array")
            else:
                for aidx, action in enumerate(round_obj['actions'], 1):
                    self._validate_action(action, hand_index, round_index, aidx)

    def _validate_action(self, action: Dict, hand_index: int, round_index: int, action_index: int):
        """Validate action object"""
        required = ['action_number', 'player_id', 'action', 'amount', 'is_allin']
        for field in required:
            if field not in action:
                self.errors.append(f"Hand {hand_index}, Round {round_index}, Action {action_index}: Missing '{field}'")

        # Validate action type
        valid_actions = ['fold', 'check', 'bet', 'call', 'raise']
        if action.get('action') not in valid_actions:
            self.warnings.append(f"Hand {hand_index}, Round {round_index}, Action {action_index}: Unusual action '{action.get('action')}'")

    def _validate_pot(self, pot: Dict, hand_index: int, pot_index: int):
        """Validate pot object"""
        required = ['number', 'amount', 'player_wins']
        for field in required:
            if field not in pot:
                self.errors.append(f"Hand {hand_index}, Pot {pot_index}: Missing '{field}'")

        # Validate player_wins
        if 'player_wins' in pot:
            if not isinstance(pot['player_wins'], list):
                self.errors.append(f"Hand {hand_index}, Pot {pot_index}: 'player_wins' must be array")

    def print_report(self):
        """Print validation report"""
        print(f"\n{'='*60}")
        print(f"  OHH Validation Report")
        print(f"{'='*60}\n")
        print(f"Hands Validated: {self.validated_hands}")
        print(f"Errors: {len(self.errors)}")
        print(f"Warnings: {len(self.warnings)}")

        if self.errors:
            print(f"\n{'='*60}")
            print(f"  ERRORS ({len(self.errors)})")
            print(f"{'='*60}")
            for error in self.errors:
                print(f"  [X] {error}")

        if self.warnings:
            print(f"\n{'='*60}")
            print(f"  WARNINGS ({len(self.warnings)})")
            print(f"{'='*60}")
            for warning in self.warnings:
                print(f"  [!] {warning}")

        if not self.errors and not self.warnings:
            print(f"\n[OK] All checks passed! OHH format is valid.")
        elif not self.errors:
            print(f"\n[OK] No errors found (only warnings).")
        else:
            print(f"\n[ERROR] Validation failed. Please fix errors above.")


def main():
    parser = argparse.ArgumentParser(
        description="Validate OHH (Open Hand History) JSON file"
    )
    parser.add_argument(
        'file',
        help="OHH JSON file to validate"
    )

    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f"  OHH Validator v1.0")
    print(f"{'='*60}\n")
    print(f"File: {args.file}\n")

    validator = OHHValidator()
    is_valid = validator.validate_file(args.file)
    validator.print_report()

    return 0 if is_valid else 1


if __name__ == "__main__":
    exit(main())
