#!/usr/bin/env python3
"""Move R2 out of the ESP32 keepout and remove the illegal laser gate copper."""
from __future__ import annotations

import pcbnew

EM = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def main() -> None:
    board = pcbnew.LoadBoard(EM)
    print("zones", len(list(board.Zones())))
    r2 = board.FindFootprintByReference("R2")
    r2.SetPosition(pcbnew.VECTOR2I(mm(28.0), mm(10.0)))
    r2.SetOrientationDegrees(90)
    for item in list(board.GetTracks()):
        if item.GetNetname() in {"LASER_PG", "AUDIO_VREF"}:
            board.Delete(item)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(EM, board)
    print("R2 moved, LASER_PG and AUDIO_VREF ripped")


if __name__ == "__main__":
    main()
