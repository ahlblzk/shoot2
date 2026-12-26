#!/usr/bin/env python3
"""Route receiver DCMI_D3 with a clearance-checked grid search."""
from __future__ import annotations

import heapq
import math
from pathlib import Path

import numpy as np
import pcbnew

PCB = Path(r"D:\十环科技\十环科技\hardware\commercial\receiver\receiver.kicad_pcb")
NET = "DCMI_D3"
GRID = 0.10
TRACK_W = 0.20
CLEAR = 0.20
VIA_D = 0.60
VIA_DRILL = 0.30
EDGE = 0.62
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def to_mm(v: int) -> float:
    return pcbnew.ToMM(v)


class Grid:
    def __init__(self, width: float, height: float):
        self.nx = int(math.ceil(width / GRID)) + 1
        self.ny = int(math.ceil(height / GRID)) + 1
        self.blocked = {
            pcbnew.F_Cu: np.zeros((self.ny, self.nx), dtype=bool),
            pcbnew.B_Cu: np.zeros((self.ny, self.nx), dtype=bool),
        }
        self.via_blocked = np.zeros((self.ny, self.nx), dtype=bool)

    def ix(self, x: float) -> int:
        return int(round(x / GRID))

    def iy(self, y: float) -> int:
        return int(round(y / GRID))

    def xy(self, ix: int, iy: int) -> tuple[float, float]:
        return ix * GRID, iy * GRID

    def _window(self, minx, miny, maxx, maxy):
        ix0 = max(0, self.ix(minx) - 1)
        ix1 = min(self.nx - 1, self.ix(maxx) + 1)
        iy0 = max(0, self.iy(miny) - 1)
        iy1 = min(self.ny - 1, self.iy(maxy) + 1)
        xs = np.arange(ix0, ix1 + 1) * GRID
        ys = np.arange(iy0, iy1 + 1) * GRID
        return ix0, iy0, xs, ys

    def stamp_circle(self, layer, x, y, radius, via=False):
        ix0, iy0, xs, ys = self._window(x - radius, y - radius, x + radius, y + radius)
        xx, yy = np.meshgrid(xs, ys)
        mask = (xx - x) ** 2 + (yy - y) ** 2 <= radius * radius
        target = self.via_blocked if via else self.blocked[layer]
        target[iy0 : iy0 + mask.shape[0], ix0 : ix0 + mask.shape[1]] |= mask

    def stamp_capsule(self, layer, x1, y1, x2, y2, radius, via=False):
        ix0, iy0, xs, ys = self._window(
            min(x1, x2) - radius, min(y1, y2) - radius, max(x1, x2) + radius, max(y1, y2) + radius
        )
        xx, yy = np.meshgrid(xs, ys)
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy
        if length2 == 0:
            dist = np.hypot(xx - x1, yy - y1)
        else:
            t = np.clip(((xx - x1) * dx + (yy - y1) * dy) / length2, 0.0, 1.0)
            dist = np.hypot(xx - (x1 + t * dx), yy - (y1 + t * dy))
        mask = dist <= radius
        target = self.via_blocked if via else self.blocked[layer]
        target[iy0 : iy0 + mask.shape[0], ix0 : ix0 + mask.shape[1]] |= mask

    def stamp_rect(self, layer, cx, cy, w, h, inflate, via=False):
        hw, hh = w / 2 + inflate, h / 2 + inflate
        ix0, iy0, xs, ys = self._window(cx - hw, cy - hh, cx + hw, cy + hh)
        xx, yy = np.meshgrid(xs, ys)
        mask = (np.abs(xx - cx) <= hw) & (np.abs(yy - cy) <= hh)
        target = self.via_blocked if via else self.blocked[layer]
        target[iy0 : iy0 + mask.shape[0], ix0 : ix0 + mask.shape[1]] |= mask

    def stamp_box(self, layer, x1, y1, x2, y2, inflate, via=False):
        self.stamp_rect(layer, (x1 + x2) / 2, (y1 + y2) / 2, abs(x2 - x1), abs(y2 - y1), inflate, via=via)


def stamp_pad(grid: Grid, pad, inflate_track, inflate_via):
    pos = pad.GetPosition()
    x, y = to_mm(pos.x), to_mm(pos.y)
    size = pad.GetSize()
    w, h = to_mm(size.x), to_mm(size.y)
    if abs(pad.GetOrientationDegrees()) % 180 == 90:
        w, h = h, w
    shape = pad.GetShape()
    circular = shape == pcbnew.PAD_SHAPE_CIRCLE and abs(w - h) < 0.01
    layers = []
    if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or pad.IsOnLayer(pcbnew.F_Cu):
        layers.append(pcbnew.F_Cu)
    if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or pad.IsOnLayer(pcbnew.B_Cu):
        layers.append(pcbnew.B_Cu)
    for layer in layers:
        if circular:
            grid.stamp_circle(layer, x, y, w / 2 + inflate_track)
        else:
            grid.stamp_rect(layer, x, y, w, h, inflate_track)
    if circular:
        grid.stamp_circle(None, x, y, w / 2 + inflate_via, via=True)
    else:
        grid.stamp_rect(None, x, y, w, h, inflate_via, via=True)


