#!/usr/bin/env python3
"""Move far decoupling capacitors next to their loads and rip the old stubs."""
from __future__ import annotations

import sys
from pathlib import Path

import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")

MOVES = {
    "emitter": {
        "C12": (46.0, 41.5, 90),
        "C20": (6.4, 16.8, 90),
        "C21": (25.6, 16.8, 90),
        "C22": (68.0, 46.4, 0),
        "C23": (72.5, 46.4, 0),
        "C24": (77.0, 46.4, 0),
        "C30": (18.0, 46.6, 0),
        "C33": (30.0, 77.0, 0),
        "C34": (39.0, 68.0, 90),
        "C42": (50.4, 78.0, 90),
    },
    "receiver": {
        "C12": (23.8, 54.0, 90),
        "C30": (14.4, 16.8, 90),
        "C35": (68.0, 46.4, 0),
        "C36": (73.0, 46.4, 0),
        "C1": (22.0, 70.6, 0),
        "C33": (27.4, 74.0, 90),
        "C34": (44.6, 74.0, 90),
    },
    "base": {
        "C53": (66.0, 22.0, 90),
        "C54": (56.0, 31.5, 0),
    },
}


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def to_mm(v: int) -> float:
    return pcbnew.ToMM(v)


def courtyard(fp):
    box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if box.GetWidth() <= 0:
        box = fp.GetBoundingBox(False, False)
    return to_mm(box.GetLeft()), to_mm(box.GetTop()), to_mm(box.GetRight()), to_mm(box.GetBottom())


def overlaps(a, b, gap=0.30) -> bool:
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def pad_points(fp):
    pts = []
    for pad in fp.Pads():
        p = pad.GetPosition()
        pts.append((to_mm(p.x), to_mm(p.y), pad.GetNetname()))
    return pts


def near(pt, x, y, tol=1.6) -> bool:
    return (pt[0] - x) ** 2 + (pt[1] - y) ** 2 <= tol * tol


def move_silk(board, height: float) -> None:
    for item in board.GetDrawings():
        if item.GetLayer() != pcbnew.F_SilkS or not hasattr(item, "GetText"):
            continue
        text = item.GetText()
        if text.startswith("FRONT"):
            item.SetPosition(pcbnew.VECTOR2I(mm(28.0), mm(4.2)))
        elif text.startswith("SHKJ") or text.startswith("12V"):
            if text.startswith("12V"):
                item.SetPosition(pcbnew.VECTOR2I(mm(8.0), mm(4.2)))
            else:
                item.SetPosition(pcbnew.VECTOR2I(mm(10.0), mm(height - 4.0)))


def main() -> None:
    name = sys.argv[1]
    pcb = ROOT / name / f"{name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb))
    box = board.GetBoardEdgesBoundingBox()
    height = to_mm(box.GetHeight()) - 0.10
    width = to_mm(box.GetWidth()) - 0.10
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    old_pads = {}
    for ref, (x, y, rot) in MOVES[name].items():
        fp = fps[ref]
        old_pads[ref] = pad_points(fp)
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(rot)
        cbox = courtyard(fp)
        if cbox[0] < 0.4 or cbox[1] < 0.4 or cbox[2] > width - 0.4 or cbox[3] > height - 0.4:
            raise SystemExit(f"{name} {ref} leaves the board: {cbox}")
        for other in board.GetFootprints():
            if other.GetReference() == ref:
                continue
            if overlaps(cbox, courtyard(other)):
                raise SystemExit(f"{name} {ref} overlaps {other.GetReference()}")
        for other in board.GetFootprints():
            for zone in other.Zones():
                if not zone.GetIsRuleArea():
                    continue
                chain = zone.Outline().COutline(0)
                xs = [to_mm(chain.CPoint(j).x) for j in range(chain.PointCount())]
                ys = [to_mm(chain.CPoint(j).y) for j in range(chain.PointCount())]
                kbox = (min(xs), min(ys), max(xs), max(ys))
                if overlaps(cbox, kbox, gap=0.0):
                    raise SystemExit(f"{name} {ref} enters keepout {other.GetReference()}")

    nets = set()
    old_xy = []
    for ref, pads in old_pads.items():
        for x, y, net in pads:
            nets.add(net)
            old_xy.append((x, y, net))

    removed = 0
    for item in list(board.GetTracks()):
        net = item.GetNetname()
        if net not in nets:
            continue
        if item.Type() == pcbnew.PCB_VIA_T:
            p = item.GetPosition()
            pts = [(to_mm(p.x), to_mm(p.y))]
        else:
            s, e = item.GetStart(), item.GetEnd()
            pts = [(to_mm(s.x), to_mm(s.y)), (to_mm(e.x), to_mm(e.y))]
        if any(near(pt, x, y) and net == n for pt in pts for x, y, n in old_xy):
            board.Delete(item)
            removed += 1

    move_silk(board, height)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(pcb), board)
    print(name, "moved", len(MOVES[name]), "ripped", removed)


if __name__ == "__main__":
    main()
