#!/usr/bin/env python3
"""Close the leftover UWB_RST gap and enlarge ESP32 thermal drills to 0.30 mm."""
import pcbnew

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
board = pcbnew.LoadBoard(PCB)

for fp in board.GetFootprints():
    if fp.GetReference() in {"J2", "H2", "H1"}:
        box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        print(
            fp.GetReference(),
            pcbnew.ToMM(box.GetLeft()),
            pcbnew.ToMM(box.GetTop()),
            pcbnew.ToMM(box.GetRight()),
            pcbnew.ToMM(box.GetBottom()),
        )
    if fp.GetReference() == "U5":
        for pad in fp.Pads():
            if pad.GetNumber() == "41" and pad.GetDrillSize().x > 0:
                drill = pad.GetDrillSize()
                print("thermal drill", pcbnew.ToMM(drill.x), "size", pcbnew.ToMM(pad.GetSize().x))
                pad.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.30), pcbnew.FromMM(0.30)))

# Finish UWB_RST: pad 3 of U4 to the existing bottom track, with a via at the pad escape.
u4 = board.FindFootprintByReference("U4")
pad = None
for item in u4.Pads():
    if item.GetNumber() == "3":
        pad = item
        break
net = pad.GetNet()
px = pcbnew.ToMM(pad.GetPosition().x)
py = pcbnew.ToMM(pad.GetPosition().y)
print("U4 pad3", px, py, pad.GetNetname())

# Find nearest UWB_RST track endpoint.
best = None
for track in board.GetTracks():
    if track.GetNetname() != "UWB_RST":
        continue
    for pt in (track.GetStart(), track.GetEnd()):
        d = abs(pcbnew.ToMM(pt.x) - px) + abs(pcbnew.ToMM(pt.y) - py)
        if best is None or d < best[0]:
            best = (d, pcbnew.ToMM(pt.x), pcbnew.ToMM(pt.y), track.GetLayerName())
print("nearest", best)

pcbnew.SaveBoard(PCB, board)
