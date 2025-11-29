"""
Migration: 002_add_subcatalog (SQLite version)
Description: Add SubCatalog model for hierarchical folder-based categorization
Date: 2024-11-30
Issue: #39
"""

import sqlite3
import os
from pathlib import Path

# Default SQLite database path
DEFAULT_DB_PATH = Path(__file__).parent.parent.parent.parent / "data" / "pokervod.db"


def migrate_sqlite(db_path: str = None):
    """Run SQLite migration to add subcatalog support"""
    if db_path is None:
        db_path = str(DEFAULT_DB_PATH)

    print(f"Running SQLite migration on: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # Step 1: Create subcatalogs table
        print("Creating subcatalogs table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subcatalogs (
                id VARCHAR(100) PRIMARY KEY,
                catalog_id VARCHAR(50) NOT NULL,
                name VARCHAR(200) NOT NULL,
                description TEXT,
                display_order INTEGER DEFAULT 0,
                tournament_count INTEGER DEFAULT 0,
                file_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                search_vector TEXT,
                FOREIGN KEY (catalog_id) REFERENCES catalogs(id) ON DELETE CASCADE
            )
        """)

        # Step 2: Create indexes
        print("Creating indexes...")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_subcatalogs_catalog ON subcatalogs(catalog_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_subcatalogs_order ON subcatalogs(display_order)")

        # Step 3: Check if subcatalog_id column exists in tournaments
        cursor.execute("PRAGMA table_info(tournaments)")
        columns = [col[1] for col in cursor.fetchall()]

        if 'subcatalog_id' not in columns:
            print("Adding subcatalog_id column to tournaments...")
            # SQLite doesn't support ADD COLUMN with FK constraint, so we add it without FK
            cursor.execute("ALTER TABLE tournaments ADD COLUMN subcatalog_id VARCHAR(100)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tournaments_subcatalog ON tournaments(subcatalog_id)")
        else:
            print("subcatalog_id column already exists in tournaments")

        # Step 4: Insert default subcatalogs
        print("Inserting default subcatalogs...")
        default_subcatalogs = [
            # WSOP SubCatalogs
            ('wsop-archive', 'wsop', 'WSOP Archive (PRE-2016)', 'Historical WSOP footage from 1973-2015', 1),
            ('wsop-brazil', 'wsop', 'WSOP Brazil', 'World Series of Poker Brazil', 2),
            ('wsop-circuit', 'wsop', 'WSOP Circuit', 'WSOP Circuit Events', 3),
            ('wsop-super-circuit', 'wsop', 'WSOP Super Circuit', 'WSOP Super Circuit Events', 4),
            ('wsop-main', 'wsop', 'WSOP Main Events', 'Main WSOP Events (2016+)', 0),
            # HCL SubCatalogs
            ('hcl-2025', 'hcl', 'HCL 2025', 'Hustler Casino Live 2025 Season', 0),
            ('hcl-clips', 'hcl', 'HCL Poker Clips', 'Highlight clips from HCL', 1),
            # PAD SubCatalogs
            ('pad-s12', 'pad', 'PAD Season 12', 'Poker After Dark Season 12', 0),
            ('pad-s13', 'pad', 'PAD Season 13', 'Poker After Dark Season 13', 1),
            # MPP SubCatalogs
            ('mpp-1m', 'mpp', '$1M GTD', '$1M Guaranteed Mystery Bounty', 0),
            ('mpp-2m', 'mpp', '$2M GTD', '$2M Guaranteed Luxon Pay Grand Final', 1),
            ('mpp-5m', 'mpp', '$5M GTD', '$5M Guaranteed MPP Main Event', 2),
            # GGMillions
            ('ggmillions-main', 'ggpoker', 'GGMillions', 'GGPoker Super High Roller events', 0),
        ]

        for sc in default_subcatalogs:
            try:
                cursor.execute("""
                    INSERT OR IGNORE INTO subcatalogs (id, catalog_id, name, description, display_order)
                    VALUES (?, ?, ?, ?, ?)
                """, sc)
            except sqlite3.IntegrityError:
                print(f"  Skipping existing subcatalog: {sc[0]}")

        conn.commit()
        print("Migration completed successfully!")

        # Print summary
        cursor.execute("SELECT COUNT(*) FROM subcatalogs")
        count = cursor.fetchone()[0]
        print(f"Total subcatalogs: {count}")

    except Exception as e:
        conn.rollback()
        print(f"Migration failed: {e}")
        raise
    finally:
        conn.close()


def rollback_sqlite(db_path: str = None):
    """Rollback the SQLite migration"""
    if db_path is None:
        db_path = str(DEFAULT_DB_PATH)

    print(f"Rolling back SQLite migration on: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # SQLite doesn't support DROP COLUMN, so we need to recreate the table
        # For now, just set subcatalog_id to NULL for all tournaments
        cursor.execute("UPDATE tournaments SET subcatalog_id = NULL")

        # Drop subcatalogs table
        cursor.execute("DROP TABLE IF EXISTS subcatalogs")
        cursor.execute("DROP INDEX IF EXISTS idx_subcatalogs_catalog")
        cursor.execute("DROP INDEX IF EXISTS idx_subcatalogs_order")
        cursor.execute("DROP INDEX IF EXISTS idx_tournaments_subcatalog")

        conn.commit()
        print("Rollback completed successfully!")

    except Exception as e:
        conn.rollback()
        print(f"Rollback failed: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--rollback":
        db_path = sys.argv[2] if len(sys.argv) > 2 else None
        rollback_sqlite(db_path)
    else:
        db_path = sys.argv[1] if len(sys.argv) > 1 else None
        migrate_sqlite(db_path)
