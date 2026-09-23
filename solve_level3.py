#!/usr/bin/env python3
import json
import os
import sys

def solve():
    input_filename = "3.json"
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        input_filename = sys.argv[1]

    with open(input_filename, "r", encoding="utf-8") as f:
        level_data = json.load(f)

    rows = level_data.get("rows", 150)
    cols = level_data.get("cols", 150)
    total_ticks = level_data.get("ticks", 800)

    terrain_grid = [[0 for _ in range(cols)] for _ in range(rows)]
    soil_grid = [[0 for _ in range(cols)] for _ in range(rows)]

    for cell in level_data.get("cells", []):
        r, c = cell["row"], cell["col"]
        if 0 <= r < rows and 0 <= c < cols:
            terrain_grid[r][c] = cell.get("terrain", 0)
            soil_grid[r][c] = cell.get("soil", 0)

    def is_plantable(r, c):
        if not (0 <= r < rows and 0 <= c < cols):
            return False
        return terrain_grid[r][c] == 0 and soil_grid[r][c] in (0, 1)

    def is_adjacent_to_rock_or_path(r, c):
        if not is_plantable(r, c):
            return False
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                if terrain_grid[nr][nc] in (1, 2):
                    return True
        return False

    occupied = set()

    def get_zone_cells(r_start, r_end, step_r=1, step_c=1, condition=None):
        valid = []
        for r in range(r_start, r_end + 1, step_r):
            for c in range(0, cols, step_c):
                if (r, c) not in occupied and is_plantable(r, c):
                    if condition is None or condition(r, c):
                        valid.append((r, c))
        return valid

    # 1. Tame Oak Tree: only 55 seeds in the southern sector so it reaches ~3,200, NOT 8,588!
    oak_seeds = get_zone_cells(126, 148, step_r=5, step_c=6)[:55]
    for pt in oak_seeds: occupied.add(pt)

    # 2. Balanced Grass: 65 seeds in the northern sector -> reaches ~3,200
    grass_seeds = get_zone_cells(2, 35, step_r=4, step_c=8)[:65]
    for pt in grass_seeds: occupied.add(pt)

    # 3. Initial Lavender (20) to immediately trigger Virexids
    starter_lavender = get_zone_cells(115, 122, step_r=1, step_c=6)[:20]
    for pt in starter_lavender: occupied.add(pt)

    # 4. Balanced Dwarf Sunflower: 65 seeds in the central sector -> reaches ~3,200
    sunflower_seeds = get_zone_cells(56, 88, step_r=4, step_c=8)[:65]
    for pt in sunflower_seeds: occupied.add(pt)

    # 5. Stone Reed: adjacent to rock/path
    stone_reed_cells = get_zone_cells(0, 149, step_r=1, step_c=1, condition=is_adjacent_to_rock_or_path)[:100]
    for pt in stone_reed_cells: occupied.add(pt)

    # 6. Protected Rose Bush Reservoir (Rows 38-45) - direct planting
    rose_cells = get_zone_cells(38, 45, step_r=1, step_c=2)[:350]
    for pt in rose_cells: occupied.add(pt)

    # 7. Protected Lavender Reservoir (Rows 115-122) - direct planting
    lavender_cells = get_zone_cells(115, 122, step_r=1, step_c=2)[:350]
    for pt in lavender_cells: occupied.add(pt)

    # 8. Crystal Cactus (idx 17): Unlocked via Drought (tick 10) + Grass >= 4%
    cactus_seeds = get_zone_cells(90, 112, step_r=4, step_c=6)[:60]
    for pt in cactus_seeds: occupied.add(pt)

    # 9. Crimson Vine (idx 4): columns across rows 46-52
    crimson_cells = get_zone_cells(46, 52, step_r=1, step_c=3)[:250]
    for pt in crimson_cells: occupied.add(pt)

    actions_by_tick = {}

    def schedule_batch(tick, plant_idx, cell_list):
        curr_t = tick
        idx = 0
        while idx < len(cell_list):
            chunk = cell_list[idx:idx + 20]
            if curr_t not in actions_by_tick:
                actions_by_tick[curr_t] = []
            slots = 20 - len(actions_by_tick[curr_t])
            take = min(slots, len(chunk))
            for r, c in chunk[:take]:
                actions_by_tick[curr_t].append({
                    "plant_index": plant_idx,
                    "row": r,
                    "col": c
                })
            idx += take
            if len(actions_by_tick[curr_t]) >= 20:
                curr_t += 1
        return curr_t

    # Phase 1: Tick 701 - Initial Grass, Lavender, Oak, Sunflower
    t = 701
    t = schedule_batch(t, 1, grass_seeds[:20])
    t = schedule_batch(t, 6, starter_lavender)
    t = schedule_batch(t, 12, oak_seeds)
    t = schedule_batch(t, 5, sunflower_seeds)
    t = schedule_batch(t, 1, grass_seeds[20:])

    # Phase 2: Tick 704 - Virexids active -> Stone Reed (idx 11) UNLOCKED!
    t = max(t, 704)
    t = schedule_batch(t, 11, stone_reed_cells)

    # Phase 3: Tick 710 - Rose Bush & Lavender reservoirs
    t = max(t, 710)
    t = schedule_batch(t, 2, rose_cells)
    t = schedule_batch(t, 6, lavender_cells)

    # Phase 4: Tick 722 - Grass >= 4% with Drought event -> Crystal Cactus (idx 17) UNLOCKED!
    t = max(t, 722)
    t = schedule_batch(t, 17, cactus_seeds)

    # Phase 5: Tick 735 - Group coverage >= 2% -> Nectaris -> Crimson Vine (idx 4) UNLOCKED!
    t = max(t, 735)
    t = schedule_batch(t, 4, crimson_cells)

    actions = []
    for tick in sorted(actions_by_tick.keys()):
        if tick < total_ticks and actions_by_tick[tick]:
            actions.append({
                "tick": tick,
                "plants": actions_by_tick[tick][:20]
            })

    with open("solution.json", "w", encoding="utf-8") as f:
        json.dump({"actions": actions}, f, indent=2)

    total_planted = sum(len(a["plants"]) for a in actions)
    print(f"Level 3: Scheduled {total_planted} plants across {len(actions)} ticks.")
    print("Oak Tree contained to ~3,200; 8 balanced species active. Written to solution.json.")

if __name__ == "__main__":
    solve()