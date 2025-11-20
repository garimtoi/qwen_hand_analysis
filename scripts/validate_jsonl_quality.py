#!/usr/bin/env python3
"""
JSONL 데이터 품질 검증 스크립트

hands.jsonl, hand_players.jsonl, actions.jsonl의 데이터 품질을 검증하고
품질 보고서를 생성합니다.

Usage:
    python scripts/validate_jsonl_quality.py --video-id wsop_complete_day1_table1
    python scripts/validate_jsonl_quality.py --video-id wsop_complete_day1_table1 --save-report
"""

import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime


class JSONLQualityValidator:
    """JSONL 데이터 품질 검증기"""

    def __init__(self, video_id: str):
        self.video_id = video_id
        self.output_dir = Path(f"output/{video_id}")
        self.issues = []
        self.warnings = []
        self.stats = {
            "hands_count": 0,
            "players_count": 0,
            "actions_count": 0
        }
        self.completeness = {}

    def validate(self) -> dict:
        """
        전체 검증 실행

        Returns:
            검증 결과 딕셔너리
        """
        print(f"\n{'='*60}")
        print(f"  JSONL Quality Validator")
        print(f"{'='*60}\n")
        print(f"Video ID: {self.video_id}")
        print(f"Directory: {self.output_dir}")
        print()

        # 1. 파일 존재 확인
        if not self._check_files_exist():
            return self._generate_report()

        # 2. hands.jsonl 검증
        hands = self._validate_hands()

        # 3. hand_players.jsonl 검증
        players = self._validate_hand_players()

        # 4. actions.jsonl 검증
        actions = self._validate_actions()

        # 5. 관계 무결성 검증
        self._validate_relationships(hands, players, actions)

        # 6. 완성도 계산
        self._calculate_completeness(hands, players, actions)

        # 7. 보고서 생성
        return self._generate_report()

    def _check_files_exist(self) -> bool:
        """필수 파일 존재 확인"""
        required_files = ["hands.jsonl", "hand_players.jsonl", "actions.jsonl"]
        all_exist = True

        for filename in required_files:
            file_path = self.output_dir / filename
            if not file_path.exists():
                self.issues.append(f"Missing required file: {filename}")
                all_exist = False
            else:
                print(f"[OK] Found {filename}")

        print()
        return all_exist

    def _load_jsonl(self, filename: str) -> List[dict]:
        """JSONL 파일 로드"""
        file_path = self.output_dir / filename
        data = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        data.append(json.loads(line))
                    except json.JSONDecodeError as e:
                        self.issues.append(f"{filename} line {line_num}: Invalid JSON - {e}")

            return data
        except Exception as e:
            self.issues.append(f"Failed to load {filename}: {e}")
            return []

    def _validate_hands(self) -> List[dict]:
        """hands.jsonl 검증"""
        print("[1/3] Validating hands.jsonl...")
        hands = self._load_jsonl("hands.jsonl")
        self.stats["hands_count"] = len(hands)

        for hand in hands:
            hand_id = hand.get("hand_id", "unknown")

            # 필수 필드 확인
            required_fields = ["hand_id", "hand_number", "video_id", "start_sec", "end_sec"]
            for field in required_fields:
                if field not in hand or hand[field] is None:
                    self.issues.append(f"Hand {hand_id}: Missing or null '{field}'")

            # board_cards 확인
            if "board_cards" in hand:
                if hand["board_cards"] is None:
                    self.warnings.append(f"Hand {hand_id}: board_cards is null")
                elif not hand["board_cards"]:
                    self.warnings.append(f"Hand {hand_id}: board_cards is empty (pre-flop fold?)")

            # pot_size_bb 확인
            if "pot_size_bb" not in hand or hand["pot_size_bb"] is None:
                self.warnings.append(f"Hand {hand_id}: pot_size_bb is null")

            # winner 확인
            if "winner" not in hand or hand["winner"] is None:
                self.warnings.append(f"Hand {hand_id}: winner is null")

            # confidence 확인
            if "confidence" in hand:
                confidence = hand["confidence"]
                if confidence < 0.5:
                    self.warnings.append(f"Hand {hand_id}: Low confidence ({confidence:.2f})")

        print(f"      Hands: {len(hands)}")
        return hands

    def _validate_hand_players(self) -> List[dict]:
        """hand_players.jsonl 검증"""
        print("[2/3] Validating hand_players.jsonl...")
        players = self._load_jsonl("hand_players.jsonl")
        self.stats["players_count"] = len(players)

        for player in players:
            hand_id = player.get("hand_id", "unknown")
            player_name = player.get("player_name", "unknown")

            # 필수 필드 확인
            required_fields = ["hand_id", "player_name", "is_winner"]
            for field in required_fields:
                if field not in player or player[field] is None:
                    self.issues.append(f"Player {player_name} in {hand_id}: Missing or null '{field}'")

            # starting_stack_bb 확인
            if "starting_stack_bb" not in player or player["starting_stack_bb"] is None:
                self.warnings.append(f"Player {player_name} in {hand_id}: starting_stack_bb is null")

            # hole_cards 확인
            if player.get("hole_cards_visible") and not player.get("hole_cards"):
                self.warnings.append(f"Player {player_name} in {hand_id}: hole_cards_visible=true but hole_cards is null")

            # seat_no 확인
            if "seat_no" not in player or player["seat_no"] is None:
                self.warnings.append(f"Player {player_name} in {hand_id}: seat_no is null")

        print(f"      Players: {len(players)}")
        return players

    def _validate_actions(self) -> List[dict]:
        """actions.jsonl 검증"""
        print("[3/3] Validating actions.jsonl...")
        actions = self._load_jsonl("actions.jsonl")
        self.stats["actions_count"] = len(actions)

        for action in actions:
            hand_id = action.get("hand_id", "unknown")
            action_index = action.get("action_index", "?")
            player_name = action.get("player_name", "unknown")

            # 필수 필드 확인
            required_fields = ["hand_id", "action_index", "player_name", "street", "action_type"]
            for field in required_fields:
                if field not in action or action[field] is None:
                    self.issues.append(f"Action {action_index} in {hand_id}: Missing or null '{field}'")

            # action_type 유효성 확인
            valid_actions = ["FOLD", "CHECK", "CALL", "BET", "RAISE", "ALL-IN"]
            if "action_type" in action and action["action_type"] not in valid_actions:
                self.warnings.append(f"Action {action_index} in {hand_id}: Invalid action_type '{action['action_type']}'")

            # amount_bb 확인 (FOLD, CHECK는 0이어야 함)
            if action.get("action_type") in ["BET", "RAISE", "CALL"]:
                if "amount_bb" not in action or action["amount_bb"] is None:
                    self.warnings.append(f"Action {action_index} in {hand_id}: {action['action_type']} without amount_bb")

        print(f"      Actions: {len(actions)}")
        return actions

    def _validate_relationships(self, hands: List[dict], players: List[dict], actions: List[dict]):
        """관계 무결성 검증"""
        print("\n[4/4] Validating relationships...")

        # hand_id 수집
        hand_ids = {hand["hand_id"] for hand in hands if "hand_id" in hand}

        # hand_players에서 존재하지 않는 hand_id 확인
        for player in players:
            if "hand_id" in player and player["hand_id"] not in hand_ids:
                self.issues.append(f"Player references non-existent hand: {player['hand_id']}")

        # actions에서 존재하지 않는 hand_id 확인
        for action in actions:
            if "hand_id" in action and action["hand_id"] not in hand_ids:
                self.issues.append(f"Action references non-existent hand: {action['hand_id']}")

        # 각 핸드별 플레이어 수 확인
        for hand in hands:
            hand_id = hand.get("hand_id")
            if not hand_id:
                continue

            hand_players = [p for p in players if p.get("hand_id") == hand_id]
            expected_count = hand.get("players_count", 0)
            actual_count = len(hand_players)

            if expected_count != actual_count:
                self.warnings.append(
                    f"Hand {hand_id}: players_count mismatch (expected: {expected_count}, actual: {actual_count})"
                )

        print("      Relationships validated")

    def _calculate_completeness(self, hands: List[dict], players: List[dict], actions: List[dict]):
        """완성도 계산"""
        print("\nCalculating completeness...")

        # hands.jsonl 완성도
        if hands:
            self.completeness["pot_size"] = sum(1 for h in hands if h.get("pot_size_bb") is not None) / len(hands)
            self.completeness["board_cards"] = sum(1 for h in hands if h.get("board_cards")) / len(hands)
            self.completeness["winner"] = sum(1 for h in hands if h.get("winner") is not None) / len(hands)
            self.completeness["flop_timestamp"] = sum(1 for h in hands if h.get("flop_timestamp") is not None) / len(hands)

        # hand_players.jsonl 완성도
        if players:
            self.completeness["starting_stack"] = sum(1 for p in players if p.get("starting_stack_bb") is not None) / len(players)
            self.completeness["hole_cards"] = sum(1 for p in players if p.get("hole_cards")) / len(players)
            self.completeness["seat_no"] = sum(1 for p in players if p.get("seat_no") is not None) / len(players)

        print("      Completeness calculated")

    def _generate_report(self) -> dict:
        """검증 보고서 생성"""
        report = {
            "video_id": self.video_id,
            "validated_at": datetime.utcnow().isoformat() + "Z",
            "stats": self.stats,
            "completeness": {k: round(v * 100, 1) for k, v in self.completeness.items()},
            "issues_count": len(self.issues),
            "warnings_count": len(self.warnings),
            "issues": self.issues[:20],  # 최대 20개만
            "warnings": self.warnings[:20],  # 최대 20개만
            "recommendations": []
        }

        # 권장사항 생성
        if self.completeness.get("pot_size", 1.0) < 0.8:
            report["recommendations"].append("Run refinement analysis to improve pot_size detection")

        if self.completeness.get("starting_stack", 1.0) < 0.5:
            report["recommendations"].append("Improve Gemini prompt for starting_stack detection")

        if self.completeness.get("board_cards", 1.0) < 0.6:
            report["recommendations"].append("Check video quality for board card visibility")

        if len(self.issues) > 0:
            report["recommendations"].append("Fix critical issues before production use")

        return report

    def print_report(self, report: dict):
        """보고서 출력"""
        print(f"\n{'='*60}")
        print(f"  Quality Report")
        print(f"{'='*60}\n")

        # 통계
        print(f"Statistics:")
        print(f"  Hands: {report['stats']['hands_count']}")
        print(f"  Players: {report['stats']['players_count']}")
        print(f"  Actions: {report['stats']['actions_count']}")
        print()

        # 완성도
        if report['completeness']:
            print(f"Completeness (%):")
            for key, value in report['completeness'].items():
                bar = '#' * int(value / 5) + '-' * (20 - int(value / 5))
                print(f"  {key:20s} [{bar}] {value:5.1f}%")
            print()

        # 이슈/경고
        print(f"Issues: {report['issues_count']}")
        print(f"Warnings: {report['warnings_count']}")
        print()

        # 상세 이슈 (최대 10개)
        if report['issues']:
            print(f"Top Issues:")
            for issue in report['issues'][:10]:
                print(f"  [X] {issue}")
            print()

        # 상세 경고 (최대 10개)
        if report['warnings']:
            print(f"Top Warnings:")
            for warning in report['warnings'][:10]:
                print(f"  [!] {warning}")
            print()

        # 권장사항
        if report['recommendations']:
            print(f"Recommendations:")
            for rec in report['recommendations']:
                print(f"  → {rec}")
            print()

        # 전체 평가
        print(f"{'='*60}")
        if report['issues_count'] == 0:
            print(f"  [OK] No critical issues found!")
        elif report['issues_count'] < 5:
            print(f"  [WARNING] Minor issues found")
        else:
            print(f"  [ERROR] Critical issues found - fix before production")
        print(f"{'='*60}\n")

    def save_report(self, report: dict, filename: str = "quality_report.json"):
        """보고서를 JSON으로 저장"""
        output_path = self.output_dir / filename

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"[OK] Report saved to {output_path}")
        print(f"     Size: {output_path.stat().st_size / 1024:.1f} KB")
        print()


def main():
    parser = argparse.ArgumentParser(
        description="JSONL 데이터 품질 검증 스크립트"
    )
    parser.add_argument(
        '--video-id',
        required=True,
        help="영상 ID (예: wsop_complete_day1_table1)"
    )
    parser.add_argument(
        '--save-report',
        action='store_true',
        help="품질 보고서를 JSON으로 저장"
    )

    args = parser.parse_args()

    # 검증 실행
    validator = JSONLQualityValidator(args.video_id)
    report = validator.validate()

    # 보고서 출력
    validator.print_report(report)

    # 보고서 저장 (옵션)
    if args.save_report:
        validator.save_report(report)

    # Exit code
    return 0 if report['issues_count'] == 0 else 1


if __name__ == "__main__":
    exit(main())
