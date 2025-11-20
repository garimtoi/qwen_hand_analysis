#!/usr/bin/env python3
"""
Reorder routes in videos.py to fix FastAPI route matching issue.
Specific paths must come before parameterized paths.
"""

def reorder_routes():
    """Reorder routes: specific paths before {video_id}"""

    file_path = "backend/api/routes/videos.py"

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split into sections
    lines = content.split('\n')

    # Find section boundaries
    section_starts = []
    for i, line in enumerate(lines):
        if line.startswith('@router.'):
            section_starts.append(i)

    # Extract sections
    sections = []
    for i in range(len(section_starts)):
        start = section_starts[i]
        end = section_starts[i+1] if i+1 < len(section_starts) else len(lines)
        sections.append((start, end, '\n'.join(lines[start:end])))

    # Categorize sections
    imports_and_header = '\n'.join(lines[:section_starts[0]])

    local_list = None  # /videos
    local_detail = None  # /videos/{video_id}
    gcs_routes = []  # /videos/gcs, /videos/completed, etc.

    for start, end, section in sections:
        # Check route path
        route_line = lines[start]
        if '"/videos/gcs"' in section or '"/videos/completed"' in section:
            gcs_routes.append(section)
        elif '"/videos/{video_id}"' in section:
            local_detail = section
        elif '"/videos"' in route_line and 'gcs' not in section:
            local_list = section
        else:
            gcs_routes.append(section)  # Safe default

    # Reorder: imports -> local_list -> gcs_routes -> local_detail
    ordered = [imports_and_header]

    if local_list:
        ordered.append(local_list)

    ordered.extend(gcs_routes)

    if local_detail:
        ordered.append(local_detail)

    # Write back
    new_content = '\n\n'.join(ordered) + '\n'

    # Backup original
    import shutil
    shutil.copy(file_path, file_path + '.backup')

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print(f"✅ Routes reordered successfully!")
    print(f"📦 Backup saved: {file_path}.backup")
    print(f"\nNew order:")
    print(f"1. /videos (local list)")
    print(f"2. /videos/gcs (GCS routes) - {len(gcs_routes)} routes")
    print(f"3. /videos/{{video_id}} (local detail) - at end")

if __name__ == '__main__':
    reorder_routes()
