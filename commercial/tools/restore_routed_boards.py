#!/usr/bin/env python3
"""Restore the last Freerouting result after the failed hand edits."""
from __future__ import annotations

import pcbnew

ROOT = r"D:\十环科技\十环科技\hardware\commercial"


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def restore(name: str, moves: dict[str, tuple[float, float]]) -> None:
    pcb = rf"{ROOT}\{name}\{name}.kicad_pcb"
    ses = rf"{ROOT}\{name}\{name}.ses"
    board = pcbnew.LoadBoard(pcb)
    for ref, (x, y) in moves.items():
        fp = board.FindFootprintByReference(ref)
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    for item in list(board.GetTracks()):
        board.Delete(item)
    for zone in list(board.Zones()):
        board.Delete(zone)
    if not pcbnew.ImportSpecctraSES(board, ses):
        raise SystemExit(f"SES import failed: {name}")
    box = board.GetBoardEdgesBoundingBox()
    inset = mm(0.5)
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu)
    zone.SetNet(board.FindNet("GND"))
    zone.SetLocalClearance(mm(0.20))
    zone.SetMinThickness(mm(0.20))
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
    u5 = board.FindFootprintByReference("U5")
    if u5:
        for pad in u5.Pads():
            if pad.GetNumber() == "41" and pad.GetDrillSize().x > 0:
                pad.SetDrillSize(pcbnew.VECTOR2I(mm(0.30), mm(0.30)))
    pcbnew.SaveBoard(pcb, board)
    print(name, "restored tracks", len(list(board.GetTracks())))


if __name__ == "__main__":
    restore(
        "emitter",
        {
            "Q2": (91.6, 2.55),
            "R2": (2.65, 29.85),
            "Q1": (4.25, 4.25),
            "R4": (2.92, 2.19),
        },
    )
    restore("receiver", {})
