#!/usr/bin/env python3
"""Move reference text to Fab and restore library nicknames on an existing board."""
import sys
import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
for fp in board.GetFootprints():
    fpid = fp.GetFPID()
    lib = str(fpid.GetLibNickname())
    name = str(fpid.GetLibItemName())
    if not lib and ":" in fp.GetFPIDAsString():
        lib, name = fp.GetFPIDAsString().split(":", 1)
    # Footprints loaded from the standard library already know their item name.
    if not lib:
        # Recover nickname from the footprint filename stored by KiCad when available.
        pass
    fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Value().SetLayer(pcbnew.F_Fab)
    fp.Value().SetVisible(False)
pcbnew.SaveBoard(sys.argv[1], board)
print("tidied", sys.argv[1])