def build_grid(board) -> Grid:
    box = board.GetBoardEdgesBoundingBox()
    width, height = to_mm(box.GetWidth()), to_mm(box.GetHeight())
    grid = Grid(width, height)
    track_inflate = CLEAR + TRACK_W / 2
    via_inflate = CLEAR + VIA_D / 2

    xs = np.arange(grid.nx) * GRID
    ys = np.arange(grid.ny) * GRID
    xx, yy = np.meshgrid(xs, ys)
    edge = (xx < EDGE) | (yy < EDGE) | (xx > width - EDGE) | (yy > height - EDGE)
    grid.blocked[pcbnew.F_Cu] |= edge
    grid.blocked[pcbnew.B_Cu] |= edge
    grid.via_blocked |= edge

    for fp in board.GetFootprints():
        for zone in fp.Zones():
            if not zone.GetIsRuleArea():
                continue
            outline = zone.Outline()
            chain = outline.COutline(0)
            xs_k = [to_mm(chain.CPoint(j).x) for j in range(chain.PointCount())]
            ys_k = [to_mm(chain.CPoint(j).y) for j in range(chain.PointCount())]
            for layer in LAYERS:
                grid.stamp_box(layer, min(xs_k), min(ys_k), max(xs_k), max(ys_k), track_inflate)
            grid.stamp_box(None, min(xs_k), min(ys_k), max(xs_k), max(ys_k), via_inflate, via=True)
        for pad in fp.Pads():
            if pad.GetNetname() == NET:
                continue
            stamp_pad(grid, pad, track_inflate, via_inflate)

    for item in board.GetTracks():
        if item.GetNetname() == NET:
            continue
        if item.Type() == pcbnew.PCB_VIA_T:
            p = item.GetPosition()
            x, y = to_mm(p.x), to_mm(p.y)
            r = to_mm(item.GetWidth(pcbnew.F_Cu)) / 2
            for layer in LAYERS:
                grid.stamp_circle(layer, x, y, r + track_inflate)
            grid.stamp_circle(None, x, y, r + via_inflate, via=True)
        else:
            s, e = item.GetStart(), item.GetEnd()
            layer = item.GetLayer()
            if layer not in LAYERS:
                continue
            grid.stamp_capsule(
                layer,
                to_mm(s.x),
                to_mm(s.y),
                to_mm(e.x),
                to_mm(e.y),
                to_mm(item.GetWidth()) / 2 + track_inflate,
            )
            grid.stamp_capsule(
                None,
                to_mm(s.x),
                to_mm(s.y),
                to_mm(e.x),
                to_mm(e.y),
                to_mm(item.GetWidth()) / 2 + via_inflate,
                via=True,
            )
    return grid


def cells_on_pad(grid: Grid, pad, layer):
    pos = pad.GetPosition()
    x, y = to_mm(pos.x), to_mm(pos.y)
    size = pad.GetSize()
    w, h = to_mm(size.x), to_mm(size.y)
    if abs(pad.GetOrientationDegrees()) % 180 == 90:
        w, h = h, w
    cells = []
    ix0 = max(0, grid.ix(x - w / 2))
    ix1 = min(grid.nx - 1, grid.ix(x + w / 2))
    iy0 = max(0, grid.iy(y - h / 2))
    iy1 = min(grid.ny - 1, grid.iy(y + h / 2))
    for iy in range(iy0, iy1 + 1):
        for ix in range(ix0, ix1 + 1):
            cx, cy = grid.xy(ix, iy)
            if abs(cx - x) <= w / 2 + 0.01 and abs(cy - y) <= h / 2 + 0.01:
                cells.append((layer, ix, iy))
    if not cells:
        cells.append((layer, grid.ix(x), grid.iy(y)))
    return cells


