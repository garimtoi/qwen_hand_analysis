"""
Run PostgreSQL Migration Script

Applies full-text search migration to existing database
"""

import os
import sys
from pathlib import Path
import asyncio
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT


def get_db_config():
    """Get database configuration from environment or defaults"""
    return {
        'host': os.getenv('POSTGRES_HOST', 'localhost'),
        'port': int(os.getenv('POSTGRES_PORT', '5432')),
        'database': os.getenv('POSTGRES_DB', 'pokervod'),
        'user': os.getenv('POSTGRES_USER', 'postgres'),
        'password': os.getenv('POSTGRES_PASSWORD', 'postgres'),
    }


def run_migration(migration_file: Path, dry_run: bool = False):
    """
    Run migration SQL file

    Args:
        migration_file: Path to SQL migration file
        dry_run: If True, only print SQL without executing
    """
    print(f"Running migration: {migration_file.name}")
    print("=" * 60)

    # Read migration SQL
    with open(migration_file, 'r', encoding='utf-8') as f:
        sql = f.read()

    if dry_run:
        print("DRY RUN MODE - SQL to be executed:")
        print("-" * 60)
        print(sql)
        print("-" * 60)
        print("Migration not applied (dry run)")
        return

    # Connect to database
    config = get_db_config()
    print(f"Connecting to {config['host']}:{config['port']}/{config['database']}...")

    try:
        conn = psycopg2.connect(**config)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        # Execute migration
        print("Executing migration SQL...")
        cursor.execute(sql)

        # Verify indexes were created
        print("\nVerifying indexes...")
        cursor.execute("""
            SELECT
                tablename,
                indexname,
                indexdef
            FROM pg_indexes
            WHERE tablename IN ('files', 'hands', 'tournaments', 'players')
                AND indexname LIKE '%search%'
            ORDER BY tablename, indexname;
        """)

        indexes = cursor.fetchall()
        print(f"Found {len(indexes)} search-related indexes:")
        for table, index_name, _ in indexes:
            print(f"  - {table}.{index_name}")

        # Check search_vector columns
        print("\nVerifying search_vector columns...")
        cursor.execute("""
            SELECT
                table_name,
                column_name,
                data_type
            FROM information_schema.columns
            WHERE column_name = 'search_vector'
                AND table_name IN ('files', 'hands', 'tournaments', 'players')
            ORDER BY table_name;
        """)

        columns = cursor.fetchall()
        print(f"Found {len(columns)} search_vector columns:")
        for table, column, dtype in columns:
            print(f"  - {table}.{column} ({dtype})")

        # Test full-text search function
        print("\nTesting search functions...")
        cursor.execute("SELECT COUNT(*) FROM hands;")
        hand_count = cursor.fetchone()[0]
        print(f"  - Total hands in database: {hand_count}")

        if hand_count > 0:
            cursor.execute("""
                SELECT COUNT(*) FROM hands
                WHERE search_vector IS NOT NULL;
            """)
            indexed_count = cursor.fetchone()[0]
            print(f"  - Hands with search_vector: {indexed_count}")
            print(f"  - Index coverage: {indexed_count/hand_count*100:.1f}%")

        cursor.close()
        conn.close()

        print("\n" + "=" * 60)
        print("✅ Migration completed successfully!")
        print("=" * 60)

    except psycopg2.Error as e:
        print(f"\n❌ Migration failed: {e}")
        sys.exit(1)


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Run PostgreSQL migration')
    parser.add_argument(
        '--migration',
        type=str,
        default='001_add_fulltext_search.sql',
        help='Migration file name (default: 001_add_fulltext_search.sql)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Print SQL without executing'
    )

    args = parser.parse_args()

    # Locate migration file
    script_dir = Path(__file__).parent
    migrations_dir = script_dir / 'migrations'
    migration_file = migrations_dir / args.migration

    if not migration_file.exists():
        print(f"❌ Migration file not found: {migration_file}")
        sys.exit(1)

    run_migration(migration_file, dry_run=args.dry_run)


if __name__ == '__main__':
    main()
