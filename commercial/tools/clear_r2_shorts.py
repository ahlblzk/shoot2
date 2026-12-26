#!/usr/bin/env python3
"""Remove copper that shorts the relocated USB CC resistor."""
from __future__ import annotations

import pcbnew

EM = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def main() -> None:
    board = pcbnew.LoadBoard(EM)
    r2 = board.FindFootprintByReference("R2")
    pads = list(r2.Pads())
    removed = 0
    for item in list(board.GetTracks()):
        hit = False
        for pad in pads:
            if item.GetNetCode() == pad.GetNetCode():
                continue
            shape = pad.GetEffectiveShape(pcbnew.F_Cu)
            if item.GetClass() == "PCB_VIA":
                if shape.Collide(item.GetPosition(), mm(0.45)):
                    hit = True
            elif item.GetLayer() == pcbnew.F_Cu:
                if shape.Collide(item.GetStart(), mm(0.25)) or shape.Collide(item.GetEnd(), mm(0.25)):
                    hit = True
                elif item.HitTest(pad.GetPosition(), mm(0.55)):
                    hit = True
        if hit:
            board.Delete(item)
            removed += 1
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(EM, board)
    print("removed", removed)


if __name__ == "__main__":
    main()
