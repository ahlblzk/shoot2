#!/usr/bin/env python3
"""Place ESP32 and base output capacitors beside their supply pins."""
from __future__ import annotations

import sys

import pcbnew

ROOT = r"D:\十环科技\十环科技\hardware\commercial"

MOVES = {
    "emitter": {
        "C24": (60.40, 26.21, 180),
        "C22": (60.40, 28.70, 180),
        "C23": (59.60, 31.50, 180),
    },
    "receiver": {
        "C35": (60.40, 28.70, 180),
        "C36": (59.60, 25.50, 180),
    },
    "base": {
        "C54": (66.00, 27.20, 90),
    },
}

SILK = {
    "emitter": {"FRONT / UWB": (28.0, 8.5), "SHKJ EMITTER": (22.0, 94.0)},
    "receiver": {"FRONT / UWB": (36.0, 8.5), "SHKJ RECEIVER": (28.0, 94.0)},
    "base": {"SHKJ BASE": (22.0, 52.0)},
}


def mm(v):
    return pcbnew.FromMM(v)


def to_mm(v):
    return pcbnew.ToMM(v)


def courtyard(fp):
    box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    return to_mm(box.GetLeft()), to_mm(box.GetTop()), to_mm(box.GetRight()), to_mm(box.GetBottom())


def overlaps(a, b, gap=0.25):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def fab_box(fp):
    xs, ys = [], []
    for item in fp.GraphicalItems():
        if item.GetLayer() != pcbnew.F_Fab:
            continue
        bb = item.GetBoundingBox()
        xs += [to_mm(bb.GetLeft()), to_mm(bb.GetRight())]
        ys += [to_mm(bb.GetTop()), to_mm(bb.GetBottom())]
    if not xs:
        return courtyard(fp)
    return min(xs), min(ys), max(xs), max(ys)


def pad_points(fp):
    pts = []
    for pad in fp.Pads():
        p = pad.GetPosition()
        pts.append((to_mm(p.x), to_mm(p.y), pad.GetNetname()))
    return pts


def near(pt, x, y, tol=1.8):
    return (pt[0] - x) ** 2 + (pt[1] - y) ** 2 <= tol * tol


def hits_box(x, y, box):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def segment_hits(x1, y1, x2, y2, box):
    if hits_box(x1, y1, box) or hits_box(x2, y2, box):
        return True
    steps = max(2, int(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 / 0.2))
    for i in range(steps + 1):
        t = i / steps
        if hits_box(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, box):
            return True
    return False


def main():
    name = sys.argv[1]
    pcb = rf"{ROOT}\{name}\{name}.kicad_pcb"
    board = pcbnew.LoadBoard(pcb)
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    old_pads = {}
    for ref, (x, y, rot) in MOVES[name].items():
        fp = fps[ref]
        old_pads[ref] = pad_points(fp)
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(rot)
        cbox = courtyard(fp)
        print(ref, "courtyard", tuple(round(v, 2) for v in cbox))
        for other in board.GetFootprints():
            if other.GetReference() == ref:
                continue
            other_box = fab_box(other) if other.GetReference() in {"U5", "U4", "L5"} else courtyard(other)
            if overlaps(cbox, other_box, gap=0.30):
                raise SystemExit(f"{ref} hits {other.GetReference()} {other_box}")
        for other in board.GetFootprints():
            for zone in other.Zones():
                if not zone.GetIsRuleArea():
                    continue
                chain = zone.Outline().COutline(0)
                xs = [to_mm(chain.CPoint(j).x) for j in range(chain.PointCount())]
                ys = [to_mm(chain.CPoint(j).y) for j in range(chain.PointCount())]
                if overlaps(cbox, (min(xs), min(ys), max(xs), max(ys)), gap=0.0):
                    raise SystemExit(f"{ref} enters keepout {other.GetReference()}")

    boxes = []
    old_xy = []
    for ref, pads in old_pads.items():
        box = courtyard(fps[ref])
        boxes.append((box[0] - 0.25, box[1] - 0.25, box[2] + 0.25, box[3] + 0.25))
        old_xy.extend(pads)

    removed = 0
    for item in list(board.GetTracks()):
        if item.Type() == pcbnew.PCB_VIA_T:
            p = item.GetPosition()
            pts = [(to_mm(p.x), to_mm(p.y))]
            hit = any(hits_box(pts[0][0], pts[0][1], box) for box in boxes)
        else:
            s, e = item.GetStart(), item.GetEnd()
            pts = [(to_mm(s.x), to_mm(s.y)), (to_mm(e.x), to_mm(e.y))]
            hit = any(segment_hits(pts[0][0], pts[0][1], pts[1][0], pts[1][1], box) for box in boxes)
        if not hit:
            hit = any(near(pt, x, y) for pt in pts for x, y, _net in old_xy)
        if hit:
            board.Delete(item)
            removed += 1

    for item in board.GetDrawings():
        if item.GetLayer() != pcbnew.F_SilkS or not hasattr(item, "GetText"):
            continue
        text = item.GetText()
        if text in SILK[name]:
            x, y = SILK[name][text]
            item.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            print("silk", text, x, y)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(pcb, board)
    print(name, "moved", len(MOVES[name]), "ripped", removed)
    for ref in MOVES[name]:
        fp = fps[ref]
        for pad in fp.Pads():
            p = pad.GetPosition()
            print(" ", ref, pad.GetNumber(), pad.GetNetname(), round(to_mm(p.x), 2), round(to_mm(p.y), 2))


if __name__ == "__main__":
    main()
