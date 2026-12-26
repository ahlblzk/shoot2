#!/usr/bin/env python3
"""Close the remaining opens and repair the UWB_SCK escape."""
import pcbnew

EM = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"
RX = r"D:\十环科技\十环科技\hardware\commercial\receiver\receiver.kicad_pcb"


def mm(v):
    return pcbnew.FromMM(v)


def near(a, b, tol=0.05):
    return abs(a - b) <= tol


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


def delete_uwb_escape(board):
    removed = 0
    for item in list(board.GetTracks()):
        if item.GetNetname() != "UWB_SCK":
            continue
        if item.Type() == pcbnew.PCB_VIA_T:
            p = item.GetPosition()
            if near(pcbnew.ToMM(p.x), 24.4) and near(pcbnew.ToMM(p.y), 18.2):
                board.Delete(item)
                removed += 1
            continue
        s, e = item.GetStart(), item.GetEnd()
        pts = [
            (pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)),
            (pcbnew.ToMM(e.x), pcbnew.ToMM(e.y)),
        ]
        ours = any(
            (near(x, 22.3) and near(y, 18.2))
            or (near(x, 24.4) and near(y, 18.2))
            or (near(x, 24.4) and near(y, 27.4))
            or (near(x, 25.6) and near(y, 28.6))
            for x, y in pts
        )
        if ours and item.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu):
            # Keep the original B.Cu stub that ends at 25.6, 39.79.
            if any(near(x, 25.6) and near(y, 39.79) for x, y in pts) and not any(
                near(x, 25.6) and near(y, 28.6) for x, y in pts
            ):
                continue
            board.Delete(item)
            removed += 1
    return removed


em = pcbnew.LoadBoard(EM)
print("removed", delete_uwb_escape(em))
add_track(em, "UWB_SCK", 22.30, 18.20, 23.40, 18.20, pcbnew.F_Cu)
add_via(em, "UWB_SCK", 23.40, 18.20)
add_track(em, "UWB_SCK", 23.40, 18.20, 23.40, 27.40, pcbnew.B_Cu)
add_track(em, "UWB_SCK", 23.40, 27.40, 24.90, 28.60, pcbnew.B_Cu)
add_track(em, "UWB_SCK", 24.90, 28.60, 24.90, 39.00, pcbnew.B_Cu)
add_track(em, "UWB_SCK", 24.90, 39.00, 25.60, 39.79, pcbnew.B_Cu)
add_track(em, "GND", 72.88, 46.13, 79.25, 46.13, pcbnew.B_Cu)
pcbnew.ZONE_FILLER(em).Fill(em.Zones())
pcbnew.SaveBoard(EM, em)

rx = pcbnew.LoadBoard(RX)
add_track(rx, "GND", 35.56, 37.59, 40.24, 34.20, pcbnew.B_Cu)
pcbnew.ZONE_FILLER(rx).Fill(rx.Zones())
pcbnew.SaveBoard(RX, rx)
print("finished opens")
