#!/usr/bin/env python3
"""Connect remaining emitter ratsnest edges without disturbing clean copper."""
from __future__ import annotations

import heapq
import math
import sys

import pcbnew

STEP = 0.20
CLEAR = 0.28
HALF = 0.10
EDGE = 0.70


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def main() -> None:
    pcb = sys.argv[1]
    board = pcbnew.LoadBoard(pcb)
    box = board.GetBoardEdgesBoundingBox()
    left = pcbnew.ToMM(box.GetLeft())
    top = pcbnew.ToMM(box.GetTop())
    right = pcbnew.ToMM(box.GetRight())
    bottom = pcbnew.ToMM(box.GetBottom())
    nx = int((right - left) / STEP) + 2
    ny = int((bottom - top) / STEP) + 2

    def cell(x, y):
        return int(round((x - left) / STEP)), int(round((y - top) / STEP))

    def point(i, j):
        return left + i * STEP, top + j * STEP

    blocked = [[set(), set()] for _ in range(2)]
    own = [[dict(), dict()] for _ in range(2)]

    def mark(layer, x, y, radius, net, solid=False):
        i0 = max(0, int((x - radius - left) / STEP) - 1)
        i1 = min(nx - 1, int((x + radius - left) / STEP) + 1)
        j0 = max(0, int((y - radius - top) / STEP) - 1)
        j1 = min(ny - 1, int((y + radius - top) / STEP) + 1)
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                px, py = point(i, j)
                if (px - x) ** 2 + (py - y) ** 2 <= radius * radius:
                    prev = own[layer][0].get((i, j))
                    if solid or (prev is not None and prev != net):
                        blocked[layer][0].add((i, j))
                    own[layer][0][(i, j)] = net if prev in (None, net) else "*"

    def mark_seg(layer, x1, y1, x2, y2, radius, net):
        length = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(length / (STEP * 0.4)))
        for k in range(steps + 1):
            t = k / steps
            mark(layer, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, radius, net)

    for i in range(nx):
        for j in range(ny):
            x, y = point(i, j)
            if x < left + EDGE or y < top + EDGE or x > right - EDGE or y > bottom - EDGE:
                blocked[0][0].add((i, j))
                blocked[1][0].add((i, j))

    for fp in board.GetFootprints():
        for pad in fp.Pads():
            net = pad.GetNetname() or "*"
            b = pad.GetBoundingBox()
            cx = pcbnew.ToMM((b.GetLeft() + b.GetRight()) / 2)
            cy = pcbnew.ToMM((b.GetTop() + b.GetBottom()) / 2)
            rad = max(pcbnew.ToMM(b.GetWidth()), pcbnew.ToMM(b.GetHeight())) / 2 + CLEAR + HALF
            layers = (0, 1) if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else ((0,) if fp.GetLayer() == pcbnew.F_Cu else (1,))
            for layer in layers:
                mark(layer, cx, cy, rad, net)
        for zone in fp.Zones():
            if zone.GetIsRuleArea():
                b = zone.GetBoundingBox()
                for layer in (0, 1):
                    for i in range(*sorted((cell(pcbnew.ToMM(b.GetLeft()), 0)[0], cell(pcbnew.ToMM(b.GetRight()), 0)[0]))):
                        for j in range(cell(0, pcbnew.ToMM(b.GetTop()))[1], cell(0, pcbnew.ToMM(b.GetBottom()))[1] + 1):
                            blocked[layer][0].add((i, j))

    for item in board.GetTracks():
        net = item.GetNetname()
        if item.GetClass() == "PCB_VIA":
            p = item.GetPosition()
            for layer in (0, 1):
                mark(layer, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), 0.30 + CLEAR + HALF, net)
        else:
            layer = 0 if item.GetLayer() == pcbnew.F_Cu else 1
            s, e = item.GetStart(), item.GetEnd()
            mark_seg(layer, pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y),
                     pcbnew.ToMM(item.GetWidth()) / 2 + CLEAR + HALF, net)

    def free(layer, i, j, net):
        if not (0 <= i < nx and 0 <= j < ny):
            return False
        if (i, j) in blocked[layer][0] and own[layer][0].get((i, j)) != net:
            return False
        owner = own[layer][0].get((i, j))
        return owner in (None, net)

    def nearest(net, x, y):
        best = None
        for layer in (0, 1):
            for (i, j), owner in own[layer][0].items():
                if owner != net:
                    continue
                px, py = point(i, j)
                d = (px - x) ** 2 + (py - y) ** 2
                if best is None or d < best[0]:
                    best = (d, layer, i, j)
        return None if best is None else best[1:]

    def route(net, start, goal):
        heap = [(0, start)]
        prev = {}
        best = {start: 0}
        while heap:
            cost, state = heapq.heappop(heap)
            if cost != best.get(state):
                continue
            if state == goal:
                path = [state]
                while state in prev:
                    state = prev[state]
                    path.append(state)
                path.reverse()
                return path
            layer, i, j = state
            cand = []
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ni, nj = i + di, j + dj
                if free(layer, ni, nj, net) or (ni, nj) == (goal[1], goal[2]):
                    cand.append((layer, ni, nj, 1))
            if free(1 - layer, i, j, net):
                cand.append((1 - layer, i, j, 6))
            for nl, ni, nj, step in cand:
                nxt = (nl, ni, nj)
                ncost = cost + step
                if ncost < best.get(nxt, 1e18):
                    best[nxt] = ncost
                    prev[nxt] = state
                    heapq.heappush(heap, (ncost, nxt))
        return None

    conn = board.GetConnectivity()
    conn.RecalculateRatsnest()
    opens = []
    # Use DRC-like endpoints from the current unconnected report if present.
    report = pcb.replace(".kicad_pcb", ".drc-error.txt")
    text = open(report, encoding="utf-8", errors="replace").read().split("** Found", 2)
    section = text[-1] if len(text) > 1 else ""
    lines = open(report, encoding="utf-8", errors="replace").read().splitlines()
    pending = None
    for line in lines:
        if "unconnected_items" in line:
            pending = []
        elif pending is not None and "@(" in line:
            nums = line.split("@(")[1].split(")")[0].replace(" mm", "").split(",")
            pending.append((float(nums[0]), float(nums[1]), line))
            if len(pending) == 2:
                opens.append(pending)
                pending = None

    print("opens", len(opens))
    for (x1, y1, l1), (x2, y2, l2) in opens:
        net = None
        for token in (l1, l2):
            if "[" in token:
                net = token.split("[")[1].split("]")[0]
                break
        if not net:
            print("no net", l1)
            continue
        start = nearest(net, x1, y1)
        goal = nearest(net, x2, y2)
        if not start or not goal:
            print("no copper", net)
            continue
        path = route(net, start, goal)
        if not path:
            print("failed", net, start, goal)
            continue
        netinfo = board.FindNet(net)
        for a, b in zip(path, path[1:]):
            if a[0] != b[0]:
                via = pcbnew.PCB_VIA(board)
                via.SetPosition(pcbnew.VECTOR2I(mm(point(a[1], a[2])[0]), mm(point(a[1], a[2])[1])))
                via.SetWidth(mm(0.60))
                via.SetDrill(mm(0.30))
                via.SetViaType(pcbnew.VIATYPE_THROUGH)
                via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                via.SetNet(netinfo)
                board.Add(via)
                for layer in (0, 1):
                    mark(layer, point(a[1], a[2])[0], point(a[1], a[2])[1], 0.30 + CLEAR + HALF, net)
            else:
                x_a, y_a = point(a[1], a[2])
                x_b, y_b = point(b[1], b[2])
                track = pcbnew.PCB_TRACK(board)
                track.SetStart(pcbnew.VECTOR2I(mm(x_a), mm(y_a)))
                track.SetEnd(pcbnew.VECTOR2I(mm(x_b), mm(y_b)))
                track.SetWidth(mm(0.20))
                track.SetLayer(pcbnew.F_Cu if a[0] == 0 else pcbnew.B_Cu)
                track.SetNet(netinfo)
                board.Add(track)
                mark_seg(a[0], x_a, y_a, x_b, y_b, HALF + CLEAR + HALF, net)
        print("routed", net, len(path))

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(pcb, board)


if __name__ == "__main__":
    main()
