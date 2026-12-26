#!/usr/bin/env python3
"""Rip the broken emitter nets and repair the receiver ground island."""
from __future__ import annotations

import pcbnew

EM = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
RX = r"D:\十环科技\十环科技\hardware\commercial\receiver\receiver.kicad_pcb"

RIP = {
    "UWB_MOSI",
    "UWB_MISO",
    "UWB_CS",
    "UWB_IRQ",
    "AUDIO_VREF",
    "AUDIO_SHDN",
    "Q1G",
    "USB_CC2",
    "LASER_EN",
    "LASER_PG",
    "LASER_QG",
    "LASER_SAFE",
    "LED_STAT",
    "TRIG_HALL",
    "BAT_SENSE",
    "OSC_OUT",
    "VBAT",
    "PACK_F",
}


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def prepare_emitter():
    board = pcbnew.LoadBoard(EM)
    r2 = board.FindFootprintByReference("R2")
    r2.SetPosition(pcbnew.VECTOR2I(mm(27.2), mm(10.4)))
    removed = 0
    for item in list(board.GetTracks()):
        if item.GetNetname() in RIP:
            board.Delete(item)
            removed += 1
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(EM, board)
    print("emitter ripped", removed, "tracks left", len(list(board.GetTracks())))


def prepare_receiver():
    board = pcbnew.LoadBoard(RX)
    for item in list(board.GetTracks()):
        if item.GetClass() == "PCB_VIA" and item.GetNetname() == "GND":
            p = item.GetPosition()
            if abs(pcbnew.ToMM(p.x) - 28.742) < 0.01 and abs(pcbnew.ToMM(p.y) - 20.200) < 0.01:
                board.Delete(item)
                print("removed bad via")
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(pcbnew.VECTOR2I(mm(27.6), mm(25.6)))
    via.SetWidth(mm(0.60))
    via.SetDrill(mm(0.30))
    via.SetViaType(pcbnew.VIATYPE_THROUGH)
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(board.FindNet("GND"))
    board.Add(via)
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(pcbnew.VECTOR2I(mm(28.742), mm(25.2)))
    track.SetEnd(pcbnew.VECTOR2I(mm(27.6), mm(25.6)))
    track.SetWidth(mm(0.20))
    track.SetLayer(pcbnew.F_Cu)
    track.SetNet(board.FindNet("GND"))
    board.Add(track)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(RX, board)
    print("receiver via placed")


if __name__ == "__main__":
    prepare_emitter()
    prepare_receiver()
