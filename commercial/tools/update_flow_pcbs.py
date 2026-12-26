#!/usr/bin/env python3
"""Bring emitter and receiver PCBs onto the revised flow schematics."""
from __future__ import annotations

import re
from pathlib import Path

import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")
FP_ROOT = Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")
_IO = []


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def load_fp(fpid: str):
    lib, name = fpid.split(":", 1)
    io = pcbnew.PCB_IO_KICAD_SEXPR()
    _IO.append(io)
    fp = io.FootprintLoad(str(FP_ROOT / f"{lib}.pretty"), name)
    if fp is None:
        raise SystemExit(f"missing footprint {fpid}")
    return fp


def parse_netlist(path: Path) -> dict[tuple[str, str], str]:
    text = path.read_text(encoding="utf-8")
    mapping: dict[tuple[str, str], str] = {}
    current = None
    ref = None
    in_nets = False
    for line in text.splitlines():
        if line.startswith("\t(nets"):
            in_nets = True
            continue
        if not in_nets:
            continue
        m = re.match(r'\t\t\t\(name "([^"]+)"\)', line)
        if m:
            current = m.group(1)
            ref = None
            continue
        m = re.search(r'\(ref "([^"]+)"\)', line)
        if m:
            ref = m.group(1)
            continue
        m = re.search(r'\(pin "([^"]+)"\)', line)
        if m and ref and current and not current.startswith("unconnected-"):
            mapping[(ref, m.group(1))] = current
    return mapping


def ensure_net(board, name: str):
    net = board.FindNet(name)
    if net is None:
        net = pcbnew.NETINFO_ITEM(board, name)
        board.Add(net)
    return net


def apply_nets(board, mapping):
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            net_name = mapping.get((ref, pad.GetNumber()))
            if net_name:
                pad.SetNet(ensure_net(board, net_name))
            else:
                pad.SetNetCode(0)


def delete_copper(board):
    for item in list(board.GetTracks()):
        board.Delete(item)
    for zone in list(board.Zones()):
        board.Delete(zone)


def place_new(board, ref, fpid, value, x, y, rot=0):
    old = board.FindFootprintByReference(ref)
    if old is not None:
        board.Delete(old)
    fp = load_fp(fpid)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    return fp


def move_ref_to_bottom(pcb: Path, ref: str) -> None:
    text = pcb.read_text(encoding="utf-8")
    parts = text.split('(footprint "')
    out = [parts[0]]
    found = False
    for part in parts[1:]:
        block = '(footprint "' + part
        if f'(property "Reference" "{ref}"' in block:
            block = (
                block.replace('(layer "F.Cu")', '(layer "B.Cu")', 1)
                .replace('"F.Cu"', '"B.Cu"')
                .replace('"F.Paste"', '"B.Paste"')
                .replace('"F.Mask"', '"B.Mask"')
                .replace('"F.SilkS"', '"B.SilkS"')
                .replace('"F.Fab"', '"B.Fab"')
                .replace('"F.CrtYd"', '"B.CrtYd"')
            )
            found = True
        out.append(block[len('(footprint "'):])
    if not found:
        raise SystemExit(f"footprint {ref} not found for bottom move")
    pcb.write_text('(footprint "'.join(out), encoding="utf-8")


def place_bottom_like(board, template_ref, ref, value, x, y, rot=0):
    old = board.FindFootprintByReference(ref)
    if old is not None:
        board.Delete(old)
    src = board.FindFootprintByReference(template_ref)
    clone = pcbnew.Cast_to_FOOTPRINT(src.Duplicate(False))
    clone.SetReference(ref)
    clone.SetValue(value)
    clone.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    clone.SetOrientationDegrees(rot)
    board.Add(clone)
    return clone


def report_courtyards(board, refs):
    boxes = []
    for ref in refs:
        fp = board.FindFootprintByReference(ref)
        box = fp.GetBoundingBox(False, False)
        boxes.append(
            (
                ref,
                fp.GetLayerName(),
                pcbnew.ToMM(box.GetLeft()),
                pcbnew.ToMM(box.GetTop()),
                pcbnew.ToMM(box.GetRight()),
                pcbnew.ToMM(box.GetBottom()),
            )
        )
        print(
            f"  {ref} {fp.GetLayerName()} "
            f"{pcbnew.ToMM(box.GetLeft()):.2f},{pcbnew.ToMM(box.GetTop()):.2f} "
            f"{pcbnew.ToMM(box.GetRight()):.2f},{pcbnew.ToMM(box.GetBottom()):.2f}"
        )
    for i, a in enumerate(boxes):
        for b in boxes[i + 1 :]:
            if a[1] != b[1]:
                continue
            if not (a[4] < b[2] or a[2] > b[4] or a[5] < b[3] or a[3] > b[5]):
                print(f"  OVERLAP {a[0]} {b[0]}")


