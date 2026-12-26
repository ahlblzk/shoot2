#!/usr/bin/env python3
import sys
import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
count = 0
for fp in board.GetFootprints():
    if fp.GetReference() != "U5":
        continue
    for pad in fp.Pads():
        drill = pad.GetDrillSize()
        if drill.x > 0 and pcbnew.ToMM(drill.x) < 0.30:
            pad.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.30), pcbnew.FromMM(0.30)))
            count += 1
pcbnew.SaveBoard(sys.argv[1], board)
print("enlarged", count)
