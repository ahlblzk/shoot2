#!/usr/bin/env python3
"""Route one open connection with the clearance-checked grid search."""
from __future__ import annotations

import sys

import pcbnew

import route_dcmi_d3 as r

board_path, net, sx, sy, slayer, gx, gy, glayer = sys.argv[1:9]
r.NET = net
r.PCB = board_path
board = pcbnew.LoadBoard(board_path)
grid = r.build_grid(board)
start = (pcbnew.F_Cu if slayer == "F" else pcbnew.B_Cu, grid.ix(float(sx)), grid.iy(float(sy)))
goal_layer = pcbnew.F_Cu if glayer == "F" else pcbnew.B_Cu
goals = [(goal_layer, grid.ix(float(gx)), grid.iy(float(gy)))]
if glayer == "B":
    goals.append((pcbnew.F_Cu, grid.ix(float(gx)), grid.iy(float(gy))))
def unblock_near(layer, x, y, radius=0.9):
    ix0, iy0 = grid.ix(x - radius), grid.iy(y - radius)
    ix1, iy1 = grid.ix(x + radius), grid.iy(y + radius)
    for iy in range(max(0, iy0), min(grid.ny, iy1 + 1)):
        for ix in range(max(0, ix0), min(grid.nx, ix1 + 1)):
            px, py = grid.xy(ix, iy)
            if (px - x) ** 2 + (py - y) ** 2 <= radius ** 2:
                grid.blocked[layer][iy, ix] = False

unblock_near(start[0], float(sx), float(sy), 0.45)
for layer, ix, iy in goals:
    unblock_near(layer, float(gx), float(gy), 0.45)
    grid.blocked[layer][iy, ix] = False
path, visited = r.astar(grid, [start], goals)
print("visited", visited, "found", path is not None)
if path is None:
    raise SystemExit("no path")
waypoints = r.simplify(path, grid)
waypoints[0] = (start[0], float(sx), float(sy))
waypoints[-1] = (waypoints[-1][0], float(gx), float(gy))
for wp in waypoints:
    print(("F" if wp[0] == pcbnew.F_Cu else "B"), f"{wp[1]:.2f}", f"{wp[2]:.2f}")
r.NET = net
r.add_route(board, waypoints)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(board_path, board)
print("saved")
