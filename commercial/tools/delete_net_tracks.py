#!/usr/bin/env python3
import sys
import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
net = sys.argv[2]
removed = 0
for track in list(board.GetTracks()):
    if track.GetNetname() == net:
        board.Delete(track)
        removed += 1
pcbnew.SaveBoard(sys.argv[1], board)
print("removed", removed)
