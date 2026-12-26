#!/usr/bin/env python3
"""Measure post-route geometry on the three commercial boards."""
from __future__ import annotations

import math
from pathlib import Path

import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")
BOARDS = ("emitter", "receiver", "base")
POWER_NETS = {"+3V3", "+5V", "VBUS", "+12V", "VBAT", "PACK+", "VIN"}


def mm(v):
    return pcbnew.ToMM(v)


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def pad_xy(pad):
    p = pad.GetPosition()
    return mm(p.x), mm(p.y)


def keepout_boxes(board):
    boxes = []
    for fp in board.GetFootprints():
        for zone in fp.Zones():
            if not zone.GetIsRuleArea():
                continue
            chain = zone.Outline().COutline(0)
            xs = [mm(chain.CPoint(j).x) for j in range(chain.PointCount())]
            ys = [mm(chain.CPoint(j).y) for j in range(chain.PointCount())]
            boxes.append((fp.GetReference(), min(xs), min(ys), max(xs), max(ys)))
    return boxes


def inside(box, x, y, margin=0.0):
    _, x1, y1, x2, y2 = box
    return x1 - margin <= x <= x2 + margin and y1 - margin <= y <= y2 + margin


def check_board(name: str) -> None:
    path = ROOT / name / f"{name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(path))
    box = board.GetBoardEdgesBoundingBox()
    print(f"=== {name} ===")
    print(f"size {mm(box.GetWidth()):.2f} x {mm(box.GetHeight()):.2f} mm")
    widths = []
    drills = []
    for item in board.GetTracks():
        if item.Type() == pcbnew.PCB_VIA_T:
            drills.append(mm(item.GetDrillValue()))
            widths.append(mm(item.GetWidth(pcbnew.F_Cu)))
        else:
            widths.append(mm(item.GetWidth()))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            drill = pad.GetDrillSize()
            if drill.x > 0:
                drills.append(mm(drill.x))
    print(f"tracks/vias {len(list(board.GetTracks()))} min_width {min(widths):.3f} min_drill {min(drills):.3f}")
    zones = []
    for zone in board.Zones():
        filled = zone.HasFilledPolysForLayer(zone.GetLayer())
        area = 0.0
        if filled:
            area = mm(mm(zone.GetFilledArea())) if zone.GetFilledArea() > 1000 else zone.GetFilledArea() / 1e12
            # GetFilledArea is nm^2
            area = zone.GetFilledArea() / 1e12
        zones.append((zone.GetNetname(), zone.GetLayer(), filled, round(area, 1)))
    print("zones", zones)

    boxes = keepout_boxes(board)
    hits = []
    for item in board.GetTracks():
        pts = [item.GetPosition()] if item.Type() == pcbnew.PCB_VIA_T else [item.GetStart(), item.GetEnd()]
        for p in pts:
            x, y = mm(p.x), mm(p.y)
            for boxk in boxes:
                if inside(boxk, x, y):
                    hits.append((boxk[0], item.GetNetname(), round(x, 2), round(y, 2)))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            x, y = pad_xy(pad)
            for boxk in boxes:
                if fp.GetReference() != boxk[0] and inside(boxk, x, y):
                    hits.append((boxk[0], f"{fp.GetReference()}.{pad.GetNumber()}", round(x, 2), round(y, 2)))
    print("keepout_hits", hits[:12], "count", len(hits))

    # Straight-line decoupling: each IC power pad to nearest same-net capacitor pad.
    caps = []
    for fp in board.GetFootprints():
        if not fp.GetReference().startswith("C"):
            continue
        for pad in fp.Pads():
            if pad.GetNetname() in POWER_NETS or pad.GetNetname() in {"VCAP", "VDDA"}:
                caps.append((fp.GetReference(), pad.GetNetname(), pad_xy(pad)))
    print("decoupling_mm")
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if not ref.startswith("U"):
            continue
        for pad in fp.Pads():
            net = pad.GetNetname()
            if net not in POWER_NETS and net not in {"VCAP", "VDDA"}:
                continue
            px, py = pad_xy(pad)
            best = None
            for cref, cnet, cxy in caps:
                if cnet != net:
                    continue
                d = dist((px, py), cxy)
                if best is None or d < best[0]:
                    best = (d, cref)
            if best:
                print(f"  {ref}.{pad.GetNumber()} {net} -> {best[1]} {best[0]:.2f}")

    # Buck: inductor pads to nearest same-net capacitor.
    print("buck_caps_mm")
    for fp in board.GetFootprints():
        if not fp.GetReference().startswith("L"):
            continue
        for pad in fp.Pads():
            net = pad.GetNetname()
            px, py = pad_xy(pad)
            best = None
            for cref, cnet, cxy in caps:
                if cnet != net:
                    continue
                d = dist((px, py), cxy)
                if best is None or d < best[0]:
                    best = (d, cref)
            print(f"  {fp.GetReference()}.{pad.GetNumber()} {net} -> {best}")

    # Power rail minimum track width.
    print("rail_min_width")
    for net in sorted(POWER_NETS):
        ws = [
            mm(t.GetWidth())
            for t in board.GetTracks()
            if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == net
        ]
        if ws:
            print(f"  {net} min {min(ws):.3f} max {max(ws):.3f} n {len(ws)}")

    # Courtyard overlap using footprint bounding boxes of courtyards if present.
    fps = list(board.GetFootprints())
    overlaps = []
    boxes_fp = []
    for fp in fps:
        try:
            cb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
            boxes_fp.append((fp.GetReference(), mm(cb.GetLeft()), mm(cb.GetTop()), mm(cb.GetRight()), mm(cb.GetBottom())))
        except Exception:
            bb = fp.GetBoundingBox()
            boxes_fp.append((fp.GetReference(), mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
    for i, a in enumerate(boxes_fp):
        for b in boxes_fp[i + 1 :]:
            if a[1] < b[3] and a[3] > b[1] and a[2] < b[4] and a[4] > b[2]:
                overlaps.append((a[0], b[0]))
    print("courtyard_overlaps", overlaps)


def main():
    for name in BOARDS:
        check_board(name)


if __name__ == "__main__":
    main()
