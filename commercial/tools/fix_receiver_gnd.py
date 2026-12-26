#!/usr/bin/env python3
"""Join the isolated receiver U4 ground island through a clear via."""
from __future__ import annotations

import pcbnew

RX = r"D:\十环科技\十环科技\hardware\commercial\receiver\receiver.kicad_pcb"


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def main() -> None:
    board = pcbnew.LoadBoard(RX)
    for item in list(board.GetTracks()):
        if item.GetNetname() != "GND":
            continue
        if item.GetClass() == "PCB_VIA":
            p = item.GetPosition()
            if abs(pcbnew.ToMM(p.x) - 27.6) < 0.02 and abs(pcbnew.ToMM(p.y) - 25.6) < 0.02:
                board.Delete(item)
        else:
            s, e = item.GetStart(), item.GetEnd()
            pts = {(round(pcbnew.ToMM(s.x), 3), round(pcbnew.ToMM(s.y), 3)),
                   (round(pcbnew.ToMM(e.x), 3), round(pcbnew.ToMM(e.y), 3))}
            if (27.6, 25.6) in pts:
                board.Delete(item)
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(pcbnew.VECTOR2I(mm(27.6), mm(13.2)))
    via.SetWidth(mm(0.60))
    via.SetDrill(mm(0.30))
    via.SetViaType(pcbnew.VIATYPE_THROUGH)
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(board.FindNet("GND"))
    board.Add(via)
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(pcbnew.VECTOR2I(mm(28.773), mm(13.2)))
    track.SetEnd(pcbnew.VECTOR2I(mm(27.6), mm(13.2)))
    track.SetWidth(mm(0.20))
    track.SetLayer(pcbnew.F_Cu)
    track.SetNet(board.FindNet("GND"))
    board.Add(track)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(RX, board)
    print("receiver ground via placed")


if __name__ == "__main__":
    main()
