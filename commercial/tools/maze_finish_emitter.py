#!/usr/bin/env python3
"""Finish the remaining emitter opens with a clearance-aware maze router."""
from __future__ import annotations

import heapq
import math

import pcbnew

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
STEP = 0.25
CLEAR = 0.22
HALF = 0.10
EDGE = 0.62
W = 96.0
H = 34.0


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def cells():
    nx = int(W / STEP) + 1
    ny = int(H / STEP) + 1
    return nx, ny


NX, NY = cells()


def ix(x: float) -> int:
    return max(0, min(NX - 1, int(round(x / STEP))))


def iy(y: float) -> int:
    return max(0, min(NY - 1, int(round(y / STEP))))


def edge_blocked(x: float, y: float) -> bool:
    if x < EDGE or y < EDGE or x > W - EDGE or y > H - EDGE:
        return True
    for cx, cy in ((1.5, 1.5), (94.5, 1.5), (1.5, 32.5), (94.5, 32.5)):
        if abs(x - cx) <= 1.7 and abs(y - cy) <= 1.7:
            if math.hypot(x - cx, y - cy) < 1.5 + EDGE:
                return True
    return False


class Grid:
    def __init__(self):
        self.block = [[[False] * NY for _ in range(NX)] for _ in range(2)]
        self.owner = [[[None] * NY for _ in range(NX)] for _ in range(2)]

    def mark_disk(self, layer, x, y, radius, net):
        r = radius
        x0, x1 = ix(x - r), ix(x + r)
        y0, y1 = iy(y - r), iy(y + r)
        for i in range(x0, x1 + 1):
            for j in range(y0, y1 + 1):
                px, py = i * STEP, j * STEP
                if (px - x) ** 2 + (py - y) ** 2 <= r * r:
                    self._mark(layer, i, j, net)

    def mark_rect(self, layer, x1, y1, x2, y2, radius, net):
        xa, xb = min(x1, x2) - radius, max(x1, x2) + radius
        ya, yb = min(y1, y2) - radius, max(y1, y2) + radius
        for i in range(ix(xa), ix(xb) + 1):
            for j in range(iy(ya), iy(yb) + 1):
                self._mark(layer, i, j, net)

    def mark_seg(self, layer, x1, y1, x2, y2, radius, net):
        length = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(length / (STEP * 0.5)))
        for k in range(steps + 1):
            t = k / steps
            self.mark_disk(layer, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, radius, net)

    def _mark(self, layer, i, j, net):
        if not (0 <= i < NX and 0 <= j < NY):
            return
        current = self.owner[layer][i][j]
        if current is None:
            self.owner[layer][i][j] = net
        elif current != net:
            self.block[layer][i][j] = True
            self.owner[layer][i][j] = "*"


def layer_index(layer_id: int) -> int | None:
    if layer_id == pcbnew.F_Cu:
        return 0
    if layer_id == pcbnew.B_Cu:
        return 1
    return None


def build(board) -> Grid:
    grid = Grid()
    for i in range(NX):
        for j in range(NY):
            if edge_blocked(i * STEP, j * STEP):
                grid.block[0][i][j] = True
                grid.block[1][i][j] = True
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            net = pad.GetNetname() or f"pad:{fp.GetReference()}:{pad.GetNumber()}"
            box = pad.GetBoundingBox()
            x1, y1 = pcbnew.ToMM(box.GetLeft()), pcbnew.ToMM(box.GetTop())
            x2, y2 = pcbnew.ToMM(box.GetRight()), pcbnew.ToMM(box.GetBottom())
            layers = [0, 1] if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else [layer_index(fp.GetLayer())]
            for layer in layers:
                if layer is None:
                    continue
                grid.mark_rect(layer, x1, y1, x2, y2, CLEAR + HALF, net)
        for zone in fp.Zones():
            if not zone.GetIsRuleArea():
                continue
            box = zone.GetBoundingBox()
            for layer in (0, 1):
                grid.mark_rect(
                    layer,
                    pcbnew.ToMM(box.GetLeft()),
                    pcbnew.ToMM(box.GetTop()),
                    pcbnew.ToMM(box.GetRight()),
                    pcbnew.ToMM(box.GetBottom()),
                    0.05,
                    "keepout",
                )
                for i in range(ix(pcbnew.ToMM(box.GetLeft())), ix(pcbnew.ToMM(box.GetRight())) + 1):
                    for j in range(iy(pcbnew.ToMM(box.GetTop())), iy(pcbnew.ToMM(box.GetBottom())) + 1):
                        grid.block[layer][i][j] = True
    for item in board.GetTracks():
        net = item.GetNetname()
        if item.GetClass() == "PCB_VIA":
            p = item.GetPosition()
            for layer in (0, 1):
                grid.mark_disk(layer, pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), 0.30 + CLEAR + HALF, net)
        else:
            layer = layer_index(item.GetLayer())
            if layer is None:
                continue
            s, e = item.GetStart(), item.GetEnd()
            grid.mark_seg(
                layer,
                pcbnew.ToMM(s.x),
                pcbnew.ToMM(s.y),
                pcbnew.ToMM(e.x),
                pcbnew.ToMM(e.y),
                pcbnew.ToMM(item.GetWidth()) / 2 + CLEAR + HALF,
                net,
            )
    return grid