def astar(grid: Grid, starts, goals):
    goal_set = set(goals)
    open_heap = []
    came = {}
    gscore = {}
    for state in starts:
        gscore[state] = 0.0
        heapq.heappush(open_heap, (0.0, state))
        came[state] = None
    steps = (
        (1, 0, 1.0),
        (-1, 0, 1.0),
        (0, 1, 1.0),
        (0, -1, 1.0),
        (1, 1, math.sqrt(2)),
        (1, -1, math.sqrt(2)),
        (-1, 1, math.sqrt(2)),
        (-1, -1, math.sqrt(2)),
    )
    goal_xy = [(gx, gy) for _, gx, gy in goals]
    visited = 0
    while open_heap:
        _, state = heapq.heappop(open_heap)
        visited += 1
        if visited % 50000 == 0:
            print("visited", visited, flush=True)
        if state in goal_set:
            path = [state]
            while came[path[-1]] is not None:
                path.append(came[path[-1]])
            path.reverse()
            return path, visited
        layer, ix, iy = state
        for dx, dy, cost in steps:
            nx, ny = ix + dx, iy + dy
            if not (0 <= nx < grid.nx and 0 <= ny < grid.ny):
                continue
            if grid.blocked[layer][ny, nx]:
                continue
            nxt = (layer, nx, ny)
            ng = gscore[state] + cost
            if ng < gscore.get(nxt, 1e18):
                gscore[nxt] = ng
                came[nxt] = state
                hx = min(abs(nx - gx) + abs(ny - gy) for gx, gy in goal_xy)
                heapq.heappush(open_heap, (ng + hx, nxt))
        other = pcbnew.B_Cu if layer == pcbnew.F_Cu else pcbnew.F_Cu
        if not grid.via_blocked[iy, ix] and not grid.blocked[other][iy, ix]:
            nxt = (other, ix, iy)
            ng = gscore[state] + 8.0
            if ng < gscore.get(nxt, 1e18):
                gscore[nxt] = ng
                came[nxt] = state
                hx = min(abs(ix - gx) + abs(iy - gy) for gx, gy in goal_xy)
                heapq.heappush(open_heap, (ng + hx, nxt))
    return None, visited


def simplify(path, grid: Grid):
    pts = [(layer, *grid.xy(ix, iy)) for layer, ix, iy in path]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        prev, cur, nxt = out[-1], pts[i], pts[i + 1]
        if prev[0] != cur[0] or cur[0] != nxt[0]:
            out.append(cur)
            continue
        v1 = (cur[1] - prev[1], cur[2] - prev[2])
        v2 = (nxt[1] - cur[1], nxt[2] - cur[2])
        if abs(v1[0] * v2[1] - v1[1] * v2[0]) > 1e-9 or v1[0] * v2[0] + v1[1] * v2[1] < 0:
            out.append(cur)
    out.append(pts[-1])
    return out


def add_route(board, waypoints):
    net = board.FindNet(NET)
    for a, b in zip(waypoints, waypoints[1:]):
        if a[0] != b[0]:
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pcbnew.VECTOR2I(mm(a[1]), mm(a[2])))
            via.SetWidth(mm(VIA_D))
            via.SetDrill(mm(VIA_DRILL))
            via.SetNet(net)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            board.Add(via)
            continue
        if abs(a[1] - b[1]) < 1e-9 and abs(a[2] - b[2]) < 1e-9:
            continue
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(pcbnew.VECTOR2I(mm(a[1]), mm(a[2])))
        track.SetEnd(pcbnew.VECTOR2I(mm(b[1]), mm(b[2])))
        track.SetWidth(mm(TRACK_W))
        track.SetLayer(a[0])
        track.SetNet(net)
        board.Add(track)


def main():
    board = pcbnew.LoadBoard(str(PCB))
    u1 = next(fp for fp in board.GetFootprints() if fp.GetReference() == "U1")
    j3 = next(fp for fp in board.GetFootprints() if fp.GetReference() == "J3")
    pad_u = next(p for p in u1.Pads() if p.GetNumber() == "66")
    pad_j = next(p for p in j3.Pads() if p.GetNumber() == "13")
    print("building grid", flush=True)
    grid = build_grid(board)
    starts = cells_on_pad(grid, pad_u, pcbnew.F_Cu)
    goals = cells_on_pad(grid, pad_j, pcbnew.F_Cu) + cells_on_pad(grid, pad_j, pcbnew.B_Cu)
    for layer, ix, iy in starts + goals:
        grid.blocked[layer][iy, ix] = False
    print(
        "free F",
        int((~grid.blocked[pcbnew.F_Cu]).sum()),
        "free B",
        int((~grid.blocked[pcbnew.B_Cu]).sum()),
        "starts",
        len(starts),
        "goals",
        len(goals),
        flush=True,
    )
    path, visited = astar(grid, starts, goals)
    print("visited", visited, "found", path is not None, flush=True)
    if path is None:
        raise SystemExit("no DCMI_D3 path")
    waypoints = simplify(path, grid)
    waypoints[0] = (pcbnew.F_Cu, to_mm(pad_u.GetPosition().x), to_mm(pad_u.GetPosition().y))
    end_layer = waypoints[-1][0]
    waypoints[-1] = (end_layer, to_mm(pad_j.GetPosition().x), to_mm(pad_j.GetPosition().y))
    print("waypoints", len(waypoints), flush=True)
    for wp in waypoints:
        print(("F" if wp[0] == pcbnew.F_Cu else "B"), f"{wp[1]:.2f}", f"{wp[2]:.2f}")
    add_route(board, waypoints)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(PCB), board)
    print("saved", flush=True)


if __name__ == "__main__":
    main()
