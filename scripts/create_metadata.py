#!/usr/bin/env python3
"""
metadata.json 자동 생성 스크립트

블라인드 구조 및 토너먼트 정보를 metadata.json으로 저장합니다.
MAM 팀이 BB → Chips 변환 시 사용합니다.

Usage:
    python scripts/create_metadata.py --video-id wsop_complete_day1_table1 --sb 50 --bb 100
    python scripts/create_metadata.py --video-id wsop_archive_day1_table1 --sb 500 --bb 1000 --ante 100
"""

import argparse
import json
from pathlib import Path
from datetime import datetime
from typing import Optional


def create_metadata(
    video_id: str,
    small_blind: int,
    big_blind: int,
    ante: int = 0,
    tournament_id: str = "wsop_2025",
    tournament_name: Optional[str] = None,
    level: Optional[int] = None,
    duration_minutes: Optional[int] = None,
    players_start: Optional[int] = None
) -> dict:
    """
    메타데이터 생성

    Args:
        video_id: 영상 식별자
        small_blind: 스몰 블라인드 (칩)
        big_blind: 빅 블라인드 (칩)
        ante: 앤티 (칩, 기본값 0)
        tournament_id: 토너먼트 ID
        tournament_name: 토너먼트 이름 (선택)
        level: 블라인드 레벨 (선택)
        duration_minutes: 레벨 지속 시간 (선택)
        players_start: 시작 플레이어 수 (선택)

    Returns:
        메타데이터 딕셔너리
    """
    # 기본 정보
    metadata = {
        "video_id": video_id,
        "tournament_id": tournament_id,
        "blind_structure": {
            "small_blind": small_blind,
            "big_blind": big_blind,
            "ante": ante
        },
        "created_at": datetime.utcnow().isoformat() + "Z"
    }

    # 토너먼트 정보 (선택 사항)
    tournament_info = {}
    if tournament_name:
        tournament_info["name"] = tournament_name
    if level is not None:
        tournament_info["level"] = level
    if duration_minutes is not None:
        tournament_info["duration_minutes"] = duration_minutes
    if players_start is not None:
        tournament_info["players_start"] = players_start

    if tournament_info:
        metadata["tournament_info"] = tournament_info

    # 영상 정보 (hands.jsonl에서 추출 가능)
    hands_file = Path(f"output/{video_id}/hands.jsonl")
    if hands_file.exists():
        video_info = _extract_video_info(hands_file)
        if video_info:
            metadata["video_info"] = video_info

    # 분석 정보
    analysis_info = _extract_analysis_info(video_id)
    if analysis_info:
        metadata["analysis_info"] = analysis_info

    return metadata


def _extract_video_info(hands_file: Path) -> Optional[dict]:
    """
    hands.jsonl에서 영상 정보 추출

    Args:
        hands_file: hands.jsonl 경로

    Returns:
        영상 정보 딕셔너리 또는 None
    """
    try:
        with open(hands_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            if not lines:
                return None

            # 첫 번째 핸드에서 start_sec, 마지막 핸드에서 end_sec 추출
            first_hand = json.loads(lines[0])
            last_hand = json.loads(lines[-1])

            start_sec = first_hand.get("start_sec", 0.0)
            end_sec = last_hand.get("end_sec", 0.0)
            duration_sec = end_sec - start_sec if end_sec > start_sec else 0.0

            return {
                "duration_sec": round(duration_sec, 1)
            }
    except Exception:
        return None


def _extract_analysis_info(video_id: str) -> Optional[dict]:
    """
    분석 정보 추출

    Args:
        video_id: 영상 ID

    Returns:
        분석 정보 딕셔너리 또는 None
    """
    hands_file = Path(f"output/{video_id}/hands.jsonl")
    if not hands_file.exists():
        return None

    try:
        with open(hands_file, 'r', encoding='utf-8') as f:
            hands_count = sum(1 for line in f if line.strip())

        return {
            "gemini_model": "gemini-2.5-flash",
            "prompt_version": "v3",
            "analyzed_at": datetime.utcnow().isoformat() + "Z",
            "hands_detected": hands_count
        }
    except Exception:
        return None


def save_metadata(metadata: dict, output_dir: str) -> str:
    """
    메타데이터를 JSON 파일로 저장

    Args:
        metadata: 메타데이터 딕셔너리
        output_dir: 출력 디렉토리

    Returns:
        저장된 파일 경로
    """
    output_path = Path(output_dir) / "metadata.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    return str(output_path)


def main():
    parser = argparse.ArgumentParser(
        description="metadata.json 자동 생성 스크립트"
    )
    parser.add_argument(
        '--video-id',
        required=True,
        help="영상 ID (예: wsop_complete_day1_table1)"
    )
    parser.add_argument(
        '--sb', '--small-blind',
        type=int,
        required=True,
        help="스몰 블라인드 (칩)"
    )
    parser.add_argument(
        '--bb', '--big-blind',
        type=int,
        required=True,
        help="빅 블라인드 (칩)"
    )
    parser.add_argument(
        '--ante',
        type=int,
        default=0,
        help="앤티 (칩, 기본값: 0)"
    )
    parser.add_argument(
        '--tournament-id',
        default='wsop_2025',
        help="토너먼트 ID (기본값: wsop_2025)"
    )
    parser.add_argument(
        '--tournament-name',
        help="토너먼트 이름 (선택)"
    )
    parser.add_argument(
        '--level',
        type=int,
        help="블라인드 레벨 (선택)"
    )
    parser.add_argument(
        '--duration',
        type=int,
        help="레벨 지속 시간 (분, 선택)"
    )
    parser.add_argument(
        '--players',
        type=int,
        help="시작 플레이어 수 (선택)"
    )

    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f"  metadata.json Generator")
    print(f"{'='*60}\n")
    print(f"Video ID: {args.video_id}")
    print(f"Blind Structure: {args.sb}/{args.bb}" + (f" (ante: {args.ante})" if args.ante else ""))
    print()

    # 메타데이터 생성
    metadata = create_metadata(
        video_id=args.video_id,
        small_blind=args.sb,
        big_blind=args.bb,
        ante=args.ante,
        tournament_id=args.tournament_id,
        tournament_name=args.tournament_name,
        level=args.level,
        duration_minutes=args.duration,
        players_start=args.players
    )

    # 저장
    output_dir = f"output/{args.video_id}"
    output_path = save_metadata(metadata, output_dir)

    print(f"[OK] metadata.json 생성 완료")
    print(f"     경로: {output_path}")
    print(f"     크기: {Path(output_path).stat().st_size / 1024:.1f} KB")
    print()

    # 내용 미리보기
    print(f"{'='*60}")
    print(f"  Preview")
    print(f"{'='*60}\n")
    print(json.dumps(metadata, indent=2, ensure_ascii=False))
    print()

    print(f"{'='*60}")
    print(f"  Complete!")
    print(f"{'='*60}\n")

    # BB → Chips 변환 예시
    print("BB → Chips 변환 예시:")
    print(f"  5.4 BB = {int(5.4 * args.bb)} chips")
    print(f"  23.4 BB = {int(23.4 * args.bb)} chips")
    print(f"  45.0 BB = {int(45.0 * args.bb)} chips")
    print()


if __name__ == "__main__":
    main()
