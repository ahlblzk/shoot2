#!/usr/bin/env python3
"""Open the emitter UWB_SCK pinch and reconnect the net."""
from __future__ import annotations

import sys

import pcbnew

sys.path.insert(0, r"D:\十环科技\十环科技\hardware\commercial\tools")
import pinch_uwb_sck as pinch
import route_dcmi_d3 as router

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"


def near(a, b, tol=0.02):
    return abs(a - b) <= tol


def move_endpoint(track, old, new):
    start, end = track.GetStart(), track.GetEnd()
    sx, sy = pcbnew.ToMM(start.x), pcbnew.ToMM(start.y)
    ex, ey = pcbnew.ToMM(end.x), pcbnew.ToMM(end.y)
    changed = False
    if near(sx, old[0]) and near(sy, old[1]):
        track.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(new[0]), pcbnew.FromMM(new[1])))
        changed = True
    if near(ex, old[0]) and near(ey, old[1]):
        track.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(new[0]), pcbnew.FromMM(new[1])))
        changed = True
    return changed


def main():
    board = pcbnew.LoadBoard(PCB)
    audio_old = (26.0049, 39.3481)
    audio_new = (26.0849, 39.3481)
    audio_top_old = (26.0049, 43.1649)
    audio_top_new = (26.0849, 43.1649)
    for item in board.GetTracks():
        if item.GetNetname() != "AUDIO_DAC":
            continue
        if item.Type() == pcbnew.PCB_VIA_T:
            p = item.GetPosition()
            if near(pcbnew.ToMM(p.x), audio_old[0]) and near(pcbnew.ToMM(p.y), audio_old[1]):
                item.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(audio_new[0]), pcbnew.FromMM(audio_new[1])))
                print("moved AUDIO_DAC via", audio_new)
            continue
        move_endpoint(item, audio_old, audio_new)
        move_endpoint(item, audio_top_old, audio_top_new)

    laser_moves = {
        (24.9355, 39.6975): (24.9155, 39.6975),
        (25.1943, 39.9563): (25.1743, 39.9563),
        (25.1943, 43.9156): (25.1743, 43.9156),
    }
    for item in board.GetTracks():
        if item.GetNetname() != "LASER_SRC" or item.Type() == pcbnew.PCB_VIA_T:
            continue
        for old, new in laser_moves.items():
            if move_endpoint(item, old, new):
                print("moved LASER_SRC", old, "->", new)

    pcbnew.SaveBoard(PCB, board)
    board = pcbnew.LoadBoard(PCB)
    obstacles = pinch.load_obstacles(board, {"UWB_SCK"})
    print("pinch after move")
    y = 39.50
    while y <= 39.801:
        row = []
        x = 25.30
        while x <= 25.701:
            row.append("." if pinch.clearance_at(obstacles, x, y)[0] >= 0.20 else "#")
            x += 0.05
        print(f"{y:.2f} {''.join(row)}")
        y += 0.05

    router.NET = "UWB_SCK"
    grid = router.build_grid(board)
    start = (pcbnew.B_Cu, grid.ix(23.40), grid.iy(27.40))
    goal = (pcbnew.B_Cu, grid.ix(25.596), grid.iy(39.79))
    grid.blocked[start[0]][start[2], start[1]] = False
    grid.blocked[goal[0]][goal[2], goal[1]] = False
    path, visited = router.astar(grid, [start], [goal])
    print("visited", visited, "found", path is not None)
    if path is None:
        raise SystemExit("UWB_SCK still open")
    waypoints = router.simplify(path, grid)
    waypoints[0] = (pcbnew.B_Cu, 23.40, 27.40)
    waypoints[-1] = (pcbnew.B_Cu, 25.596, 39.79)
    for wp in waypoints:
        print("B", f"{wp[1]:.2f}", f"{wp[2]:.2f}")
    router.add_route(board, waypoints)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print("saved")


if __name__ == "__main__":
    main()
