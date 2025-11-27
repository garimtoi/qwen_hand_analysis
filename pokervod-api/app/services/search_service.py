"""Search service - full-text search and autocomplete"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, desc, asc, and_
from typing import List, Dict, Any

from app.models.video import Video
from app.models.hand import Hand
from app.schemas.search import (
    SearchQuery,
    SearchResponse,
    SearchResult,
    SearchType,
    AutocompleteResponse,
    AutocompleteItem,
    TournamentListItem,
    PlayerListItem,
    HandTypeListItem
)
from app.schemas.hand import HandFilterParams, HandResponse


class SearchService:
    """Search service for full-text search and filtering"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def search(self, query: SearchQuery) -> SearchResponse:
        """
        Universal search across videos and hands

        Combines results from:
        - Video titles/filenames
        - Hand data (players, hand types)
        - Tournament names
        """
        results = []

        # Search videos
        video_results = await self._search_videos(query)
        results.extend(video_results)

        # Search hands
        hand_results = await self._search_hands(query)
        results.extend(hand_results)

        # Sort by relevance/score
        if query.sort_by == "relevance":
            results.sort(key=lambda x: x.score, reverse=(query.sort_order == "desc"))

        # Paginate
        total = len(results)
        start = (query.page - 1) * query.page_size
        end = start + query.page_size
        paginated_results = results[start:end]

        total_pages = (total + query.page_size - 1) // query.page_size

        # Build active filters
        active_filters = {}
        if query.tournament_id:
            active_filters["tournament_id"] = query.tournament_id
        if query.player:
            active_filters["player"] = query.player
        if query.hand_type:
            active_filters["hand_type"] = query.hand_type

        return SearchResponse(
            query=query.q,
            total=total,
            page=query.page,
            page_size=query.page_size,
            total_pages=total_pages,
            results=paginated_results,
            filters=active_filters
        )

    async def _search_videos(self, query: SearchQuery) -> List[SearchResult]:
        """Search videos"""
        search_pattern = f"%{query.q}%"

        stmt = select(Video).where(
            or_(
                Video.filename.ilike(search_pattern),
                Video.tournament_name.ilike(search_pattern),
                Video.event_name.ilike(search_pattern)
            )
        )

        # Apply filters
        if query.tournament_id:
            stmt = stmt.where(Video.tournament_id == query.tournament_id)

        result = await self.db.execute(stmt.limit(50))
        videos = result.scalars().all()

        return [
            SearchResult(
                type=SearchType.VIDEO,
                id=v.id,
                title=v.filename,
                description=f"{v.tournament_name or 'Unknown'} - Day {v.day or '?'}",
                url=f"/watch/{v.id}",
                video_id=v.id,
                tournament_name=v.tournament_name,
                score=self._calculate_video_score(v, query.q)
            )
            for v in videos
        ]

    async def _search_hands(self, query: SearchQuery) -> List[SearchResult]:
        """Search hands"""
        search_pattern = f"%{query.q}%"

        stmt = select(Hand).where(
            or_(
                Hand.winner.ilike(search_pattern),
                Hand.hand_type.ilike(search_pattern),
                Hand.action_summary.ilike(search_pattern)
            )
        )

        # Apply filters
        if query.player:
            # Search in players_involved array or winner
            stmt = stmt.where(
                or_(
                    Hand.players_involved.contains([query.player]),
                    Hand.winner.ilike(f"%{query.player}%")
                )
            )

        if query.hand_type:
            stmt = stmt.where(Hand.hand_type == query.hand_type)

        if query.min_pot_bb:
            stmt = stmt.where(Hand.pot_size_bb >= query.min_pot_bb)

        if query.max_pot_bb:
            stmt = stmt.where(Hand.pot_size_bb <= query.max_pot_bb)

        result = await self.db.execute(stmt.limit(50))
        hands = result.scalars().all()

        return [
            SearchResult(
                type=SearchType.HAND,
                id=h.id,
                title=f"Hand #{h.hand_number} - {h.winner or 'Unknown'}",
                description=h.action_summary or f"{h.pot_size_bb}BB pot",
                url=f"/watch/{h.video_id}?t={int(h.start_sec)}",
                video_id=h.video_id,
                hand_number=h.hand_number,
                start_sec=h.start_sec,
                players=h.players_involved,
                pot_size_bb=h.pot_size_bb,
                score=self._calculate_hand_score(h, query.q)
            )
            for h in hands
        ]

    def _calculate_video_score(self, video: Video, query: str) -> float:
        """Calculate relevance score for video"""
        score = 0.0
        query_lower = query.lower()

        # Exact filename match
        if video.filename and query_lower in video.filename.lower():
            score += 10.0

        # Tournament name match
        if video.tournament_name and query_lower in video.tournament_name.lower():
            score += 5.0

        # Boost recent videos
        if video.created_at:
            # Simple recency boost (not implemented in detail)
            score += 1.0

        return score

    def _calculate_hand_score(self, hand: Hand, query: str) -> float:
        """Calculate relevance score for hand"""
        score = 0.0
        query_lower = query.lower()

        # Winner match
        if hand.winner and query_lower in hand.winner.lower():
            score += 10.0

        # Hand type match
        if hand.hand_type and query_lower in hand.hand_type.lower():
            score += 8.0

        # Highlight boost
        if hand.is_highlight:
            score += hand.highlight_score

        # Large pot boost
        if hand.pot_size_bb and hand.pot_size_bb > 100:
            score += 2.0

        return score

    async def autocomplete(self, query: str) -> AutocompleteResponse:
        """Autocomplete suggestions"""
        suggestions = []
        query_lower = query.lower()

        # Player names
        player_stmt = (
            select(Hand.winner)
            .where(Hand.winner.ilike(f"{query}%"))
            .distinct()
            .limit(5)
        )
        player_result = await self.db.execute(player_stmt)
        players = player_result.scalars().all()

        for player in players:
            if player:
                suggestions.append(
                    AutocompleteItem(
                        type=SearchType.PLAYER,
                        value=player,
                        label=player,
                        description="Player",
                        icon="👤"
                    )
                )

        # Tournament names
        tournament_stmt = (
            select(Video.tournament_name)
            .where(Video.tournament_name.ilike(f"{query}%"))
            .distinct()
            .limit(5)
        )
        tournament_result = await self.db.execute(tournament_stmt)
        tournaments = tournament_result.scalars().all()

        for tournament in tournaments:
            if tournament:
                suggestions.append(
                    AutocompleteItem(
                        type=SearchType.TOURNAMENT,
                        value=tournament,
                        label=tournament,
                        description="Tournament",
                        icon="🏆"
                    )
                )

        return AutocompleteResponse(
            query=query,
            suggestions=suggestions[:10]
        )

    async def list_tournaments(self) -> List[TournamentListItem]:
        """Get list of tournaments with counts"""
        stmt = (
            select(
                Video.tournament_id,
                Video.tournament_name,
                func.count(Video.id).label("video_count")
            )
            .where(Video.tournament_id.isnot(None))
            .group_by(Video.tournament_id, Video.tournament_name)
            .order_by(desc("video_count"))
        )

        result = await self.db.execute(stmt)
        rows = result.all()

        return [
            TournamentListItem(
                id=row.tournament_id,
                name=row.tournament_name or row.tournament_id,
                event_count=0,  # TODO: Calculate unique events
                video_count=row.video_count
            )
            for row in rows
        ]

    async def list_players(self, limit: int = 100) -> List[PlayerListItem]:
        """Get list of players with counts"""
        stmt = (
            select(
                Hand.winner,
                func.count(Hand.id).label("hand_count")
            )
            .where(Hand.winner.isnot(None))
            .group_by(Hand.winner)
            .order_by(desc("hand_count"))
            .limit(limit)
        )

        result = await self.db.execute(stmt)
        rows = result.all()

        return [
            PlayerListItem(
                name=row.winner,
                hand_count=row.hand_count,
                tournament_count=0  # TODO: Calculate unique tournaments
            )
            for row in rows
        ]

    async def list_hand_types(self) -> List[HandTypeListItem]:
        """Get list of hand types with counts"""
        stmt = (
            select(
                Hand.hand_type,
                func.count(Hand.id).label("count")
            )
            .where(Hand.hand_type.isnot(None))
            .group_by(Hand.hand_type)
            .order_by(desc("count"))
        )

        result = await self.db.execute(stmt)
        rows = result.all()

        # Predefined labels for hand types
        type_labels = {
            "bluff": "Bluff",
            "cooler": "Cooler",
            "hero_call": "Hero Call",
            "bad_beat": "Bad Beat",
            "set_over_set": "Set over Set",
            "all_in": "All-in",
        }

        return [
            HandTypeListItem(
                type=row.hand_type,
                label=type_labels.get(row.hand_type, row.hand_type.replace("_", " ").title()),
                count=row.count
            )
            for row in rows
        ]

    async def filter_hands(self, filters: HandFilterParams) -> Dict[str, Any]:
        """Filter hands with pagination"""
        query = select(Hand)

        # Apply filters
        if filters.video_id:
            query = query.where(Hand.video_id == filters.video_id)

        if filters.winner:
            query = query.where(Hand.winner.ilike(f"%{filters.winner}%"))

        if filters.min_pot_bb:
            query = query.where(Hand.pot_size_bb >= filters.min_pot_bb)

        if filters.max_pot_bb:
            query = query.where(Hand.pot_size_bb <= filters.max_pot_bb)

        if filters.is_all_in is not None:
            query = query.where(Hand.is_all_in == filters.is_all_in)

        if filters.is_showdown is not None:
            query = query.where(Hand.is_showdown == filters.is_showdown)

        if filters.is_highlight is not None:
            query = query.where(Hand.is_highlight == filters.is_highlight)

        if filters.hand_type:
            query = query.where(Hand.hand_type == filters.hand_type)

        if filters.player:
            query = query.where(
                or_(
                    Hand.players_involved.contains([filters.player]),
                    Hand.winner.ilike(f"%{filters.player}%")
                )
            )

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()

        # Apply sorting
        sort_column = getattr(Hand, filters.sort_by, Hand.hand_number)
        if filters.sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))

        # Apply pagination
        offset = (filters.page - 1) * filters.page_size
        query = query.offset(offset).limit(filters.page_size)

        result = await self.db.execute(query)
        hands = result.scalars().all()

        total_pages = (total + filters.page_size - 1) // filters.page_size

        return {
            "total": total,
            "page": filters.page,
            "page_size": filters.page_size,
            "total_pages": total_pages,
            "items": [HandResponse.model_validate(h) for h in hands]
        }
