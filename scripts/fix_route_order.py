#!/usr/bin/env python3
"""Fix route order in videos.py - move GCS routes before {video_id}"""

import shutil

def fix_routes():
    file_path = "backend/api/routes/videos.py"

    # Backup
    shutil.copy(file_path, file_path + '.backup')

    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    # Section boundaries (0-indexed)
    header = lines[:20]  # Lines 1-20: imports
    local_list = lines[20:84]  # Lines 21-84: GET /videos
    local_detail = lines[84:158]  # Lines 85-158: GET /videos/{video_id}
    gcs_and_rest = lines[158:]  # Lines 159+: All GCS routes

    # New order: header + local_list + gcs_routes + local_detail
    reordered = header + local_list + gcs_and_rest + [''] + local_detail

    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(reordered)

    print("✅ Route order fixed!")
    print("📦 Backup:", file_path + '.backup')
    print("\nNew order:")
    print("1. Imports (lines 1-20)")
    print("2. GET /videos - local list")
    print("3. GET /videos/gcs* - GCS routes (moved before {video_id})")
    print("4. GET /videos/{video_id} - local detail (now at end)")

if __name__ == '__main__':
    fix_routes()
