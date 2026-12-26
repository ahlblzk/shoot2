#!/usr/bin/env python3
"""Add only the short pin-to-capacitor connections beside the ESP32."""
from __future__ import annotations

import pcbnew

BOARDS = {
    "emitter": r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb",
    "receiver": r"D:\十环科技\十环科技\hardware\commercial\receiver\receiver.kicad_pcb",
}

TRACKS = {
    "emitter": [
        ("+3V3", [(63.25, 26.21), (61.35, 26.21)]),
        ("ESP_EN", [(63.25, 27.48), (61.35, 27.48), (61.35, 28.70)]),
        ("GND", [(59.45, 26.21), (57.40, 26.21)]),
        ("GND", [(59.45, 28.70), (57.40, 28.70)]),
        ("GND", [(58.12, 31.50), (55.80, 31.50)]),
        ("GND", [(63.25, 24.94), (64.30, 24.94)]),
    ],
    "receiver": [
        ("+3V3", [(63.25, 26.21), (61.08, 26.21), (61.08, 25.50)]),
        ("ESP_EN", [(63.25, 27.48), (61.35, 27.48), (61.35, 28.70)]),
        ("GND", [(58.12, 25.50), (55.60, 25.50), (55.60, 24.20)]),
        ("GND", [(59.45, 28.70), (55.60, 28.70)]),
        ("GND", [(63.25, 24.94), (64.30, 24.94)]),
    ],
}

VIAS = {
    "emitter": [(57.40, 26.21), (57.40, 28.70), (55.80, 31.50)],
    "receiver": [(55.60, 24.20), (55.60, 28.70)],
}


def main():
    for name, path in BOARDS.items():
        board = pcbnew.LoadBoard(path)
        for netname, points in TRACKS[name]:
            net = board.FindNet(netname)
            for a, b in zip(points, points[1:]):
                track = pcbnew.PCB_TRACK(board)
                track.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
                track.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
                track.SetWidth(pcbnew.FromMM(0.20))
                track.SetLayer(pcbnew.F_Cu)
                track.SetNet(net)
                board.Add(track)
        for x, y in VIAS[name]:
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
            via.SetWidth(pcbnew.FromMM(0.60))
            via.SetDrill(pcbnew.FromMM(0.30))
            via.SetNet(board.FindNet("GND"))
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            board.Add(via)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        pcbnew.SaveBoard(path, board)
        print(name, "short connections added")


if __name__ == "__main__":
    main()
