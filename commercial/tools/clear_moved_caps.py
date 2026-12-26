#!/usr/bin/env python3
"""Delete copper that collides with capacitors moved onto an already routed board."""
from __future__ import annotations

import sys
from pathlib import Path

import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")
MOVED = {
    "emitter": ["C12", "C20", "C21", "C22", "C23", "C24", "C30", "C33", "C34", "C42"],
    "receiver": ["C12", "C30", "C35", "C36", "C1", "C33", "C34"],
    "base": ["C53", "C54"],
}


def to_mm(v: int) -> float:
    return pcbnew.ToMM(v)


def courtyard(fp):
    box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    return (
        to_mm(box.GetLeft()) - 0.20,
        to_mm(box.GetTop()) - 0.20,
        to_mm(box.GetRight()) + 0.20,
        to_mm(box.GetBottom()) + 0.20,
    )


def hits_box(x, y, box) -> bool:
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def segment_hits(x1, y1, x2, y2, box) -> bool:
    if hits_box(x1, y1, box) or hits_box(x2, y2, box):
        return True
    # Sample the segment; capacitors are small, 0.2 mm steps are enough.
    steps = max(2, int(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 / 0.2))
    for i in range(steps + 1):
        t = i / steps
        if hits_box(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, box):
            return True
    return False


def main() -> None:
    name = sys.argv[1]
    pcb = ROOT / name / f"{name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb))
    boxes = []
    for fp in board.GetFootprints():
        if fp.GetReference() in MOVED[name]:
            boxes.append(courtyard(fp))
    removed = 0
    for item in list(board.GetTracks()):
        if item.Type() == pcbnew.PCB_VIA_T:
            p = item.GetPosition()
            collide = any(hits_box(to_mm(p.x), to_mm(p.y), box) for box in boxes)
        else:
            s, e = item.GetStart(), item.GetEnd()
            collide = any(
                segment_hits(to_mm(s.x), to_mm(s.y), to_mm(e.x), to_mm(e.y), box) for box in boxes
            )
        if collide:
            board.Delete(item)
            removed += 1
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(pcb), board)
    print(name, "cleared", removed)


if __name__ == "__main__":
    main()
