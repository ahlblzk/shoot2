#!/usr/bin/env python3
"""Measure the emitter UWB_SCK pinch and search a legal bridge."""
from __future__ import annotations

import math

import pcbnew

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"


def dist_point_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy
    if length2 == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def load_obstacles(board, ignore_nets):
    obstacles = []
    for item in board.GetTracks():
        if item.GetNetname() in ignore_nets:
            continue
        if item.Type() == pcbnew.PCB_VIA_T:
            p = item.GetPosition()
            x, y = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            if 20 <= x <= 32 and 34 <= y <= 46:
                obstacles.append(("via", item.GetNetname(), x, y, pcbnew.ToMM(item.GetWidth(pcbnew.F_Cu)) / 2))
        elif item.GetLayer() == pcbnew.B_Cu:
            s, e = item.GetStart(), item.GetEnd()
            x1, y1, x2, y2 = pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y)
            if max(x1, x2) < 20 or min(x1, x2) > 32 or max(y1, y2) < 34 or min(y1, y2) > 46:
                continue
            obstacles.append(("trk", item.GetNetname(), x1, y1, x2, y2, pcbnew.ToMM(item.GetWidth()) / 2))
    return obstacles


def clearance_at(obstacles, x, y, half=0.10):
    best = (9.0, "")
    for ob in obstacles:
        if ob[0] == "via":
            dist = math.hypot(x - ob[2], y - ob[3]) - ob[4] - half
        else:
            dist = dist_point_seg(x, y, ob[2], ob[3], ob[4], ob[5]) - ob[6] - half
        if dist < best[0]:
            best = (dist, ob[1])
    return best


def path_clearance(obstacles, pts):
    worst = (9.0, "", None)
    for a, b in zip(pts, pts[1:]):
        steps = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.02))
        for i in range(steps + 1):
            t = i / steps
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            dist, name = clearance_at(obstacles, x, y)
            if dist < worst[0]:
                worst = (dist, name, (round(x, 3), round(y, 3)))
    return worst


def main():
    board = pcbnew.LoadBoard(PCB)
    obstacles = load_obstacles(board, {"UWB_SCK"})
    print("obstacles", len(obstacles), flush=True)
    print("legal pinch", flush=True)
    y = 38.80
    while y <= 40.201:
        row = []
        x = 25.00
        while x <= 26.201:
            row.append("." if clearance_at(obstacles, x, y)[0] >= 0.20 else "#")
            x += 0.05
        print(f"{y:.2f} {''.join(row)}", flush=True)
        y += 0.05

    starts = [(25.40, 39.50), (25.40, 39.20), (25.60, 38.90), (25.20, 39.10), (25.60, 38.70), (24.80, 38.80)]
    goals = [(25.596, 39.79), (25.596, 40.00), (25.596, 40.20), (25.596, 40.40)]
    best = None
    found = []
    for sx, sy in starts:
        for gx, gy in goals:
            paths = [[(sx, sy), (gx, gy)]]
            x = 25.20
            while x <= 25.801:
                y = 39.40
                while y <= 40.201:
                    paths.append([(sx, sy), (x, y), (gx, gy)])
                    y += 0.05
                x += 0.05
            for pts in paths:
                worst = path_clearance(obstacles, pts)
                if worst[0] >= 0.20:
                    found.append((worst[0], pts))
                if best is None or worst[0] > best[0]:
                    best = (worst, pts)
    print("best", best, flush=True)
    print("found", len(found), flush=True)
    for item in sorted(found, reverse=True)[:8]:
        print(item, flush=True)


if __name__ == "__main__":
    main()
