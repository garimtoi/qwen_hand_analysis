"""
Validators for poker hand analysis results
Implements validation rules from deep_poker_understanding_prd.md
"""

import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class ValidationIssue:
    """Single validation issue"""
    severity: str  # 'error' or 'warning'
    category: str  # 'card_format', 'timestamp', 'completeness', 'consistency'
    field: str
    message: str
    suggestion: Optional[str] = None


class CardFormatValidator:
    """Validates card notation format"""

    CARD_PATTERN = r'^[AKQJT23456789][shdc]$'
    VALID_RANKS = set('AKQJT23456789')
    VALID_SUITS = set('shdc')

    def validate(self, hand: dict) -> List[ValidationIssue]:
        """Validate all cards in hand follow correct format"""
        issues = []

        # Validate board cards
        for i, card in enumerate(hand.get('board_cards', [])):
            if not self._is_valid_card(card):
                suggestion = self._suggest_correction(card)
                issues.append(ValidationIssue(
                    severity='error',
                    category='card_format',
                    field=f'board_cards[{i}]',
                    message=f"Invalid card format: '{card}'",
                    suggestion=suggestion
                ))

        # Validate player hole cards
        for player in hand.get('players', []):
            player_name = player.get('player_name', 'unknown')
            for i, card in enumerate(player.get('hole_cards', [])):
                if not self._is_valid_card(card):
                    suggestion = self._suggest_correction(card)
                    issues.append(ValidationIssue(
                        severity='error',
                        category='card_format',
                        field=f'players.{player_name}.hole_cards[{i}]',
                        message=f"Invalid card format: '{card}' for player {player_name}",
                        suggestion=suggestion
                    ))

        return issues

    def _is_valid_card(self, card: str) -> bool:
        """Check if card matches valid format"""
        return bool(re.match(self.CARD_PATTERN, card))

    def _suggest_correction(self, card: str) -> Optional[str]:
        """Suggest correction for invalid card format"""
        if not card or len(card) < 2:
            return None

        # Common OCR errors
        rank = card[0].upper()
        suit = card[1].lower()

        # Fix rank errors
        rank_fixes = {
            '0': 'T',  # "10" -> "T"
            'O': 'Q',  # OCR confusion
            'I': '1',  # OCR confusion
            '1': 'A',  # Sometimes 1 instead of A
        }
        rank = rank_fixes.get(rank, rank)

        # Fix suit errors
        suit_fixes = {
            'a': 's',  # "3a" -> "3s" (OCR error)
            'o': 'c',  # "Ao" -> "Ac"
            'k': 'c',  # "Ak" -> "Ac"
            '3': 'c',  # "K3" -> "Kc"
            '5': 's',  # "A5" -> "As"
        }
        suit = suit_fixes.get(suit, suit)

        corrected = f"{rank}{suit}"
        if self._is_valid_card(corrected):
            return corrected
        return None


