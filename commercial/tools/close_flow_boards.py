#!/usr/bin/env python3
"""Move edge-crowded emitter parts, repair local opens, and keep the rest of the copper."""
from __future__ import annotations

import pcbnew

EM = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
RX = r"D:\十环科技\十环科技\hardware\commercial\receiver\receiver.kicad_pcb"


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def add_track(board, net, x1, y1, x2, y2, layer, width=0.20):
    item = pcbnew.PCB_TRACK(board)
    item.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    item.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    item.SetWidth(mm(width))
    item.SetLayer(layer)
    item.SetNet(board.FindNet(net))
    board.Add(item)


def add_via(board, net, x, y):
    item = pcbnew.PCB_VIA(board)
    item.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    item.SetWidth(mm(0.60))
    item.SetDrill(mm(0.30))
    item.SetViaType(pcbnew.VIATYPE_THROUGH)
    item.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    item.SetNet(board.FindNet(net))
    board.Add(item)


def move(board, ref, x, y, rot=None):
    fp = board.FindFootprintByReference(ref)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    if rot is not None:
        fp.SetOrientationDegrees(rot)


def shift_edge_tracks(board):
    for item in board.GetTracks():
        if item.GetClass() == "PCB_VIA":
            continue
        net = item.GetNetname()
        if net not in {"UWB_MOSI", "AUDIO_VREF", "Q1G"}:
            continue
        for getter, setter in ((item.GetStart, item.SetStart), (item.GetEnd, item.SetEnd)):
            pt = getter()
            x = pcbnew.ToMM(pt.x)
            y = pcbnew.ToMM(pt.y)
            changed = False
            if net == "UWB_MOSI" and y > 33.30:
                y = 33.30
                changed = True
            if net == "AUDIO_VREF" and y > 33.30:
                y = 33.30
                changed = True
            if net == "Q1G" and y < 1.70:
                y = 1.70
                changed = True
            if changed:
                setter(pcbnew.VECTOR2I(mm(x), mm(y)))


def pad_hits_track(pad, item, clearance=0.20):
    if item.GetNetCode() == pad.GetNetCode():
        return False
    shape = pad.GetEffectiveShape(pad.GetLayer())
    if item.GetClass() == "PCB_VIA":
        return shape.Collide(item.GetPosition(), mm(clearance + 0.30))
    if item.GetLayer() != pad.GetLayer() and pad.GetAttribute() != pcbnew.PAD_ATTRIB_PTH:
        return False
    return shape.Collide(item.GetStart(), mm(clearance)) or shape.Collide(item.GetEnd(), mm(clearance)) or item.HitTest(pad.GetPosition(), mm(clearance + 0.15))


def delete_colliding(board, refs):
    pads = []
    for ref in refs:
        fp = board.FindFootprintByReference(ref)
        pads.extend(list(fp.Pads()))
    removed = 0
    for item in list(board.GetTracks()):
        if any(pad_hits_track(pad, item) for pad in pads):
            board.Delete(item)
            removed += 1
    print("deleted colliding", removed)


def finish_emitter():
    board = pcbnew.LoadBoard(EM)
    move(board, "Q2", 90.3, 2.4, 0)
    move(board, "R2", 28.0, 10.0, 90)
    move(board, "Q1", 5.4, 4.5, 0)
    move(board, "R4", 4.8, 4.4, 0)
    shift_edge_tracks(board)
    delete_colliding(board, ["Q2", "R2", "Q1", "R4"])
    j5 = board.FindFootprintByReference("J5")
    for pad in j5.Pads():
        if pad.GetNumber() == "4":
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    u5 = board.FindFootprintByReference("U5")
    for pad in u5.Pads():
        if pad.GetNumber() == "41" and pad.GetDrillSize().x > 0:
            pad.SetDrillSize(pcbnew.VECTOR2I(mm(0.30), mm(0.30)))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(EM, board)
    print("emitter prepared", len(list(board.GetTracks())))


def finish_receiver():
    board = pcbnew.LoadBoard(RX)
    add_via(board, "GND", 28.742, 20.200)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(RX, board)
    print("receiver gnd via", len(list(board.GetTracks())))


if __name__ == "__main__":
    finish_emitter()
    finish_receiver()
