"""Analyze NAS folder structure for categorization"""
import sqlite3
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

conn = sqlite3.connect('data/pokervod.db')
cursor = conn.cursor()

# Get all NAS paths
cursor.execute('SELECT nas_path FROM files')
rows = cursor.fetchall()

folders = {}
subfolder_map = {}

for row in rows:
    path = row[0]
    # Normalize path separators
    normalized = re.sub(r'[\\]+', '/', path)

    # Extract folder after ARCHIVE
    match = re.search(r'ARCHIVE/([^/]+)', normalized)
    if match:
        folder = match.group(1)
        folders[folder] = folders.get(folder, 0) + 1

        # Extract subfolder if exists
        match2 = re.search(r'ARCHIVE/[^/]+/([^/]+)', normalized)
        if match2:
            subfolder = match2.group(1)
            key = f"{folder}/{subfolder}"
            subfolder_map[key] = subfolder_map.get(key, 0) + 1

print('=== NAS 폴더 구조 (Level 1) ===')
for folder, count in sorted(folders.items(), key=lambda x: -x[1]):
    print(f'{folder}: {count} files')

print(f'\n총 폴더 수: {len(folders)}')
print(f'총 파일 수: {sum(folders.values())}')

print('\n=== 서브폴더 구조 (Level 2) ===')
current_parent = None
for key, count in sorted(subfolder_map.items()):
    parent = key.split('/')[0]
    if parent != current_parent:
        print(f'\n[{parent}]')
        current_parent = parent
    subfolder = key.split('/')[1]
    print(f'  {subfolder}: {count}')

conn.close()
