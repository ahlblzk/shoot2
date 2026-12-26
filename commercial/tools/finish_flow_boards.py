#!/usr/bin/env python3
"""Move edge-crowded emitter parts, enlarge ESP32 thermal drills, and keep copper."""
from __future__ import annotations

import pcbnew

EM = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
RX = r"D:\十环科技\十环科技\hardware\commercial\receiver\receiver.kicad_pcb"


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def move_fp(board, ref, x, y):
    fp = board.FindFootprintByReference(ref)
    old = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    print(ref, "moved", round(pcbnew.ToMM(old.x), 2), round(pcbnew.ToMM(old.y), 2), "->", x, y)
    return fp


def enlarge_thermal(board):
    u5 = board.FindFootprintByReference("U5")
    n = 0
    for pad in u5.Pads():
        if pad.GetNumber() == "41" and pad.GetDrillSize().x > 0:
            pad.SetDrillSize(pcbnew.VECTOR2I(mm(0.30), mm(0.30)))
            n += 1
    print("thermal drills", n)


def delete_near_pads(board, refs, nets):
    pads = []
    for ref in refs:
        fp = board.FindFootprintByReference(ref)
        for pad in fp.Pads():
            pads.append(pad.GetPosition())
    removed = 0
    for item in list(board.GetTracks()):
        if item.GetNetname() not in nets and item.GetNetname() not in {
            "UWB_MOSI",
            "AUDIO_VREF",
            "Q1G",
        }:
            continue
        pts = [item.GetPosition()] if item.Type() == pcbnew.PCB_VIA_T else [item.GetStart(), item.GetEnd()]
        hit_pad = any(
            abs(pt.x - pad.x) < mm(0.35) and abs(pt.y - pad.y) < mm(0.35)
            for pt in pts
            for pad in pads
        )
        edge = False
        if item.Type() != pcbnew.PCB_VIA_T:
            for pt in pts:
                x = pcbnew.ToMM(pt.x)
                y = pcbnew.ToMM(pt.y)
                if x < 1.2 or y < 1.2 or x > 94.8 or y > 32.8:
                    edge = True
        if hit_pad or (edge and item.GetNetname() in {"UWB_MOSI", "AUDIO_VREF", "Q1G"}):
            board.Delete(item)
            removed += 1
    print("removed tracks", removed)


def add_track(board, net, x1, y1, x2, y2, layer):
    item = pcbnew.PCB_TRACK(board)
    item.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    item.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    item.SetWidth(mm(0.20))
    item.SetLayer(layer)
    item.SetNet(board.FindNet(net))
    board.Add(item)


def add_via(board, net, x, y):
    item = pcbnew.PCB_VIA(board)
    item.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    item.SetWidth(mm(0.60))
    item.SetDrill(mm(0.30))
    item.SetNet(board.FindNet(net))
    item.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(item)


def finish_emitter():
    board = pcbnew.LoadBoard(EM)
    enlarge_thermal(board)
    move_fp(board, "Q2", 89.6, 4.8)
    move_fp(board, "R2", 3.7, 28.6)
    move_fp(board, "Q1", 5.4, 5.4)
    move_fp(board, "R4", 4.4, 3.6)
    delete_near_pads(
        board,
        ["Q2", "R2", "Q1", "R4"],
        {
            "LASER_PG",
            "+3V3",
            "LASER_EN",
            "USB_CC2",
            "GND",
            "Q1G",
            "VBAT",
            "PACK_F",
            "BAT_SENSE",
        },
    )
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(EM, board)


def finish_receiver():
    board = pcbnew.LoadBoard(RX)
    enlarge_thermal(board)
    add_via(board, "GND", 30.30, 16.00)
    add_track(board, "GND", 30.30, 16.80, 30.30, 16.00, pcbnew.F_Cu)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(RX, board)
    print("receiver gnd via added")


if __name__ == "__main__":
    finish_emitter()
    finish_receiver()
