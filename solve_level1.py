#!/usr/bin/env python3
import json
import os
import sys

def solve():
    input_filename = "1.json"
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        input_filename = sys.argv[1]

    with open(input_filename, "r", encoding="utf-8") as f:
        level_data = json.load(f)

    rows = level_data.get("rows", 50)
    cols = level_data.get("cols", 50)
    total_ticks = level_data.get("ticks", 500)

    terrain_grid = [[0 for _ in range(cols)] for _ in range(rows)]
    soil_grid = [[0 for _ in range(cols)] for _ in range(rows)]

    for cell in level_data.get("cells", []):
        r, c = cell["row"], cell["col"]
        if 0 <= r < rows and 0 <= c < cols:
            terrain_grid[r][c] = cell.get("terrain", 0)
            soil_grid[r][c] = cell.get("soil", 0)

    def get_plantable_cells(r_start, r_end, checker=True, reverse_rows=False):
        valid = []
        r_range = range(r_end, r_start - 1, -1) if reverse_rows else range(r_start, r_end + 1)
        for r in r_range:
            for c in range(cols):
                if checker and ((r + c) % 2 != 0):
                    continue
                if 0 <= r < rows and 0 <= c < cols:
                    if terrain_grid[r][c] == 0 and soil_grid[r][c] in (0, 1):
                        valid.append((r, c))
        return valid

    # 5 Isolated horizontal bands separated by 2-row buffer zones
    # Oak Tree (rows 0-8) is 33 rows away from Grass (rows 41-49): 100% shade immune!
    oak_cells = get_plantable_cells(0, 8, checker=True)
    rose_cells = get_plantable_cells(11, 18, checker=True)
    lavender_cells = get_plantable_cells(21, 28, checker=True)
    sunflower_cells = get_plantable_cells(31, 38, checker=True)
    grass_cells = get_plantable_cells(41, 49, checker=True, reverse_rows=True)

    # Exact uniform distribution across all 5 starter species (125 each = 625 total)
    target_count = 125
    for pool in [oak_cells, rose_cells, lavender_cells, sunflower_cells, grass_cells]:
        target_count = min(target_count, len(pool))

    # Strict Chronological Queue
    actions_queue = []
    for r, c in oak_cells[:target_count]:
        actions_queue.append({"plant_index": 12, "row": r, "col": c})
    for r, c in rose_cells[:target_count]:
        actions_queue.append({"plant_index": 2, "row": r, "col": c})
    for r, c in lavender_cells[:target_count]:
        actions_queue.append({"plant_index": 6, "row": r, "col": c})
    for r, c in sunflower_cells[:target_count]:
        actions_queue.append({"plant_index": 5, "row": r, "col": c})
    for r, c in grass_cells[:target_count]:
        actions_queue.append({"plant_index": 1, "row": r, "col": c})

    batch_size = 20
    batches = [
        actions_queue[i:i + batch_size]
        for i in range(0, len(actions_queue), batch_size)
    ]

    total_batches = len(batches)
    end_tick = total_ticks - 1  # 499
    start_tick = end_tick - total_batches + 1  # Tick 469: zero time to invade or collide!

    actions = []
    current_tick = start_tick
    for batch in batches:
        if current_tick >= total_ticks:
            break
        actions.append({
            "tick": current_tick,
            "plants": batch
        })
        current_tick += 1

    with open("solution.json", "w", encoding="utf-8") as f:
        json.dump({"actions": actions}, f, indent=2)

    total_planted = sum(len(a["plants"]) for a in actions)
    print(f"Level 1: Scheduled {total_planted} plants across ticks {start_tick} to {current_tick - 1}.")
    print(f"Exact uniform 20% balance: {target_count} plants per species across all 5 starters.")

if __name__ == "__main__":
    solve()