def report_all_overlaps(board):
    items = []
    for fp in board.GetFootprints():
        box = fp.GetBoundingBox(False, False)
        items.append(
            (
                fp.GetReference(),
                fp.GetLayerName(),
                pcbnew.ToMM(box.GetLeft()),
                pcbnew.ToMM(box.GetTop()),
                pcbnew.ToMM(box.GetRight()),
                pcbnew.ToMM(box.GetBottom()),
            )
        )
    hits = 0
    for i, a in enumerate(items):
        for b in items[i + 1 :]:
            same_side = a[1] == b[1] or a[0].startswith("J") or b[0].startswith("J") or a[0].startswith("H") or b[0].startswith("H")
            if not same_side:
                continue
            if not (a[4] < b[2] or a[2] > b[4] or a[5] < b[3] or a[3] > b[5]):
                print(f"  ALL-OVERLAP {a[0]} {b[0]} {a[1]} {b[1]}")
                hits += 1
    print("overlap count", hits)


def update_emitter():
    pcb = ROOT / "emitter" / "emitter.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb))
    delete_copper(board)
    place_new(board, "C1", "Capacitor_SMD:C_1206_3216Metric", "22uF/16V", 7.45, 16.25, 90)
    place_new(board, "J6", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "LASER_650", 88.2, 6.2, 90)
    place_new(board, "Q2", "Package_TO_SOT_SMD:SOT-23", "AO3401A", 90.3, 2.4, 0)
    place_new(board, "Q6", "Package_TO_SOT_SMD:SOT-23", "AO3400A", 91.6, 11.2, 0)
    place_bottom_like(board, "R4", "R7", "10k", 8.4, 18.2, 0)
    place_new(board, "C3", "Capacitor_SMD:C_0805_2012Metric", "100nF", 12.4, 18.2, 0)
    place_bottom_like(board, "R4", "R42", "10k", 87.2, 14.2, 0)
    place_bottom_like(board, "R4", "R43", "10k", 92.4, 14.2, 0)
    apply_nets(board, parse_netlist(ROOT / "emitter" / "emitter.net"))
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.15)
    ds.m_MinThroughDrill = mm(0.30)
    pcbnew.SaveBoard(str(pcb), board)
    move_ref_to_bottom(pcb, "C3")
    move_ref_to_bottom(pcb, "Q6")
    board = pcbnew.LoadBoard(str(pcb))
    apply_nets(board, parse_netlist(ROOT / "emitter" / "emitter.net"))
    pcbnew.SaveBoard(str(pcb), board)
    print("emitter footprints", len(list(board.GetFootprints())))
    report_courtyards(board, ["C1", "J6", "Q2", "Q6", "Q3", "R31", "R33", "R7", "C3", "R42", "R43", "C33", "L3"])
    report_all_overlaps(board)


def update_receiver():
    pcb = ROOT / "receiver" / "receiver.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb))
    delete_copper(board)
    place_new(board, "J3", "Connector_PinHeader_2.54mm:PinHeader_2x11_P2.54mm_Vertical", "CAM_MT9V022", 8.2, 36.0, 0)
    place_new(board, "D2", "LED_SMD:LED_0805_2012Metric", "PD_ID", 16.5, 28.5, 0)
    place_new(board, "U8", "Package_TO_SOT_SMD:SOT-23-5", "TLV9061", 20.5, 28.5, 0)
    place_new(board, "R40", "Resistor_SMD:R_0805_2012Metric", "10k", 20.5, 32.0, 0)
    place_new(board, "R41", "Resistor_SMD:R_0805_2012Metric", "10k", 16.5, 32.0, 0)
    place_new(board, "R42", "Resistor_SMD:R_0805_2012Metric", "10k", 16.5, 35.0, 0)
    place_new(board, "C40", "Capacitor_SMD:C_0805_2012Metric", "100nF", 24.5, 28.5, 0)
    place_new(board, "R43", "Resistor_SMD:R_0805_2012Metric", "10k", 24.5, 32.0, 0)
    place_new(board, "R44", "Resistor_SMD:R_0805_2012Metric", "10k", 20.4, 38.4, 0)
    l3 = board.FindFootprintByReference("L3")
    l3.SetValue("3.3uH")
    apply_nets(board, parse_netlist(ROOT / "receiver" / "receiver.net"))
    ds = board.GetDesignSettings()
    ds.m_MinClearance = mm(0.15)
    ds.m_MinThroughDrill = mm(0.30)
    pcbnew.SaveBoard(str(pcb), board)
    print("receiver footprints", len(list(board.GetFootprints())))
    report_courtyards(board, ["J3", "D2", "U8", "R40", "R41", "R42", "C40", "R43", "R44", "U4", "C30", "U1"])
    report_all_overlaps(board)


def main():
    update_emitter()
    update_receiver()


if __name__ == "__main__":
    main()
