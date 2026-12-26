#!/usr/bin/env python3
"""Shift the bottom signal bus inward so copper clears the 0.50 mm edge rule."""
from __future__ import annotations

import pcbnew

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def shift(board, net, layer, old_y, new_y, tol=0.03):
    for item in board.GetTracks():
        if item.GetNetname() != net:
            continue
        if item.GetClass() == "PCB_VIA":
            if layer is None:
                p = item.GetPosition()
                if abs(pcbnew.ToMM(p.y) - old_y) <= tol:
                    item.SetPosition(pcbnew.VECTOR2I(p.x, mm(new_y)))
            continue
        if layer is not None and item.GetLayer() != layer:
            continue
        for getter, setter in ((item.GetStart, item.SetStart), (item.GetEnd, item.SetEnd)):
            pt = getter()
            if abs(pcbnew.ToMM(pt.y) - old_y) <= tol:
                setter(pcbnew.VECTOR2I(pt.x, mm(new_y)))


def main() -> None:
    board = pcbnew.LoadBoard(PCB)
    shift(board, "UWB_CS", pcbnew.F_Cu, 32.15, 31.70)
    shift(board, "UWB_MISO", pcbnew.F_Cu, 32.59, 32.10)
    shift(board, "AUDIO_VREF", pcbnew.F_Cu, 33.456, 32.70)
    shift(board, "UWB_IRQ", pcbnew.B_Cu, 33.02, 32.50)
    shift(board, "UWB_SCK", None, 33.486, 33.15)
    # Move the SCK via left, away from C41.
    for item in board.GetTracks():
        if item.GetClass() == "PCB_VIA" and item.GetNetname() == "UWB_SCK":
            p = item.GetPosition()
            if abs(pcbnew.ToMM(p.x) - 49.175) < 0.03:
                item.SetPosition(pcbnew.VECTOR2I(mm(47.60), mm(33.15)))
        elif item.GetNetname() == "UWB_SCK" and item.GetClass() != "PCB_VIA":
            for getter, setter in ((item.GetStart, item.SetStart), (item.GetEnd, item.SetEnd)):
                pt = getter()
                if abs(pcbnew.ToMM(pt.x) - 49.175) < 0.03 and abs(pcbnew.ToMM(pt.y) - 33.15) < 0.03:
                    setter(pcbnew.VECTOR2I(mm(47.60), pt.y))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print("bottom bus shifted")


if __name__ == "__main__":
    main()
