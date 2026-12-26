#!/usr/bin/env python3
"""Move the colliding mounting hole and finish the open UWB_RST connection."""
import pcbnew

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
board = pcbnew.LoadBoard(PCB)

h1 = board.FindFootprintByReference("H1")
h1.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(14.0), pcbnew.FromMM(93.5)))

net = board.FindNet("UWB_RST")
# Escape U4 pad 3 to the left, drop to B.Cu, then run to the existing via.
points_f = [(9.70, 15.40), (7.40, 15.40)]
points_b = [(7.40, 15.40), (7.40, 40.59), (24.57, 40.59)]

def add_track(x1, y1, x2, y2, layer):
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
    tr.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
    tr.SetWidth(pcbnew.FromMM(0.20))
    tr.SetLayer(layer)
    tr.SetNet(net)
    board.Add(tr)

for a, b in zip(points_f, points_f[1:]):
    add_track(*a, *b, pcbnew.F_Cu)
via = pcbnew.PCB_VIA(board)
via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(7.40), pcbnew.FromMM(15.40)))
via.SetWidth(pcbnew.FromMM(0.60))
via.SetDrill(pcbnew.FromMM(0.30))
via.SetNet(net)
via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
board.Add(via)
for a, b in zip(points_b, points_b[1:]):
    add_track(*a, *b, pcbnew.B_Cu)

pcbnew.SaveBoard(PCB, board)
print("repaired emitter")
