#!/usr/bin/env python3
"""Dump courtyard and pad geometry for commercial footprints."""
import pcbnew

FP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
PARTS = [
    ("RF_Module", "ESP32-S3-WROOM-1"),
    ("RF_Module", "DWM1000"),
    ("Package_QFP", "LQFP-48_7x7mm_P0.5mm"),
    ("Package_QFP", "LQFP-100_14x14mm_P0.5mm"),
    ("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12"),
    ("Connector_BarrelJack", "BarrelJack_Horizontal"),
    ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"),
    ("Connector_PinHeader_2.54mm", "PinHeader_1x24_P2.54mm_Vertical"),
    ("Inductor_SMD", "L_Bourns_SRR1260"),
    ("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm"),
    ("Package_TO_SOT_SMD", "TSOT-23-6"),
    ("Crystal", "Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    ("Button_Switch_SMD", "SW_SPST_TL3342"),
]


def mm(v):
    return pcbnew.ToMM(v)


for lib, name in PARTS:
    fp = pcbnew.FootprintLoad(FP + "\\" + lib + ".pretty", name)
    box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if box.GetWidth() == 0:
        box = fp.GetBoundingBox(False, False)
    print(
        f"\n== {name} courtyard "
        f"({mm(box.GetLeft()):.2f},{mm(box.GetTop()):.2f})-"
        f"({mm(box.GetRight()):.2f},{mm(box.GetBottom()):.2f})"
    )
    for pad in fp.Pads():
        p = pad.GetPosition()
        s = pad.GetSize()
        print(
            f"  pad {pad.GetNumber() or '-':4} "
            f"({mm(p.x):7.2f},{mm(p.y):7.2f}) "
            f"{mm(s.x):5.2f}x{mm(s.y):5.2f} {pad.GetAttribute()}"
        )
    for zone in fp.Zones():
        print("  zone", zone.GetZoneName(), zone.GetLayerName(), zone.GetIsRuleArea())
