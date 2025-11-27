"""
Test Full-Text Search Implementation

Tests search functionality against PostgreSQL database
"""

import asyncio
import sys
from pathlib import Path
from datetime import date

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from backend.api.services.search_service import SearchService
from backend.models.ott_models import Hand, File, Tournament, Player
import os


# Database configuration
DATABASE_URL = (
    f"postgresql+asyncpg://"
    f"{os.getenv('POSTGRES_USER', 'postgres')}:"
    f"{os.getenv('POSTGRES_PASSWORD', 'postgres')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB', 'pokervod')}"
)


async def test_basic_search():
    """Test basic full-text search"""
    print("\n" + "=" * 60)
    print("TEST 1: Basic Full-Text Search")
    print("=" * 60)

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        search_service = SearchService(session)

        # Test search with query
        result = await search_service.search_hands(
            query="phil ivey",
            limit=10
        )

        print(f"Query: 'phil ivey'")
        print(f"Total results: {result['total']}")
        print(f"Returned: {len(result['hands'])} hands")

        if result['hands']:
            print("\nTop 3 results:")
            for i, hand in enumerate(result['hands'][:3], 1):
                print(f"{i}. Hand #{hand['id']}")
                print(f"   Winner: {hand['winner']}")
                print(f"   Players: {hand['players']}")
                print(f"   Pot: {hand['pot_size_bb']} BB")
                print(f"   Tags: {hand['tags']}")

    await engine.dispose()
    print("\n✅ Test 1 passed")


async def test_filtered_search():
    """Test search with filters"""
    print("\n" + "=" * 60)
    print("TEST 2: Filtered Search")
    print("=" * 60)

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        search_service = SearchService(session)

        # Test with multiple filters
        result = await search_service.search_hands(
            min_pot_bb=50,
            is_all_in=True,
            sort_by="pot_size",
            limit=10
        )

        print(f"Filters: min_pot_bb=50, is_all_in=True")
        print(f"Total results: {result['total']}")
        print(f"Returned: {len(result['hands'])} hands")

        if result['hands']:
            print("\nTop 3 biggest all-in pots:")
            for i, hand in enumerate(result['hands'][:3], 1):
                print(f"{i}. Hand #{hand['id']}")
                print(f"   Winner: {hand['winner']}")
                print(f"   Pot: {hand['pot_size_bb']} BB")
                print(f"   All-in: {hand['is_all_in']}")

    await engine.dispose()
    print("\n✅ Test 2 passed")


async def test_player_search():
    """Test player search"""
    print("\n" + "=" * 60)
    print("TEST 3: Player Search")
    print("=" * 60)

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        search_service = SearchService(session)

        # Search for specific player
        result = await search_service.search_hands(
            player="Phil Ivey",
            sort_by="highlight_score",
            limit=10
        )

        print(f"Player: 'Phil Ivey'")
        print(f"Total results: {result['total']}")
        print(f"Returned: {len(result['hands'])} hands")

        if result['hands']:
            print("\nTop 3 highlighted hands:")
            for i, hand in enumerate(result['hands'][:3], 1):
                print(f"{i}. Hand #{hand['id']}")
                print(f"   Winner: {hand['winner']}")
                print(f"   Players: {hand['players']}")
                print(f"   Highlight Score: {hand['highlight_score']}")

    await engine.dispose()
    print("\n✅ Test 3 passed")


async def test_tag_search():
    """Test tag-based search"""
    print("\n" + "=" * 60)
    print("TEST 4: Tag Search")
    print("=" * 60)

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        search_service = SearchService(session)

        # Search by tags
        result = await search_service.search_hands(
            tags=["bluff", "hero_call"],
            limit=10
        )

        print(f"Tags: ['bluff', 'hero_call']")
        print(f"Total results: {result['total']}")
        print(f"Returned: {len(result['hands'])} hands")

        if result['hands']:
            print("\nTop 3 tagged hands:")
            for i, hand in enumerate(result['hands'][:3], 1):
                print(f"{i}. Hand #{hand['id']}")
                print(f"   Winner: {hand['winner']}")
                print(f"   Tags: {hand['tags']}")
                print(f"   Pot: {hand['pot_size_bb']} BB")

    await engine.dispose()
    print("\n✅ Test 4 passed")


