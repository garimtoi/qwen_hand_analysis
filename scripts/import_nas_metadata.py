"""
NAS Metadata Importer

Imports archive-analyzer CSV data to PostgreSQL OTT database
Creates catalog hierarchy: Catalog -> Tournament -> Event -> File
"""

import csv
import os
import re
import psycopg2
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# Database connection
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'pokervod',
    'user': 'pokervod',
    'password': os.getenv('DB_PASSWORD', 'pokervod_secure_password')
}

# CSV path
CSV_PATH = Path('D:/AI/claude01/archive-analyzer/data/output/media_metadata.csv')

# Catalog mappings from folder structure
CATALOG_MAP = {
    'WSOP': ('wsop', 'World Series of Poker', 'WSOP official tournament archive'),
    'HCL': ('hcl', 'Hustler Casino Live', 'HCL live stream archive'),
    'PAD': ('pad', 'Poker After Dark', 'NBC Poker After Dark series'),
    'MPP': ('mpp', 'Mediterranean Poker Party', 'MPP tournament series'),
    'GGMillions': ('ggmillions', 'GGMillions', 'GGPoker million dollar events'),
}


def parse_path_hierarchy(nas_path: str) -> dict:
    """
    Parse NAS path to extract catalog, tournament, event info

    Example paths:
    \\10.10.100.122\docker\GGPNAs\ARCHIVE\WSOP\WSOP-SC\2025 WSOP-SC (Cyprus)\...
    \\10.10.100.122\docker\GGPNAs\ARCHIVE\HCL\2025\...
    """
    # Normalize path
    path = nas_path.replace('\\', '/').replace('//', '/')

    # Find ARCHIVE position
    if 'ARCHIVE/' not in path:
        return None

    after_archive = path.split('ARCHIVE/')[1]
    parts = [p for p in after_archive.split('/') if p]

    if len(parts) < 2:
        return None

    catalog_key = parts[0]

    # Get catalog info
    if catalog_key not in CATALOG_MAP:
        return None

    catalog_id, catalog_name, catalog_desc = CATALOG_MAP[catalog_key]

    # Parse tournament and event based on catalog
    tournament_id = None
    tournament_name = None
    tournament_year = None
    event_id = None
    event_name = None

    if catalog_key == 'WSOP':
        # WSOP has complex structure
        if len(parts) >= 2:
            sub = parts[1]
            if 'ARCHIVE (PRE-2016)' in sub:
                # Old archive
                if len(parts) >= 4:
                    archive_era = parts[2]  # e.g., "WSOP Archive (2003-2010)"
                    year_folder = parts[3]  # e.g., "WSOP 2007" or "2002"

                    # Extract year
                    year_match = re.search(r'(\d{4})', year_folder)
                    if year_match:
                        tournament_year = int(year_match.group(1))
                        tournament_id = f'wsop-archive-{tournament_year}'
                        tournament_name = f'WSOP Archive {tournament_year}'

                        # Event is the sub-folder or file folder
                        if len(parts) >= 5:
                            event_name = parts[4]
                        else:
                            event_name = year_folder
                        event_id = f'{tournament_id}-{event_name[:50].replace(" ", "-").lower()}'
            else:
                # Modern WSOP (WSOP-BR, WSOP-SC, WSOP-C)
                if len(parts) >= 3:
                    series = parts[1]  # e.g., "WSOP-SC"
                    tournament_folder = parts[2]  # e.g., "2025 WSOP-SC (Cyprus)"

                    year_match = re.search(r'(\d{4})', tournament_folder)
                    if year_match:
                        tournament_year = int(year_match.group(1))

                    tournament_id = f'{series.lower()}-{tournament_year or "unknown"}'
                    tournament_name = tournament_folder

                    if len(parts) >= 4:
                        event_name = parts[3]
                        event_id = f'{tournament_id}-{event_name[:50].replace(" ", "-").lower()}'
                    else:
                        event_name = tournament_folder
                        event_id = f'{tournament_id}-main'

    elif catalog_key == 'HCL':
        if len(parts) >= 2:
            year_folder = parts[1]
            year_match = re.search(r'(\d{4})', year_folder)
            if year_match:
                tournament_year = int(year_match.group(1))
            tournament_id = f'hcl-{tournament_year or "unknown"}'
            tournament_name = f'HCL {tournament_year} Season'
            event_name = year_folder
            event_id = f'{tournament_id}-sessions'

    elif catalog_key == 'PAD':
        if len(parts) >= 2:
            season = parts[1]  # e.g., "PAD S13"
            tournament_id = season.lower().replace(' ', '-')
            tournament_name = season
            tournament_year = 2024 if 'S13' in season else 2023
            event_name = season
            event_id = f'{tournament_id}-full'

    elif catalog_key == 'MPP':
        if len(parts) >= 2:
            event_folder = parts[1]
            tournament_id = 'mpp-2025'
            tournament_name = 'Mediterranean Poker Party 2025'
            tournament_year = 2025
            event_name = event_folder
            event_id = f'mpp-{event_folder[:50].replace(" ", "-").lower()}'

    elif catalog_key == 'GGMillions':
        tournament_id = 'ggmillions-2025'
        tournament_name = 'GGMillions 2025'
        tournament_year = 2025
        event_name = parts[1] if len(parts) > 1 else 'Main'
        event_id = f'ggmillions-{event_name[:30].replace(" ", "-").lower()}'

    return {
        'catalog_id': catalog_id,
        'catalog_name': catalog_name,
        'catalog_desc': catalog_desc,
        'tournament_id': tournament_id,
        'tournament_name': tournament_name,
        'tournament_year': tournament_year,
        'event_id': event_id,
        'event_name': event_name,
    }


