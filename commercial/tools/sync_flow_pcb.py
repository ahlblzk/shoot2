#!/usr/bin/env python3
"""Update emitter and receiver PCBs to the revised flow schematics and reroute changed nets."""
from __future__ import annotations

import heapq
import math
import re
from pathlib import Path

import numpy as np
import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")
FP_ROOT = Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")
GRID = 0.20
TRACK_W = 0.20
CLEAR = 0.20
VIA_D = 0.60
VIA_DRILL = 0.30
EDGE = 0.55
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)
POWER = {"GND", "+3V3", "+5V", "VBAT", "VBUS", "PACK+", "PACK-", "PACK_F"}


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def to_mm(v: int) -> float:
    return pcbnew.ToMM(v)


def parse_netlist(path: Path) -> dict[tuple[str, str], str]:
    text = path.read_text(encoding="utf-8")
    mapping: dict[tuple[str, str], str] = {}
    current = None
    ref = None
    in_nets = False
    for line in text.splitlines():
        if line.startswith("\t(nets"):
            in_nets = True
            continue
        if not in_nets:
            continue
        m = re.match(r'\t\t\t\(name "([^"]+)"\)', line)
        if m:
            current = m.group(1)
            ref = None
            continue
        m = re.search(r'\(ref "([^"]+)"\)', line)
        if m:
            ref = m.group(1)
            continue
        m = re.search(r'\(pin "([^"]+)"\)', line)
        if m and ref and current and not current.startswith("unconnected-"):
            mapping[(ref, m.group(1))] = current
    return mapping


_FP_CACHE = {}


def load_fp(fpid: str):
    if fpid not in _FP_CACHE:
        lib, name = fpid.split(":", 1)
        io = pcbnew.PCB_IO_KICAD_SEXPR()
        fp = io.FootprintLoad(str(FP_ROOT / f"{lib}.pretty"), name)
        if fp is None:
            raise SystemExit(f"missing footprint {fpid}")
        _FP_CACHE[fpid] = fp
        _FP_CACHE[fpid + "#io"] = io
    lib, name = fpid.split(":", 1)
    io = pcbnew.PCB_IO_KICAD_SEXPR()
    fp = io.FootprintLoad(str(FP_ROOT / f"{lib}.pretty"), name)
    _FP_CACHE[fpid + "#io" + str(len(_FP_CACHE))] = io
    return fp


def footprint(board, ref: str):
    return board.FindFootprintByReference(ref)


def replace_fp(board, ref: str, fpid: str, value: str, x: float, y: float, rot: float):
    old = footprint(board, ref)
    if old is not None:
        board.Delete(old)
    fp = load_fp(fpid)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    return fp


def ensure_net(board, name: str):
    net = board.FindNet(name)
    if net is None:
        net = pcbnew.NETINFO_ITEM(board, name)
        board.Add(net)
    return net


def apply_nets(board, mapping):
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            net_name = mapping.get((ref, pad.GetNumber()))
            if net_name:
                pad.SetNet(ensure_net(board, net_name))
            else:
                pad.SetNetCode(0)


def rip_nets(board, names: set[str]):
    for item in list(board.GetTracks()):
        if item.GetNetname() in names:
            board.Remove(item)


def delete_orphan_tracks(board):
    live = set()
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname():
                live.add(pad.GetNetname())
    for item in list(board.GetTracks()):
        if item.GetNetname() and item.GetNetname() not in live:
            board.Remove(item)


class Grid:
    def __init__(self, width: float, height: float):
        self.nx = int(math.ceil(width / GRID)) + 1
        self.ny = int(math.ceil(height / GRID)) + 1
        self.blocked = {layer: np.zeros((self.ny, self.nx), dtype=bool) for layer in LAYERS}
        self.via_blocked = np.zeros((self.ny, self.nx), dtype=bool)

    def ix(self, x):
        return int(round(x / GRID))

    def iy(self, y):
        return int(round(y / GRID))

    def xy(self, ix, iy):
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
        ix0, iy0, xs, ys = self._window(min(x1, x2) - radius, min(y1, y2) - radius, max(x1, x2) + radius, max(y1, y2) + radius)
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


def stamp_pad(grid, pad, inflate_track, inflate_via):
    pos = pad.GetPosition()
    x, y = to_mm(pos.x), to_mm(pos.y)
    size = pad.GetSize()
    w, h = to_mm(size.x), to_mm(size.y)
    if abs(pad.GetOrientationDegrees()) % 180 == 90:
        w, h = h, w
    circular = pad.GetShape() == pcbnew.PAD_SHAPE_CIRCLE and abs(w - h) < 0.01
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


