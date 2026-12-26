"""Measure footprint courtyards used by the commercial boards."""
import pcbnew

FP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
PARTS = [
    ("Resistor_SMD", "R_0805_2012Metric"),
    ("Capacitor_SMD", "C_0805_2012Metric"),
    ("Capacitor_SMD", "C_1206_3216Metric"),
    ("Inductor_SMD", "L_Bourns_SRR1260"),
    ("LED_SMD", "LED_0805_2012Metric"),
    ("Package_TO_SOT_SMD", "SOT-23"),
    ("Package_TO_SOT_SMD", "TSOT-23-6"),
    ("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm"),
    ("Package_QFP", "LQFP-48_7x7mm_P0.5mm"),
    ("Package_QFP", "LQFP-100_14x14mm_P0.5mm"),
    ("Diode_SMD", "D_SMA"),
    ("Crystal", "Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    ("Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12"),
    ("Button_Switch_SMD", "SW_SPST_TL3342"),
    ("Fuse", "Fuse_1206_3216Metric"),
    ("RF_Module", "DWM1000"),
    ("RF_Module", "ESP32-S3-WROOM-1"),
    ("Connector_BarrelJack", "BarrelJack_Horizontal"),
    ("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical"),
    ("Connector_PinHeader_2.54mm", "PinHeader_1x24_P2.54mm_Vertical"),
    ("MountingHole", "MountingHole_2.2mm_M2"),
]

for lib, name in PARTS:
    fp = pcbnew.FootprintLoad(FP + "\\" + lib + ".pretty", name)
    if fp is None:
        print("MISSING", lib, name)
        continue
    box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if box.GetWidth() == 0:
        box = fp.GetBoundingBox(False, False)
    print(
        f"{name:42} pads={len(list(fp.Pads())):3} "
        f"w={pcbnew.ToMM(box.GetWidth()):6.2f} h={pcbnew.ToMM(box.GetHeight()):6.2f}"
    )
