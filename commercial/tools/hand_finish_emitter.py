#!/usr/bin/env python3
"""Pull edge copper inward and close the short laser gate gap."""
from __future__ import annotations

import pcbnew

PCB = r"D:\十环科技\十环科技\hardware\commercial\emitter\emitter.kicad_pcb"


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def move_y(item, old_y, new_y, tol=0.02):
    for getter, setter in ((item.GetStart, item.SetStart), (item.GetEnd, item.SetEnd)):
        pt = getter()
        if abs(pcbnew.ToMM(pt.y) - old_y) <= tol:
            setter(pcbnew.VECTOR2I(pt.x, mm(new_y)))


def main() -> None:
    board = pcbnew.LoadBoard(PCB)
    for item in board.GetTracks():
        if item.GetNetname() == "UWB_SCK":
            if item.GetClass() == "PCB_VIA":
                p = item.GetPosition()
                if abs(pcbnew.ToMM(p.y) - 33.486) < 0.02:
                    item.SetPosition(pcbnew.VECTOR2I(p.x, mm(33.15)))
            else:
                move_y(item, 33.486, 33.15)
        if item.GetNetname() == "AUDIO_VREF" and item.GetClass() != "PCB_VIA":
            move_y(item, 33.456, 33.20)

    # Replace the right-edge LASER_PG dogleg with an inward path.
    for item in list(board.GetTracks()):
        if item.GetNetname() != "LASER_PG":
            continue
        if item.GetClass() == "PCB_VIA":
            p = item.GetPosition()
            if pcbnew.ToMM(p.x) > 94.5:
                board.Delete(item)
        else:
            s, e = item.GetStart(), item.GetEnd()
            xs = [pcbnew.ToMM(s.x), pcbnew.ToMM(e.x)]
            if max(xs) > 94.4:
                board.Delete(item)

    net = board.FindNet("LASER_PG")

    def track(x1, y1, x2, y2, layer):
        item = pcbnew.PCB_TRACK(board)
        item.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        item.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        item.SetWidth(mm(0.20))
        item.SetLayer(layer)
        item.SetNet(net)
        board.Add(item)

    def via(x, y):
        item = pcbnew.PCB_VIA(board)
        item.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        item.SetWidth(mm(0.60))
        item.SetDrill(mm(0.30))
        item.SetViaType(pcbnew.VIATYPE_THROUGH)
        item.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        item.SetNet(net)
        board.Add(item)

    via(93.40, 7.80)
    track(92.53, 7.80, 93.40, 7.80, pcbnew.F_Cu)
    track(93.40, 7.80, 93.40, 5.40, pcbnew.B_Cu)
    track(93.40, 5.40, 91.23, 1.79, pcbnew.B_Cu)
    track(86.29, 14.20, 86.29, 15.40, pcbnew.B_Cu)
    track(86.29, 15.40, 92.54, 15.40, pcbnew.B_Cu)
    track(92.54, 15.40, 92.54, 11.20, pcbnew.B_Cu)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print("hand edge repair saved")


if __name__ == "__main__":
    main()
