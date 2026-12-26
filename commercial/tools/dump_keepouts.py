#!/usr/bin/env python3
import pcbnew

FP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
for lib, name in (("RF_Module", "ESP32-S3-WROOM-1"), ("RF_Module", "DWM1000")):
    fp = pcbnew.FootprintLoad(FP + "\\" + lib + ".pretty", name)
    print("==", name)
    for zone in fp.Zones():
        outline = zone.Outline()
        print(" zone layers", zone.GetLayerSet().FmtHex(), "rule", zone.GetIsRuleArea())
        for i in range(outline.OutlineCount()):
            chain = outline.Outline(i)
            pts = [
                (round(pcbnew.ToMM(chain.CPoint(j).x), 2), round(pcbnew.ToMM(chain.CPoint(j).y), 2))
                for j in range(chain.PointCount())
            ]
            print("  ", pts)
        print(
            "  tracks", zone.GetDoNotAllowTracks(),
            "vias", zone.GetDoNotAllowVias(),
            "pads", zone.GetDoNotAllowPads(),
            "footprints", zone.GetDoNotAllowFootprints(),
        )
