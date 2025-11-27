"""
Search Service for PostgreSQL Full-Text Search

Provides YouTube-style search capabilities with:
- Multi-field full-text search
- Fuzzy matching with trigrams
- Advanced filtering (date range, pot size, tags)
- Relevance ranking
- Autocomplete suggestions
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, text, desc
from sqlalchemy.orm import selectinload

from backend.models.ott_models import Hand, File, Tournament, Event, Player


class SearchService:
    """Full-text search service for poker hands"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_hands(
        self,
        query: Optional[str] = None,
        player: Optional[str] = None,
        tournament_id: Optional[str] = None,
        min_pot_bb: Optional[float] = None,
        max_pot_bb: Optional[float] = None,
        is_all_in: Optional[bool] = None,
        is_showdown: Optional[bool] = None,
        tags: Optional[List[str]] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        sort_by: str = "relevance",  # relevance, pot_size, date, highlight_score
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """
        Search hands with full-text search and filters

        Args:
            query: Full-text search query (player names, tags, etc)
            player: Filter by specific player name
            tournament_id: Filter by tournament ID
            min_pot_bb: Minimum pot size in big blinds
            max_pot_bb: Maximum pot size in big blinds
            is_all_in: Filter by all-in hands
            is_showdown: Filter by showdown hands
            tags: Filter by tags (e.g., ["bluff", "hero_call"])
            start_date: Filter hands after this date
            end_date: Filter hands before this date
            sort_by: Sort order (relevance, pot_size, date, highlight_score)
            limit: Max results per page
            offset: Pagination offset

        Returns:
            Dict with hands, total, offset, limit, and filters applied
        """
        # Base query with joins for search
        base_query = select(Hand)
        conditions = []

        # Full-text search using tsvector
        if query:
            # Use PostgreSQL's full-text search with ranking
            search_condition = text(
                "search_vector @@ plainto_tsquery('english', :search_query)"
            )
            conditions.append(search_condition)

            # Add rank column for sorting
            if sort_by == "relevance":
                base_query = base_query.add_columns(
                    func.ts_rank(
                        Hand.search_vector,
                        func.plainto_tsquery('english', query)
                    ).label('rank')
                )

        # Player filter (exact match or array contains)
        if player:
            # PostgreSQL array contains operator
            conditions.append(Hand.players.any(player))

        # Tournament filter (requires join)
        if tournament_id:
            base_query = base_query.join(File).join(Event).join(Tournament)
            conditions.append(Tournament.id == tournament_id)

        # Pot size filters
        if min_pot_bb is not None:
            conditions.append(Hand.pot_size_bb >= min_pot_bb)
        if max_pot_bb is not None:
            conditions.append(Hand.pot_size_bb <= max_pot_bb)

        # Boolean filters
        if is_all_in is not None:
            conditions.append(Hand.is_all_in == is_all_in)
        if is_showdown is not None:
            conditions.append(Hand.is_showdown == is_showdown)

        # Tags filter (array overlap)
        if tags:
            # PostgreSQL array overlap operator: tags && ARRAY['tag1', 'tag2']
            conditions.append(Hand.tags.overlap(tags))

        # Date range filter
        if start_date:
            conditions.append(Hand.created_at >= datetime.combine(start_date, datetime.min.time()))
        if end_date:
            conditions.append(Hand.created_at <= datetime.combine(end_date, datetime.max.time()))

        # Apply all conditions
        if conditions:
            if query:
                # Use params for text() condition
                base_query = base_query.where(and_(*conditions)).params(search_query=query)
            else:
                base_query = base_query.where(and_(*conditions))

        # Count total results (before pagination)
        count_query = select(func.count()).select_from(
            base_query.subquery() if not query else base_query.with_only_columns(Hand.id).subquery()
        )
        total_result = await self.db.execute(count_query, {"search_query": query} if query else {})
        total = total_result.scalar() or 0

        # Apply sorting
        if sort_by == "relevance" and query:
            base_query = base_query.order_by(desc(text('rank')), desc(Hand.highlight_score))
        elif sort_by == "pot_size":
            base_query = base_query.order_by(desc(Hand.pot_size_bb))
        elif sort_by == "date":
            base_query = base_query.order_by(desc(Hand.created_at))
        elif sort_by == "highlight_score":
            base_query = base_query.order_by(desc(Hand.highlight_score))
        else:
            # Default: highlight score
            base_query = base_query.order_by(desc(Hand.highlight_score))

        # Apply pagination
        base_query = base_query.limit(limit).offset(offset)

        # Execute query
        result = await self.db.execute(base_query, {"search_query": query} if query else {})

        # Extract hands from result (handle rank column if present)
        if query and sort_by == "relevance":
            rows = result.all()
            hands = [row[0] for row in rows]  # First column is Hand object
        else:
            hands = result.scalars().all()

        return {
            "hands": [self._hand_to_dict(h) for h in hands],
            "total": total,
            "offset": offset,
            "limit": limit,
            "filters_applied": {
                "query": query,
                "player": player,
                "tournament_id": tournament_id,
                "min_pot_bb": min_pot_bb,
                "max_pot_bb": max_pot_bb,
                "is_all_in": is_all_in,
                "is_showdown": is_showdown,
                "tags": tags,
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None,
                "sort_by": sort_by,
            },
        }

    async def get_suggestions(
        self,
        partial_query: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get autocomplete suggestions based on partial query

        Uses trigram similarity for fuzzy matching

        Returns:
            List of suggestions with category and relevance score
        """
        if not partial_query or len(partial_query) < 2:
            return []

        # Use PostgreSQL function created in migration
        query = text("""
            SELECT * FROM get_search_suggestions(:query, :limit)
            ORDER BY relevance DESC
        """)

        result = await self.db.execute(
            query,
            {"query": partial_query, "limit": limit}
        )

        suggestions = []
        for row in result:
            suggestions.append({
                "text": row[0],
                "category": row[1],
                "relevance": float(row[2]),
            })

        return suggestions

    async def search_players(
        self,
        query: Optional[str] = None,
        min_hands: Optional[int] = None,
        country: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """
        Search players with full-text search

        Args:
            query: Player name or partial name
            min_hands: Minimum total hands played
            country: Filter by country
            limit: Max results
            offset: Pagination offset

        Returns:
            Dict with players, total, offset, limit
        """
        base_query = select(Player)
        conditions = []

        # Full-text search on player name/display_name
        if query:
            search_condition = text(
                "search_vector @@ plainto_tsquery('english', :search_query)"
            )
            conditions.append(search_condition)

        # Minimum hands filter
        if min_hands is not None:
            conditions.append(Player.total_hands >= min_hands)

        # Country filter
        if country:
            conditions.append(Player.country == country)

        # Apply conditions
        if conditions:
            base_query = base_query.where(and_(*conditions))
            if query:
                base_query = base_query.params(search_query=query)

        # Count total
        count_query = select(func.count()).select_from(base_query.subquery())
        total_result = await self.db.execute(count_query, {"search_query": query} if query else {})
        total = total_result.scalar() or 0

        # Sort by total hands
        base_query = base_query.order_by(desc(Player.total_hands)).limit(limit).offset(offset)

        # Execute
        result = await self.db.execute(base_query, {"search_query": query} if query else {})
        players = result.scalars().all()

        return {
            "players": [self._player_to_dict(p) for p in players],
            "total": total,
            "offset": offset,
            "limit": limit,
        }

    async def search_tournaments(
        self,
        query: Optional[str] = None,
        year: Optional[int] = None,
        catalog_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """
        Search tournaments with full-text search

        Args:
            query: Tournament name or location
            year: Filter by year
            catalog_id: Filter by catalog
            limit: Max results
            offset: Pagination offset

        Returns:
            Dict with tournaments, total, offset, limit
        """
        base_query = select(Tournament)
        conditions = []

        # Full-text search
        if query:
            search_condition = text(
                "search_vector @@ plainto_tsquery('english', :search_query)"
            )
            conditions.append(search_condition)

        # Year filter
        if year is not None:
            conditions.append(Tournament.year == year)

        # Catalog filter
        if catalog_id:
            conditions.append(Tournament.catalog_id == catalog_id)

        # Apply conditions
        if conditions:
            base_query = base_query.where(and_(*conditions))
            if query:
                base_query = base_query.params(search_query=query)

        # Count total
        count_query = select(func.count()).select_from(base_query.subquery())
        total_result = await self.db.execute(count_query, {"search_query": query} if query else {})
        total = total_result.scalar() or 0

        # Sort by year (descending), then name
        base_query = base_query.order_by(desc(Tournament.year), Tournament.name).limit(limit).offset(offset)

        # Execute
        result = await self.db.execute(base_query, {"search_query": query} if query else {})
        tournaments = result.scalars().all()

        return {
            "tournaments": [self._tournament_to_dict(t) for t in tournaments],
            "total": total,
            "offset": offset,
            "limit": limit,
        }

    async def get_search_stats(self) -> Dict[str, Any]:
        """
        Get search statistics (uses materialized view)

        Returns:
            Statistics about searchable entities
        """
        query = text("SELECT * FROM search_stats")
        result = await self.db.execute(query)

        stats = {}
        for row in result:
            entity_type = row[0]
            stats[entity_type] = {
                "total_count": row[1],
                "metric_1": row[2],
                "metric_2": row[3],
                "avg_metric": float(row[4]) if row[4] else 0,
                "max_metric": float(row[5]) if row[5] else 0,
            }

        return stats

    def _hand_to_dict(self, hand: Hand) -> dict:
        """Convert Hand model to dict"""
        return {
            "id": hand.id,
            "file_id": hand.file_id,
            "phh_hand_id": hand.phh_hand_id,
            "hand_number": hand.hand_number or 0,
            "start_sec": hand.start_sec,
            "end_sec": hand.end_sec,
            "winner": hand.winner,
            "pot_size_bb": hand.pot_size_bb,
            "is_all_in": hand.is_all_in or False,
            "is_showdown": hand.is_showdown or False,
            "players": hand.players or [],
            "cards_shown": hand.cards_shown or [],
            "board": hand.board,
            "highlight_score": hand.highlight_score or 0.0,
            "tags": hand.tags or [],
            "created_at": hand.created_at.isoformat() if hand.created_at else None,
        }

    def _player_to_dict(self, player: Player) -> dict:
        """Convert Player model to dict"""
        return {
            "name": player.name,
            "display_name": player.display_name,
            "country": player.country,
            "total_hands": player.total_hands or 0,
            "total_wins": player.total_wins or 0,
            "total_all_ins": player.total_all_ins or 0,
            "avg_pot_bb": player.avg_pot_bb or 0.0,
            "first_seen_at": player.first_seen_at.isoformat() if player.first_seen_at else None,
            "last_seen_at": player.last_seen_at.isoformat() if player.last_seen_at else None,
        }

    def _tournament_to_dict(self, tournament: Tournament) -> dict:
        """Convert Tournament model to dict"""
        return {
            "id": tournament.id,
            "catalog_id": tournament.catalog_id,
            "name": tournament.name,
            "year": tournament.year,
            "location": tournament.location,
            "start_date": tournament.start_date.isoformat() if tournament.start_date else None,
            "end_date": tournament.end_date.isoformat() if tournament.end_date else None,
            "event_count": tournament.event_count or 0,
            "created_at": tournament.created_at.isoformat() if tournament.created_at else None,
        }
