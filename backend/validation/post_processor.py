"""
Post-processing to auto-fix common validation errors
"""

import re
from typing import List, Dict, Optional
from .validators import CardFormatValidator


class PostProcessor:
    """Auto-fix common validation errors"""

    def __init__(self):
        self.card_validator = CardFormatValidator()

    def process(self, hands: List[dict]) -> List[dict]:
        """
        Process hands and apply auto-fixes

        Returns:
            List of hands with fixes applied and metadata:
            - auto_fixes_applied: List[str] - description of fixes
        """
        results = []

        for hand in hands:
            fixes = []

            # Fix card formats
            card_fixes = self._fix_card_formats(hand)
            fixes.extend(card_fixes)

            # Fix timestamp inconsistencies
            timestamp_fixes = self._fix_timestamps(hand)
            fixes.extend(timestamp_fixes)

            # Add metadata
            hand['auto_fixes_applied'] = fixes
            hand['auto_fixes_count'] = len(fixes)

            results.append(hand)

        return results

    def _fix_card_formats(self, hand: dict) -> List[str]:
        """Auto-fix card format errors"""
        fixes = []

        # Fix board cards
        board_cards = hand.get('board_cards', [])
        for i, card in enumerate(board_cards):
            if not self.card_validator._is_valid_card(card):
                suggestion = self.card_validator._suggest_correction(card)
                if suggestion:
                    hand['board_cards'][i] = suggestion
                    fixes.append(f"Fixed board card: '{card}' → '{suggestion}'")

        # Fix player hole cards
        for player in hand.get('players', []):
            player_name = player.get('player_name', 'unknown')
            hole_cards = player.get('hole_cards', [])
            for i, card in enumerate(hole_cards):
                if not self.card_validator._is_valid_card(card):
                    suggestion = self.card_validator._suggest_correction(card)
                    if suggestion:
                        player['hole_cards'][i] = suggestion
                        fixes.append(f"Fixed hole card for {player_name}: '{card}' → '{suggestion}'")

        return fixes

    def _fix_timestamps(self, hand: dict) -> List[str]:
        """Fix timestamp inconsistencies"""
        fixes = []

        start = hand.get('start_sec')
        end = hand.get('end_sec')

        # If street timestamps are outside hand range, set to null
        for street in ['flop_timestamp', 'turn_timestamp', 'river_timestamp']:
            ts = hand.get(street)
            if ts is not None and start is not None and end is not None:
                if ts < start or ts > end:
                    hand[street] = None
                    fixes.append(f"Removed invalid {street}: {ts} (outside {start}-{end})")

        return fixes