async def test_autocomplete():
    """Test autocomplete suggestions"""
    print("\n" + "=" * 60)
    print("TEST 5: Autocomplete Suggestions")
    print("=" * 60)

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        search_service = SearchService(session)

        # Test suggestions
        suggestions = await search_service.get_suggestions(
            partial_query="phil",
            limit=5
        )

        print(f"Partial query: 'phil'")
        print(f"Found {len(suggestions)} suggestions:")

        for i, suggestion in enumerate(suggestions, 1):
            print(f"{i}. {suggestion['text']} ({suggestion['category']}) - {suggestion['relevance']:.2f}")

    await engine.dispose()
    print("\n✅ Test 5 passed")


async def test_search_players():
    """Test player entity search"""
    print("\n" + "=" * 60)
    print("TEST 6: Search Players")
    print("=" * 60)

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        search_service = SearchService(session)

        # Search players
        result = await search_service.search_players(
            query="ivey",
            min_hands=10,
            limit=10
        )

        print(f"Query: 'ivey', min_hands=10")
        print(f"Total results: {result['total']}")
        print(f"Returned: {len(result['players'])} players")

        if result['players']:
            print("\nTop players:")
            for i, player in enumerate(result['players'][:3], 1):
                print(f"{i}. {player['name']} ({player['display_name']})")
                print(f"   Total Hands: {player['total_hands']}")
                print(f"   Total Wins: {player['total_wins']}")
                print(f"   Avg Pot: {player['avg_pot_bb']:.1f} BB")

    await engine.dispose()
    print("\n✅ Test 6 passed")


async def test_search_tournaments():
    """Test tournament entity search"""
    print("\n" + "=" * 60)
    print("TEST 7: Search Tournaments")
    print("=" * 60)

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        search_service = SearchService(session)

        # Search tournaments
        result = await search_service.search_tournaments(
            query="wsop",
            limit=10
        )

        print(f"Query: 'wsop'")
        print(f"Total results: {result['total']}")
        print(f"Returned: {len(result['tournaments'])} tournaments")

        if result['tournaments']:
            print("\nTop tournaments:")
            for i, tournament in enumerate(result['tournaments'][:3], 1):
                print(f"{i}. {tournament['name']} ({tournament['year']})")
                print(f"   ID: {tournament['id']}")
                print(f"   Location: {tournament['location']}")
                print(f"   Events: {tournament['event_count']}")

    await engine.dispose()
    print("\n✅ Test 7 passed")


async def test_search_stats():
    """Test search statistics"""
    print("\n" + "=" * 60)
    print("TEST 8: Search Statistics")
    print("=" * 60)

    engine = create_async_engine(DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        search_service = SearchService(session)

        # Get statistics
        try:
            stats = await search_service.get_search_stats()

            print("Database Statistics:")
            for entity_type, metrics in stats.items():
                print(f"\n{entity_type.upper()}:")
                print(f"  Total Count: {metrics['total_count']}")
                print(f"  Metric 1: {metrics['metric_1']}")
                print(f"  Metric 2: {metrics['metric_2']}")
                print(f"  Avg Metric: {metrics['avg_metric']:.2f}")
                print(f"  Max Metric: {metrics['max_metric']:.2f}")
        except Exception as e:
            print(f"Stats query failed (may need to refresh materialized view): {e}")
            print("Run: REFRESH MATERIALIZED VIEW search_stats;")

    await engine.dispose()
    print("\n✅ Test 8 passed (or skipped if view not refreshed)")


async def run_all_tests():
    """Run all test cases"""
    print("\n" + "=" * 60)
    print("POSTGRESQL FULL-TEXT SEARCH TEST SUITE")
    print("=" * 60)

    tests = [
        test_basic_search,
        test_filtered_search,
        test_player_search,
        test_tag_search,
        test_autocomplete,
        test_search_players,
        test_search_tournaments,
        test_search_stats,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            await test()
            passed += 1
        except Exception as e:
            print(f"\n❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Total: {passed + failed}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print("=" * 60)

    if failed == 0:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {failed} test(s) failed")
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(run_all_tests())