def build_grid(board, net_name: str) -> Grid:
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
            chain = zone.Outline().COutline(0)
            xs_k = [to_mm(chain.CPoint(j).x) for j in range(chain.PointCount())]
            ys_k = [to_mm(chain.CPoint(j).y) for j in range(chain.PointCount())]
            for layer in LAYERS:
                grid.stamp_box(layer, min(xs_k), min(ys_k), max(xs_k), max(ys_k), track_inflate)
            grid.stamp_box(None, min(xs_k), min(ys_k), max(xs_k), max(ys_k), via_inflate, via=True)
        for pad in fp.Pads():
            if pad.GetNetname() == net_name:
                continue
            stamp_pad(grid, pad, track_inflate, via_inflate)
    for item in board.GetTracks():
        if item.GetNetname() == net_name:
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
            grid.stamp_capsule(layer, to_mm(s.x), to_mm(s.y), to_mm(e.x), to_mm(e.y), to_mm(item.GetWidth()) / 2 + track_inflate)
            grid.stamp_capsule(None, to_mm(s.x), to_mm(s.y), to_mm(e.x), to_mm(e.y), to_mm(item.GetWidth()) / 2 + via_inflate, via=True)
    return grid


def cells_on_pad(grid, pad):
    pos = pad.GetPosition()
    x, y = to_mm(pos.x), to_mm(pos.y)
    size = pad.GetSize()
    w, h = to_mm(size.x), to_mm(size.y)
    if abs(pad.GetOrientationDegrees()) % 180 == 90:
        w, h = h, w
    layers = []
    if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or pad.IsOnLayer(pcbnew.F_Cu):
        layers.append(pcbnew.F_Cu)
    if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH or pad.IsOnLayer(pcbnew.B_Cu):
        layers.append(pcbnew.B_Cu)
    cells = []
    ix0 = max(0, grid.ix(x - w / 2))
    ix1 = min(grid.nx - 1, grid.ix(x + w / 2))
    iy0 = max(0, grid.iy(y - h / 2))
    iy1 = min(grid.ny - 1, grid.iy(y + h / 2))
    for layer in layers:
        for iy in range(iy0, iy1 + 1):
            for ix in range(ix0, ix1 + 1):
                cx, cy = grid.xy(ix, iy)
                if abs(cx - x) <= w / 2 + 0.05 and abs(cy - y) <= h / 2 + 0.05:
                    cells.append((layer, ix, iy))
        if not any(c[0] == layer for c in cells):
            cells.append((layer, grid.ix(x), grid.iy(y)))
    return cells


def astar(grid, starts, goals):
    goal_set = set(goals)
    open_heap = []
    came = {}
    gscore = {}
    for state in starts:
        gscore[state] = 0.0
        heapq.heappush(open_heap, (0.0, state))
        came[state] = None
    steps = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414))
    goal_xy = [(gx, gy) for _, gx, gy in goals]
    while open_heap:
        _, state = heapq.heappop(open_heap)
        if state in goal_set:
            path = [state]
            while came[path[-1]] is not None:
                path.append(came[path[-1]])
            path.reverse()
            return path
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
    return None


def simplify(path, grid):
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


def add_route(board, net_name, waypoints):
    net = board.FindNet(net_name)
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


def pads_of(board, net_name):
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() == net_name:
                pads.append(pad)
    return pads


def route_net(board, net_name) -> bool:
    pads = pads_of(board, net_name)
    if len(pads) < 2:
        return True
    grid = build_grid(board, net_name)
    connected = [pads[0]]
    pending = pads[1:]
    while pending:
        grid = build_grid(board, net_name)
        starts = []
        for pad in connected:
            starts.extend(cells_on_pad(grid, pad))
        for item in board.GetTracks():
            if item.GetNetname() != net_name or item.Type() == pcbnew.PCB_VIA_T:
                continue
            for pt in (item.GetStart(), item.GetEnd()):
                starts.append((item.GetLayer(), grid.ix(to_mm(pt.x)), grid.iy(to_mm(pt.y))))
        best = None
        best_pad = None
        for pad in pending:
            goals = cells_on_pad(grid, pad)
            path = astar(grid, starts, goals)
            if path is None:
                continue
            if best is None or len(path) < len(best):
                best = path
                best_pad = pad
        if best is None:
            print(f"  FAIL {net_name} remaining {len(pending)}", flush=True)
            return False
        add_route(board, net_name, simplify(best, grid))
        connected.append(best_pad)
        pending.remove(best_pad)
    print(f"  routed {net_name} pads={len(pads)}", flush=True)
    return True


