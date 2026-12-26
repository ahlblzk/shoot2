#!/usr/bin/env python3
import pcbnew

board = pcbnew.LoadBoard(r"D:\十环科技\十环科技\hardware\commercial\receiver\receiver.kicad_pcb")
for track in board.GetTracks():
    pts = [track.GetPosition()] if track.Type() == pcbnew.PCB_VIA_T else [track.GetStart(), track.GetEnd()]
    if not any(5 <= pcbnew.ToMM(p.x) <= 48 and 48 <= pcbnew.ToMM(p.y) <= 70 for p in pts):
        continue
    if track.Type() == pcbnew.PCB_VIA_T:
        p = track.GetPosition()
        print(f"via {track.GetNetname()} ({pcbnew.ToMM(p.x):.2f},{pcbnew.ToMM(p.y):.2f})")
    else:
        s, e = track.GetStart(), track.GetEnd()
        print(
            f"{track.GetLayerName()} {track.GetNetname()} "
            f"({pcbnew.ToMM(s.x):.2f},{pcbnew.ToMM(s.y):.2f})-"
            f"({pcbnew.ToMM(e.x):.2f},{pcbnew.ToMM(e.y):.2f})"
        )
