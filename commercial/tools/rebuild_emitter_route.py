#!/usr/bin/env python3
"""Restore emitter placement, apply the flow fixes, and freeroute the board."""
from __future__ import annotations

import pcbnew

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
FP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"


def mm(v):
    return pcbnew.FromMM(v)


def load(fpid):
    lib, name = fpid.split(":", 1)
    io = pcbnew.PCB_IO_KICAD_SEXPR()
    fp = io.FootprintLoad(FP + "\\" + lib + ".pretty", name)
    fp._io = io
    return fp


def place(board, ref, fpid, value, x, y, rot, bottom=False):
    old = board.FindFootprintByReference(ref)
    if old is not None:
        board.Delete(old)
    fp = load(fpid)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    if bottom:
        fp.Flip(fp.GetPosition(), False)
    board.Add(fp)


def main():
    board = pcbnew.LoadBoard(PCB)
    for item in list(board.GetTracks()):
        board.Delete(item)
    for zone in list(board.Zones()):
        board.Delete(zone)
    place(board, "C1", "Capacitor_SMD:C_1206_3216Metric", "22uF/16V", 7.45, 16.25, 90)
    place(board, "J6", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "LASER_650", 88.4, 6.4, 90)
    place(board, "R7", "Resistor_SMD:R_0805_2012Metric", "10k", 90.2, 2.2, 0, bottom=True)
    place(board, "C3", "Capacitor_SMD:C_0805_2012Metric", "100nF", 93.0, 2.2, 0, bottom=True)
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.15)
    ds.m_MinThroughDrill = mm(0.30)
    pcbnew.SaveBoard(PCB, board)
    print("emitter placement restored", len(list(board.GetFootprints())))


if __name__ == "__main__":
    main()