def stitch_power(board, refs: set[str]):
    for fp in board.GetFootprints():
        if fp.GetReference() not in refs:
            continue
        for pad in fp.Pads():
            net_name = pad.GetNetname()
            if net_name not in POWER:
                continue
            others = [p for p in pads_of(board, net_name) if not (p.GetParentFootprint().GetReference() == fp.GetReference() and p.GetNumber() == pad.GetNumber())]
            if not others:
                continue
            px, py = to_mm(pad.GetPosition().x), to_mm(pad.GetPosition().y)
            target = min(others, key=lambda p: (to_mm(p.GetPosition().x) - px) ** 2 + (to_mm(p.GetPosition().y) - py) ** 2)
            tx, ty = to_mm(target.GetPosition().x), to_mm(target.GetPosition().y)
            track = pcbnew.PCB_TRACK(board)
            track.SetStart(pad.GetPosition())
            track.SetEnd(target.GetPosition())
            track.SetWidth(mm(0.30 if net_name != "GND" else 0.25))
            track.SetLayer(pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) and not pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.F_Cu)
            track.SetNet(pad.GetNet())
            board.Add(track)
            print(f"  stitch {fp.GetReference()}.{pad.GetNumber()} {net_name} -> {target.GetParentFootprint().GetReference()}.{target.GetNumber()} dist={math.hypot(tx-px, ty-py):.1f}", flush=True)


def update_emitter(board):
    replace_fp(board, "C1", "Capacitor_SMD:CP_Elec_6.3x5.4", "100uF/16V", 8.2, 16.2, 0)
    replace_fp(board, "J6", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "LASER_650", 88.2, 6.2, 90)
    for ref in ("Q2", "R30"):
        fp = footprint(board, ref)
        if fp is not None:
            board.Remove(fp)
    replace_fp(board, "R7", "Resistor_SMD:R_0805_2012Metric", "10k", 9.2, 20.6, 90)
    replace_fp(board, "C3", "Capacitor_SMD:C_0805_2012Metric", "100nF", 9.2, 23.4, 90)
    footprint(board, "L3").SetValue("3.3uH")
    footprint(board, "F1").SetValue("3A/12V")
    footprint(board, "R31").SetValue("100R")
    footprint(board, "R32").SetValue("10k")


def update_receiver(board):
    replace_fp(board, "J3", "Connector_PinHeader_2.54mm:PinHeader_2x11_P2.54mm_Vertical", "CAM_MT9V022", 7.2, 28.0, 0)
    replace_fp(board, "D2", "LED_SMD:LED_0805_2012Metric", "PD_ID", 16.5, 28.0, 0)
    replace_fp(board, "U8", "Package_TO_SOT_SMD:SOT-23-5", "TLV9061", 16.5, 33.5, 0)
    replace_fp(board, "R40", "Resistor_SMD:R_0805_2012Metric", "10k", 20.5, 33.5, 90)
    replace_fp(board, "R41", "Resistor_SMD:R_0805_2012Metric", "10k", 13.2, 36.5, 0)
    replace_fp(board, "R42", "Resistor_SMD:R_0805_2012Metric", "10k", 16.8, 36.5, 0)
    replace_fp(board, "C40", "Capacitor_SMD:C_0805_2012Metric", "100nF", 20.5, 36.5, 90)
    footprint(board, "L3").SetValue("3.3uH")


def sync(name: str, updater, reroute: set[str], new_refs: set[str]):
    pcb = ROOT / name / f"{name}.kicad_pcb"
    net = ROOT / name / f"{name}.net"
    board = pcbnew.LoadBoard(str(pcb))
    updater(board)
    apply_nets(board, parse_netlist(net))
    rip_nets(board, reroute)
    delete_orphan_tracks(board)
    stitch_power(board, new_refs)
    failed = []
    for net_name in sorted(reroute):
        if not route_net(board, net_name):
            failed.append(net_name)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(str(pcb), board)
    print(name, "failed", failed or "none")
    return failed


def main():
    emitter_nets = {
        "PACK_NTC",
        "UWB_RST",
        "LASER_PWM",
        "LASER_EN",
        "LASER_GND",
        "LASER_SAFE",
        "SAFE_G",
        "LASER_ISENSE",
    }
    receiver_nets = {
        "DCMI_D0",
        "DCMI_D1",
        "DCMI_D2",
        "DCMI_D3",
        "DCMI_D4",
        "DCMI_D5",
        "DCMI_D6",
        "DCMI_D7",
        "DCMI_PCLK",
        "DCMI_HSYNC",
        "DCMI_VSYNC",
        "CAM_XCLK",
        "CAM_SCL",
        "CAM_SDA",
        "CAM_RST",
        "LED_STAT",
        "ID_ADC",
        "ID_PD",
        "ID_BIAS",
    }
    failed = []
    failed += sync("emitter", update_emitter, emitter_nets, {"C1", "J6", "R7", "C3", "R31", "R32", "Q3"})
    failed += sync("receiver", update_receiver, receiver_nets, {"J3", "D2", "U8", "R40", "R41", "R42", "C40"})
    if failed:
        raise SystemExit("unrouted: " + ", ".join(failed))


if __name__ == "__main__":
    main()