class TimestampValidator:
    """Validates timestamp ordering and ranges"""

    def validate(self, hand: dict) -> List[ValidationIssue]:
        """Validate timestamp consistency and ordering"""
        issues = []

        start = hand.get('start_sec')
        end = hand.get('end_sec')
        flop = hand.get('flop_timestamp')
        turn = hand.get('turn_timestamp')
        river = hand.get('river_timestamp')

        # Check required timestamps exist
        if start is None:
            issues.append(ValidationIssue(
                severity='error',
                category='timestamp',
                field='start_sec',
                message="Missing start_sec timestamp"
            ))
        if end is None:
            issues.append(ValidationIssue(
                severity='error',
                category='timestamp',
                field='end_sec',
                message="Missing end_sec timestamp"
            ))

        # Check timestamp ordering
        if start is not None and end is not None:
            if start >= end:
                issues.append(ValidationIssue(
                    severity='error',
                    category='timestamp',
                    field='start_sec,end_sec',
                    message=f"start_sec ({start}) must be < end_sec ({end})"
                ))

            # Check street timestamps are in valid range
            for street_name, street_ts in [('flop', flop), ('turn', turn), ('river', river)]:
                if street_ts is not None:
                    if street_ts < start:
                        issues.append(ValidationIssue(
                            severity='error',
                            category='timestamp',
                            field=f'{street_name}_timestamp',
                            message=f"{street_name}_timestamp ({street_ts}) before start_sec ({start})"
                        ))
                    if street_ts > end:
                        issues.append(ValidationIssue(
                            severity='error',
                            category='timestamp',
                            field=f'{street_name}_timestamp',
                            message=f"{street_name}_timestamp ({street_ts}) after end_sec ({end})"
                        ))

        # Check street ordering: flop < turn < river
        if flop is not None and turn is not None and flop >= turn:
            issues.append(ValidationIssue(
                severity='error',
                category='timestamp',
                field='flop_timestamp,turn_timestamp',
                message=f"flop_timestamp ({flop}) must be < turn_timestamp ({turn})"
            ))

        if turn is not None and river is not None and turn >= river:
            issues.append(ValidationIssue(
                severity='error',
                category='timestamp',
                field='turn_timestamp,river_timestamp',
                message=f"turn_timestamp ({turn}) must be < river_timestamp ({river})"
            ))

        if flop is not None and river is not None and flop >= river:
            issues.append(ValidationIssue(
                severity='error',
                category='timestamp',
                field='flop_timestamp,river_timestamp',
                message=f"flop_timestamp ({flop}) must be < river_timestamp ({river})"
            ))

        return issues


class CompletenessValidator:
    """Validates data completeness"""

    MANDATORY_HAND_FIELDS = ['hand_id', 'hand_number', 'start_sec', 'end_sec', 'winner']
    IMPORTANT_HAND_FIELDS = ['pot_size_bb', 'players_count', 'win_method']

    MANDATORY_PLAYER_FIELDS = ['hand_id', 'player_name', 'hole_cards']
    IMPORTANT_PLAYER_FIELDS = ['seat_no', 'starting_stack_bb', 'ending_stack_bb', 'is_winner']

    def validate(self, hand: dict) -> List[ValidationIssue]:
        """Validate required fields are present"""
        issues = []

        # Check mandatory hand fields
        for field in self.MANDATORY_HAND_FIELDS:
            if field not in hand or hand[field] is None:
                issues.append(ValidationIssue(
                    severity='error',
                    category='completeness',
                    field=field,
                    message=f"Mandatory field '{field}' is missing or null"
                ))

        # Check important hand fields (warnings only)
        for field in self.IMPORTANT_HAND_FIELDS:
            if field not in hand or hand[field] is None:
                issues.append(ValidationIssue(
                    severity='warning',
                    category='completeness',
                    field=field,
                    message=f"Important field '{field}' is missing or null"
                ))

        # Check player data
        players = hand.get('players', [])
        if not players:
            issues.append(ValidationIssue(
                severity='error',
                category='completeness',
                field='players',
                message="No players data found"
            ))
        else:
            for i, player in enumerate(players):
                player_name = player.get('player_name', f'player_{i}')

                # Mandatory player fields
                for field in self.MANDATORY_PLAYER_FIELDS:
                    if field not in player or player[field] is None:
                        issues.append(ValidationIssue(
                            severity='error',
                            category='completeness',
                            field=f'players.{player_name}.{field}',
                            message=f"Mandatory field '{field}' missing for player {player_name}"
                        ))

                # Important player fields
                for field in self.IMPORTANT_PLAYER_FIELDS:
                    if field not in player or player[field] is None:
                        issues.append(ValidationIssue(
                            severity='warning',
                            category='completeness',
                            field=f'players.{player_name}.{field}',
                            message=f"Important field '{field}' missing for player {player_name}"
                        ))

        return issues


