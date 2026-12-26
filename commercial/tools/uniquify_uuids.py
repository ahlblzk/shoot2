#!/usr/bin/env python3
"""Give every board item a unique UUID. Cached footprints reused library IDs."""
import sys
import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
count = 0
for fp in board.GetFootprints():
    fp.ResetUuid()
    count += 1
    for pad in fp.Pads():
        pad.ResetUuid()
        count += 1
    for item in fp.GraphicalItems():
        item.ResetUuid()
        count += 1
    for zone in fp.Zones():
        zone.ResetUuid()
        count += 1
    fp.Reference().ResetUuid()
    fp.Value().ResetUuid()
for item in board.GetTracks():
    item.ResetUuid()
    count += 1
for zone in board.Zones():
    zone.ResetUuid()
    count += 1
for item in board.GetDrawings():
    item.ResetUuid()
    count += 1
pcbnew.SaveBoard(sys.argv[1], board)
print("reset", count)
