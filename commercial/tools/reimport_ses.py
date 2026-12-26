#!/usr/bin/env python3
"""Replace board copper with a Freerouting session and refill ground."""
from __future__ import annotations

import sys
from pathlib import Path

import pcbnew

pcb = Path(sys.argv[1])
ses = Path(sys.argv[2])
board = pcbnew.LoadBoard(str(pcb))
for item in list(board.GetTracks()):
    board.Delete(item)
for zone in list(board.Zones()):
    board.Delete(zone)
if not pcbnew.ImportSpecctraSES(board, str(ses)):
    raise SystemExit(f"SES import failed: {ses}")

box = board.GetBoardEdgesBoundingBox()
inset = pcbnew.FromMM(0.5)
zone = pcbnew.ZONE(board)
zone.SetLayer(pcbnew.B_Cu)
zone.SetNet(board.FindNet("GND"))
zone.SetLocalClearance(pcbnew.FromMM(0.20))
zone.SetMinThickness(pcbnew.FromMM(0.20))
zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
outline = zone.Outline()
outline.NewOutline()
for x, y in (
    (box.GetLeft() + inset, box.GetTop() + inset),
    (box.GetRight() - inset, box.GetTop() + inset),
    (box.GetRight() - inset, box.GetBottom() - inset),
    (box.GetLeft() + inset, box.GetBottom() - inset),
):
    outline.Append(x, y)
board.Add(zone)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
pcbnew.SaveBoard(str(pcb), board)
print("imported", ses.name, "tracks", len(list(board.GetTracks())))
