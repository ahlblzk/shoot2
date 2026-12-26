#!/usr/bin/env python3
import pcbnew

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
board = pcbnew.LoadBoard(PCB)
print("UWB_RST copper:")
for track in board.GetTracks():
    if track.GetNetname() != "UWB_RST":
        continue
    if track.Type() == pcbnew.PCB_VIA_T:
        p = track.GetPosition()
        print(f"  via ({pcbnew.ToMM(p.x):.2f},{pcbnew.ToMM(p.y):.2f})")
    else:
        s, e = track.GetStart(), track.GetEnd()
        print(
            f"  {track.GetLayerName()} "
            f"({pcbnew.ToMM(s.x):.2f},{pcbnew.ToMM(s.y):.2f})-"
            f"({pcbnew.ToMM(e.x):.2f},{pcbnew.ToMM(e.y):.2f}) "
            f"w={pcbnew.ToMM(track.GetWidth()):.2f}"
        )
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNetname() == "UWB_RST":
            p = pad.GetPosition()
            print(f"  pad {fp.GetReference()}.{pad.GetNumber()} ({pcbnew.ToMM(p.x):.2f},{pcbnew.ToMM(p.y):.2f})")
