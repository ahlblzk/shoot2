#!/usr/bin/env python3
import sys
import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
net = sys.argv[2]
for track in board.GetTracks():
    if track.GetNetname() != net:
        continue
    if track.Type() == pcbnew.PCB_VIA_T:
        p = track.GetPosition()
        print(f"via ({pcbnew.ToMM(p.x):.2f},{pcbnew.ToMM(p.y):.2f})")
    else:
        s, e = track.GetStart(), track.GetEnd()
        print(
            f"{track.GetLayerName()} ({pcbnew.ToMM(s.x):.2f},{pcbnew.ToMM(s.y):.2f})-"
            f"({pcbnew.ToMM(e.x):.2f},{pcbnew.ToMM(e.y):.2f})"
        )