def walkable(grid: Grid, layer: int, i: int, j: int, net: str) -> bool:
    if grid.block[layer][i][j]:
        owner = grid.owner[layer][i][j]
        return owner == net
    owner = grid.owner[layer][i][j]
    return owner in (None, net)


def targets(grid: Grid, net: str):
    found = set()
    for layer in (0, 1):
        for i in range(NX):
            for j in range(NY):
                if grid.owner[layer][i][j] == net and not grid.block[layer][i][j]:
                    found.add((layer, i, j))
    return found


def astar(grid: Grid, net: str, starts: set, goals: set):
    if not starts or not goals:
        return None
    goal_set = goals
    heap = []
    prev = {}
    best = {}
    for state in starts:
        heapq.heappush(heap, (0, state))
        best[state] = 0
    while heap:
        cost, state = heapq.heappop(heap)
        if cost != best.get(state):
            continue
        if state in goal_set and state not in starts:
            path = [state]
            while state in prev:
                state = prev[state]
                path.append(state)
            path.reverse()
            return path
        layer, i, j = state
        neighbors = []
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ni, nj = i + di, j + dj
            if 0 <= ni < NX and 0 <= nj < NY and walkable(grid, layer, ni, nj, net):
                neighbors.append((layer, ni, nj, 1))
        other = 1 - layer
        if walkable(grid, other, i, j, net):
            neighbors.append((other, i, j, 8))
        for nl, ni, nj, step in neighbors:
            nxt = (nl, ni, nj)
            ncost = cost + step
            if ncost < best.get(nxt, 1e18):
                best[nxt] = ncost
                prev[nxt] = state
                heapq.heappush(heap, (ncost, nxt))
    return None


def components(points: set):
    left = set(points)
    groups = []
    while left:
        start = left.pop()
        stack = [start]
        group = {start}
        while stack:
            layer, i, j = stack.pop()
            for nl, ni, nj in (
                (layer, i + 1, j),
                (layer, i - 1, j),
                (layer, i, j + 1),
                (layer, i, j - 1),
                (1 - layer, i, j),
            ):
                item = (nl, ni, nj)
                if item in left:
                    left.remove(item)
                    group.add(item)
                    stack.append(item)
        groups.append(group)
    return groups


def add_path(board, net, path):
    netinfo = board.FindNet(net)
    for a, b in zip(path, path[1:]):
        if a[0] != b[0]:
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pcbnew.VECTOR2I(mm(a[1] * STEP), mm(a[2] * STEP)))
            via.SetWidth(mm(0.60))
            via.SetDrill(mm(0.30))
            via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetNet(netinfo)
            board.Add(via)
        elif a[1] != b[1] or a[2] != b[2]:
            track = pcbnew.PCB_TRACK(board)
            track.SetStart(pcbnew.VECTOR2I(mm(a[1] * STEP), mm(a[2] * STEP)))
            track.SetEnd(pcbnew.VECTOR2I(mm(b[1] * STEP), mm(b[2] * STEP)))
            track.SetWidth(mm(0.20))
            track.SetLayer(pcbnew.F_Cu if a[0] == 0 else pcbnew.B_Cu)
            track.SetNet(netinfo)
            board.Add(track)


def paint_path(grid: Grid, net: str, path):
    for layer, i, j in path:
        grid.owner[layer][i][j] = net
        grid.mark_disk(layer, i * STEP, j * STEP, CLEAR + HALF, net)
    for a, b in zip(path, path[1:]):
        if a[0] != b[0]:
            for layer in (0, 1):
                grid.mark_disk(layer, a[1] * STEP, a[2] * STEP, 0.30 + CLEAR + HALF, net)


def main():
    board = pcbnew.LoadBoard(PCB)
    nets = [
        "GND",
        "TRIG_HALL",
        "LASER_EN",
        "OSC_OUT",
        "USB_CC2",
        "UWB_CS",
        "UWB_MOSI",
        "UWB_MISO",
        "UWB_IRQ",
        "PACK_F",
        "VBAT",
        "AUDIO_VREF",
        "AUDIO_SHDN",
        "LASER_PG",
        "BAT_SENSE",
        "LASER_SAFE",
        "LED_STAT",
    ]
    grid = build(board)
    for net in nets:
        points = targets(grid, net)
        groups = components(points)
        print(net, "islands", len(groups), "cells", len(points))
        guard = 0
        while len(groups) > 1 and guard < 8:
            guard += 1
            groups.sort(key=len, reverse=True)
            main_group = groups[0]
            routed = False
            for other in groups[1:]:
                path = astar(grid, net, other, main_group)
                if path:
                    add_path(board, net, path)
                    paint_path(grid, net, path)
                    print("  routed", net, "steps", len(path))
                    routed = True
                    break
            if not routed:
                print("  failed", net)
                break
            points = targets(grid, net)
            groups = components(points)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print("saved")


if __name__ == "__main__":
    main()
