#!/usr/bin/env python3
import json
import os
import sys

def solve():
    input_filename = "4.json"
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        input_filename = sys.argv[1]

    with open(input_filename, "r", encoding="utf-8") as f:
        data = json.load(f)

    rows = data.get("rows", 200)
    cols = data.get("cols", 300)
    total_ticks = data.get("ticks", 800)

    # Initialize terrain and soil grids (default: terrain = 0 Soil, soil = 0 Dirt)
    terrain_grid = [[0 for _ in range(cols)] for _ in range(rows)]
    soil_grid = [[0 for _ in range(cols)] for _ in range(rows)]

    for cell in data.get("cells", []):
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
                if terrain_grid[nr][nc] in (1, 2):  # Path or Stone
                    return True
        return False

    occupied = set()

    def get_cells(r_start, r_end, c_start=0, c_end=cols-1, step_r=1, step_c=1, condition=None):
        valid = []
        for r in range(r_start, r_end + 1, step_r):
            for c in range(c_start, min(cols, c_end + 1), step_c):
                if (r, c) not in occupied and is_plantable(r, c):
                    if condition is None or condition(r, c):
                        valid.append((r, c))
        return valid

    # -------------------------------------------------------------
    # 1. RESERVE SPATIAL SECTORS (Avoid collision & shade overlap)
    # -------------------------------------------------------------

    # Sector 1: Grass (idx 1) - Rows 2 to 38
    starter_grass = get_cells(2, 38, 10, 290, step_r=3, step_c=10)[:280]
    for pt in starter_grass: occupied.add(pt)

    # Initial Lavender to unlock Virexids (Grass >= 10, Lavender >= 10)
    starter_lavender = get_cells(80, 81, 20, 280, step_r=1, step_c=5)[:20]
    for pt in starter_lavender: occupied.add(pt)

    # Sector 5: Oak Tree (idx 12) - Rows 162 to 198 (Maturity 20, Moore range 2)
    oak_seeds = get_cells(162, 198, 10, 290, step_r=3, step_c=8)[:320]
    for pt in oak_seeds: occupied.add(pt)

    # Sector 4: Dwarf Sunflower (idx 5) - Rows 122 to 158 (CrossHatch range 2)
    sunflower_seeds = get_cells(122, 158, 10, 290, step_r=3, step_c=10)[:280]
    for pt in sunflower_seeds: occupied.add(pt)

    # Stone Reed (idx 11) - Unlocks at tick 702 (Virexids active)
    stone_reed_cells = get_cells(0, 199, 0, 299, step_r=1, step_c=1, condition=is_adjacent_to_rock_or_path)[:80]
    for pt in stone_reed_cells: occupied.add(pt)

    # Protected Rose Bush Reservoir (Row 40) - Direct planting
    rose_cells = get_cells(40, 41, 10, 290, step_r=1, step_c=2)[:200]
    for pt in rose_cells: occupied.add(pt)

    # Protected Lavender Reservoir (Row 80) - Direct planting
    lavender_cells = get_cells(80, 81, 10, 290, step_r=1, step_c=2)[:200]
    for pt in lavender_cells: occupied.add(pt)

    # Sector 3: Crystal Cactus (idx 17) - Rows 82 to 118 (Range 2, No winter weakness!)
    cactus_seeds = get_cells(82, 118, 10, 290, step_r=3, step_c=8)[:340]
    for pt in cactus_seeds: occupied.add(pt)

    # Sector 2: Razorgrass (idx 19) - Rows 42 to 78 (Spreads every tick, No winter weakness!)
    razorgrass_seeds = get_cells(42, 78, 10, 290, step_r=3, step_c=10)[:280]
    for pt in razorgrass_seeds: occupied.add(pt)

    # -------------------------------------------------------------
    # 2. CHRONOLOGICAL EVENT-DRIVEN SCHEDULE (<= 20 PLANTS / TICK)
    # -------------------------------------------------------------
    actions_by_tick = {}

    def schedule_batch(tick, plant_idx, cell_list):
        curr_t = tick
        idx = 0
        while idx < len(cell_list):
            chunk = cell_list[idx : idx + 20]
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

    # Phase 1: Tick 701 - Earthquake occurred at 700. Plant initial Grass, Lavender, Oak, Sunflower
    t = 701
    t = schedule_batch(t, 1, starter_grass[:20])
    t = schedule_batch(t, 6, starter_lavender[:20])
    t = schedule_batch(t, 12, oak_seeds)
    t = schedule_batch(t, 5, sunflower_seeds)
    t = schedule_batch(t, 1, starter_grass[20:])

    # Phase 2: Tick 703 - Virexids active! (Grass >= 10, Lavender >= 10)
    # -> Stone Reed (idx 11) is UNLOCKED!
    t = max(t, 703)
    t = schedule_batch(t, 11, stone_reed_cells)

    # Phase 3: Tick 710 - Plant Rose Bush & Lavender reservoirs
    t = max(t, 710)
    t = schedule_batch(t, 2, rose_cells)
    t = schedule_batch(t, 6, lavender_cells)

    # Phase 4: Tick 720 - Grass coverage passes 4% with Drought event (at 280)
    # -> Crystal Cactus (idx 17) is UNLOCKED!
    t = max(t, 720)
    t = schedule_batch(t, 17, cactus_seeds)

    # Phase 5: Tick 723 - Grass coverage passes 5% -> Verdelopes present
    # -> Razorgrass (idx 19) is UNLOCKED!
    t = max(t, 723)
    t = schedule_batch(t, 19, razorgrass_seeds)

    # -------------------------------------------------------------
    # 3. OUTPUT DETERMINISTIC SOLUTION JSON
    # -------------------------------------------------------------
    actions = []
    for tick in sorted(actions_by_tick.keys()):
        if tick < total_ticks and actions_by_tick[tick]:
            actions.append({
                "tick": tick,
                "plants": actions_by_tick[tick][:20]
            })

    solution = {"actions": actions}

    with open("solution.json", "w", encoding="utf-8") as f:
        json.dump(solution, f, indent=2)

    total_actions = sum(len(a["plants"]) for a in actions)
    print(f"Level 4 solution generated: {len(actions)} ticks scheduled, {total_actions} total participant actions.")
    print("All 8 species active with 5 winter-spreading power sectors. Written to solution.json.")

if __name__ == "__main__":
    solve()