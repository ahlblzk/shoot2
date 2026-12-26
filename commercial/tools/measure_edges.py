#!/usr/bin/env python3
import pcbnew

ROOT = r"D:\十环科技\十环科技\hardware\commercial"
for name, refs in (
    ("emitter", ("J1", "U4", "U5", "J6")),
    ("receiver", ("J1", "U4", "U5", "J3")),
    ("base", ("J1", "J3")),
):
    board = pcbnew.LoadBoard(rf"{ROOT}\{name}\{name}.kicad_pcb")
    box = board.GetBoardEdgesBoundingBox()
    print(name, "outline", pcbnew.ToMM(box.GetLeft()), pcbnew.ToMM(box.GetTop()), pcbnew.ToMM(box.GetRight()), pcbnew.ToMM(box.GetBottom()))
    for fp in board.GetFootprints():
        if fp.GetReference() not in refs:
            continue
        bb = fp.GetBoundingBox(False, False)
        print(
            f"  {fp.GetReference()} rot={fp.GetOrientationDegrees():.0f} "
            f"pos=({pcbnew.ToMM(fp.GetPosition().x):.2f},{pcbnew.ToMM(fp.GetPosition().y):.2f}) "
            f"bbox=({pcbnew.ToMM(bb.GetLeft()):.2f},{pcbnew.ToMM(bb.GetTop()):.2f})-"
            f"({pcbnew.ToMM(bb.GetRight()):.2f},{pcbnew.ToMM(bb.GetBottom()):.2f})"
        )