class ConsistencyValidator:
    """Validates data consistency across fields"""

    def validate(self, hand: dict) -> List[ValidationIssue]:
        """Validate data consistency"""
        issues = []

        # Check board cards consistency with street timestamps
        board_cards = hand.get('board_cards', [])
        flop_ts = hand.get('flop_timestamp')
        turn_ts = hand.get('turn_timestamp')
        river_ts = hand.get('river_timestamp')

        # If we have 5 board cards, we should have river timestamp
        if len(board_cards) == 5 and river_ts is None:
            issues.append(ValidationIssue(
                severity='warning',
                category='consistency',
                field='board_cards,river_timestamp',
                message=f"5 board cards present but river_timestamp is null"
            ))

        # If we have 4 board cards, we should have turn timestamp
        if len(board_cards) == 4 and turn_ts is None:
            issues.append(ValidationIssue(
                severity='warning',
                category='consistency',
                field='board_cards,turn_timestamp',
                message=f"4 board cards present but turn_timestamp is null"
            ))

        # If we have 3 board cards, we should have flop timestamp
        if len(board_cards) == 3 and flop_ts is None:
            issues.append(ValidationIssue(
                severity='warning',
                category='consistency',
                field='board_cards,flop_timestamp',
                message=f"3 board cards present but flop_timestamp is null"
            ))

        # Check players_count matches actual players
        players = hand.get('players', [])
        declared_count = hand.get('players_count')
        actual_count = len(players)

        if declared_count is not None and declared_count != actual_count:
            issues.append(ValidationIssue(
                severity='warning',
                category='consistency',
                field='players_count',
                message=f"players_count ({declared_count}) doesn't match actual player count ({actual_count})"
            ))

        # Check winner exists in players
        winner = hand.get('winner')
        if winner:
            player_names = [p.get('player_name') for p in players]
            if winner not in player_names:
                issues.append(ValidationIssue(
                    severity='error',
                    category='consistency',
                    field='winner',
                    message=f"Winner '{winner}' not found in players list: {player_names}"
                ))

        # Check is_winner flag consistency
        winners_flagged = [p.get('player_name') for p in players if p.get('is_winner')]
        if winner and winners_flagged and winner not in winners_flagged:
            issues.append(ValidationIssue(
                severity='warning',
                category='consistency',
                field='is_winner',
                message=f"Winner '{winner}' not flagged with is_winner=true"
            ))

        return issues


class ValidationPipeline:
    """Complete validation pipeline"""

    def __init__(self):
        self.validators = [
            CardFormatValidator(),
            TimestampValidator(),
            CompletenessValidator(),
            ConsistencyValidator()
        ]

    def validate(self, hands: List[dict]) -> List[dict]:
        """
        Validate list of hands and add validation metadata

        Returns:
            List of hands with added fields:
            - validation_issues: List[ValidationIssue]
            - validation_errors_count: int
            - validation_warnings_count: int
            - confidence: float (0-1)
        """
        results = []

        for hand in hands:
            all_issues = []

            # Run all validators
            for validator in self.validators:
                issues = validator.validate(hand)
                all_issues.extend(issues)

            # Add validation metadata
            hand['validation_issues'] = [
                {
                    'severity': issue.severity,
                    'category': issue.category,
                    'field': issue.field,
                    'message': issue.message,
                    'suggestion': issue.suggestion
                }
                for issue in all_issues
            ]

            errors = [i for i in all_issues if i.severity == 'error']
            warnings = [i for i in all_issues if i.severity == 'warning']

            hand['validation_errors_count'] = len(errors)
            hand['validation_warnings_count'] = len(warnings)
            hand['confidence'] = self.calculate_confidence(hand, all_issues)

            results.append(hand)

        return results

    def calculate_confidence(self, hand: dict, issues: List[ValidationIssue]) -> float:
        """
        Calculate confidence score (0-1)

        Formula from PRD:
        confidence = base_score - (errors * 0.1) - (warnings * 0.02)
        """
        base_score = 1.0

        error_count = len([i for i in issues if i.severity == 'error'])
        warning_count = len([i for i in issues if i.severity == 'warning'])

        confidence = base_score - (error_count * 0.1) - (warning_count * 0.02)

        # Clamp to [0, 1]
        return max(0.0, min(1.0, confidence))