def generate_file_id(nas_path: str) -> str:
    """Generate unique file ID from path"""
    path = nas_path.replace('\\', '/').replace('//', '/')
    parts = [p for p in path.split('/') if p]

    if len(parts) >= 3:
        relevant = parts[-3:]
    else:
        relevant = parts

    file_id = '_'.join(relevant).replace('.', '_').replace(' ', '_')

    # Limit length and clean
    file_id = re.sub(r'[^a-zA-Z0-9_-]', '', file_id)
    return file_id[:200]


def format_resolution(width, height):
    """Format resolution string"""
    if not width or not height:
        return None
    try:
        h = int(height)
        if h >= 2160:
            return '4K'
        elif h >= 1080:
            return '1080p'
        elif h >= 720:
            return '720p'
        elif h >= 480:
            return '480p'
        else:
            return f'{width}x{height}'
    except:
        return None


def main():
    print(f"[*] Reading CSV from: {CSV_PATH}")

    if not CSV_PATH.exists():
        print(f"[ERROR] CSV file not found: {CSV_PATH}")
        return

    # Read CSV
    rows = []
    with open(CSV_PATH, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    print(f"[*] Found {len(rows)} rows in CSV")

    # Filter video files only
    video_exts = {'.mp4', '.mov', '.mkv', '.avi', '.webm'}
    video_rows = [r for r in rows if r.get('Container', '').lower() in video_exts]
    print(f"[*] Found {len(video_rows)} video files")

    # Collect unique catalogs, tournaments, events
    catalogs = {}
    tournaments = {}
    events = {}
    files = []

    for row in video_rows:
        nas_path = row.get('Path', '')
        if not nas_path:
            continue

        hierarchy = parse_path_hierarchy(nas_path)
        if not hierarchy or not hierarchy.get('tournament_id'):
            continue

        # Catalog
        cat_id = hierarchy['catalog_id']
        if cat_id not in catalogs:
            catalogs[cat_id] = {
                'id': cat_id,
                'name': hierarchy['catalog_name'],
                'description': hierarchy['catalog_desc'],
            }

        # Tournament
        tour_id = hierarchy['tournament_id']
        if tour_id and tour_id not in tournaments:
            tournaments[tour_id] = {
                'id': tour_id,
                'catalog_id': cat_id,
                'name': hierarchy['tournament_name'],
                'year': hierarchy['tournament_year'],
            }

        # Event
        event_id = hierarchy['event_id']
        if event_id and event_id not in events:
            events[event_id] = {
                'id': event_id,
                'tournament_id': tour_id,
                'name': hierarchy['event_name'],
            }

        # File
        file_id = generate_file_id(nas_path)
        try:
            files.append({
                'id': file_id,
                'event_id': event_id,
                'nas_path': nas_path,
                'filename': row.get('Filename', ''),
                'size_bytes': int(row.get('Size (bytes)', 0) or 0),
                'duration_sec': float(row.get('Duration (sec)', 0) or 0),
                'resolution': format_resolution(row.get('Width'), row.get('Height')),
                'codec': row.get('Video Codec', ''),
                'fps': float(row.get('FPS', 0) or 0),
                'bitrate_kbps': int(float(row.get('Bitrate', 0) or 0) / 1000),
            })
        except Exception as e:
            print(f"[WARNING] Error parsing file: {e}")
            continue

    print(f"[*] Parsed: {len(catalogs)} catalogs, {len(tournaments)} tournaments, {len(events)} events, {len(files)} files")

    # Connect to database
    print(f"[*] Connecting to PostgreSQL...")
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    try:
        # Clear existing sample data
        print("[*] Clearing existing data...")
        cur.execute("DELETE FROM hands;")
        cur.execute("DELETE FROM files;")
        cur.execute("DELETE FROM events;")
        cur.execute("DELETE FROM tournaments;")
        cur.execute("DELETE FROM catalogs;")

        # Insert catalogs
        print(f"[*] Inserting {len(catalogs)} catalogs...")
        for cat in catalogs.values():
            cur.execute("""
                INSERT INTO catalogs (id, name, description)
                VALUES (%s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description
            """, (cat['id'], cat['name'], cat['description']))

        # Insert tournaments
        print(f"[*] Inserting {len(tournaments)} tournaments...")
        for tour in tournaments.values():
            cur.execute("""
                INSERT INTO tournaments (id, catalog_id, name, year)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, year = EXCLUDED.year
            """, (tour['id'], tour['catalog_id'], tour['name'], tour['year']))

        # Insert events
        print(f"[*] Inserting {len(events)} events...")
        for evt in events.values():
            if evt['tournament_id'] not in tournaments:
                continue
            cur.execute("""
                INSERT INTO events (id, tournament_id, name)
                VALUES (%s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name
            """, (evt['id'], evt['tournament_id'], evt['name']))

        # Insert files
        print(f"[*] Inserting {len(files)} files...")
        inserted = 0
        for f in files:
            if f['event_id'] not in events:
                continue
            try:
                cur.execute("""
                    INSERT INTO files (id, event_id, nas_path, filename, size_bytes, duration_sec, resolution, codec, fps, bitrate_kbps, analysis_status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending')
                    ON CONFLICT (id) DO UPDATE SET
                        filename = EXCLUDED.filename,
                        size_bytes = EXCLUDED.size_bytes,
                        duration_sec = EXCLUDED.duration_sec
                """, (
                    f['id'], f['event_id'], f['nas_path'], f['filename'],
                    f['size_bytes'], f['duration_sec'], f['resolution'],
                    f['codec'], f['fps'], f['bitrate_kbps']
                ))
                inserted += 1
            except Exception as e:
                print(f"[WARNING] Failed to insert file: {e}")
                continue

        conn.commit()
        print(f"[*] Successfully inserted {inserted} files")

        # Print summary
        cur.execute("SELECT COUNT(*) FROM catalogs")
        cat_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM tournaments")
        tour_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM events")
        evt_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM files")
        file_count = cur.fetchone()[0]

        print(f"\n[*] Database Summary:")
        print(f"    Catalogs: {cat_count}")
        print(f"    Tournaments: {tour_count}")
        print(f"    Events: {evt_count}")
        print(f"    Files: {file_count}")

    except Exception as e:
        print(f"[ERROR] Database error: {e}")
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    print("\n[*] Import completed!")


if __name__ == '__main__':
    main()
