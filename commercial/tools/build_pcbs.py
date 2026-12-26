#!/usr/bin/env python3
"""Place the three commercial boards from their KiCad schematics and netlists."""
from __future__ import annotations

import math
import re
from pathlib import Path

import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")
FP_ROOT = Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")

# Hypothesis until a live JLC quote is read: 2-layer, both edges <= 100 mm.
BOARDS = {
    "emitter": {
        "size": (98.0, 98.0),
        "title": "SHKJ EMITTER",
        "front": "FRONT / UWB",
        "anchors": {
            "U4": (16.0, 13.4, 0),
            "J6": (32.0, 6.5, 0),
            "J7": (32.0, 14.0, 0),
            "D2": (40.0, 8.0, 0),
            "U5": (72.0, 30.2, 0),
            "U1": (36.0, 48.0, 0),
            "Y1": (36.0, 38.5, 0),
            "U3": (16.0, 68.0, 0),
            "L3": (30.0, 68.0, 0),
            "J2": (8.0, 84.0, 0),
            "J3": (8.0, 72.0, 0),
            "U7": (56.0, 78.0, 0),
            "J9": (70.0, 90.0, 90),
            "J8": (22.0, 90.0, 90),
            "U6": (18.0, 50.0, 0),
            "J1": (93.4, 84.0, 90),
            "J4": (90.0, 48.0, 0),
            "J5": (82.0, 52.0, 0),
            "SW1": (58.0, 50.0, 0),
            "SW2": (58.0, 58.0, 0),
            "SW3": (58.0, 66.0, 0),
            "H1": (14.0, 93.5, 0),
            "H2": (93.5, 93.5, 0),
            "H3": (4.5, 36.0, 0),
            "H4": (50.0, 93.5, 0),
        },
    },
    "receiver": {
        "size": (98.0, 98.0),
        "title": "SHKJ RECEIVER",
        "front": "FRONT / UWB",
        "anchors": {
            "U4": (24.0, 13.4, 0),
            "U5": (72.0, 30.2, 0),
            "J3": (6.5, 34.0, 0),
            "U1": (34.0, 54.0, 0),
            "Y1": (34.0, 40.0, 0),
            "U3": (22.0, 74.0, 0),
            "L3": (36.0, 74.0, 0),
            "J5": (20.0, 90.0, 90),
            "J1": (93.4, 82.0, 90),
            "J2": (90.0, 52.0, 0),
            "J4": (70.0, 90.0, 90),
            "SW1": (56.0, 50.0, 0),
            "SW2": (56.0, 58.0, 0),
            "D1": (62.0, 90.0, 0),
            "H1": (14.0, 93.5, 0),
            "H2": (93.5, 93.5, 0),
            "H3": (12.0, 4.5, 0),
            "H4": (50.0, 93.5, 0),
        },
    },
    "base": {
        "size": (84.0, 56.0),
        "title": "SHKJ BASE",
        "front": "12V IN",
        "anchors": {
            "J1": (14.8, 16.0, 0),
            "J2": (8.0, 40.0, 0),
            "U5": (40.0, 22.0, 0),
            "L5": (56.0, 22.0, 0),
            "J3": (76.0, 28.0, 0),
            "D2": (70.0, 46.0, 0),
            "H1": (4.5, 51.5, 0),
            "H2": (79.5, 51.5, 0),
            "H3": (40.0, 51.5, 0),
            "H4": (79.5, 4.5, 0),
        },
    },
}


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def to_mm(v: int) -> float:
    return pcbnew.ToMM(v)


def parse_netlist(path: Path) -> dict[tuple[str, str], str]:
    text = path.read_text(encoding="utf-8")
    body = text[text.find("\n\t(nets") :]
    mapping: dict[tuple[str, str], str] = {}
    current = None
    ref = None
    for line in body.splitlines():
        if line.startswith("\t\t(net"):
            current = None
            ref = None
        m = re.match(r'\t\t\t\(name "([^"]+)"\)', line)
        if m and current is None:
            current = m.group(1)
            continue
        m = re.search(r'\(ref "([^"]+)"\)', line)
        if m:
            ref = m.group(1)
            continue
        m = re.search(r'\(pin "([^"]+)"\)', line)
        if m and ref and current and not current.startswith("unconnected-"):
            mapping[(ref, m.group(1))] = current
    return mapping


def parse_parts(sch: Path) -> list[dict[str, str]]:
    text = sch.read_text(encoding="utf-8")
    parts = []
    seen = set()
    for block in re.finditer(r"\n\t\(symbol\n(.*?)\n\t\)\n", text, re.S):
        body = block.group(1)
        ref = re.search(r'\(property "Reference" "([^"]+)"', body)
        val = re.search(r'\(property "Value" "([^"]+)"', body)
        fp = re.search(r'\(property "Footprint" "([^"]*)"', body)
        if not ref or ref.group(1).startswith("#"):
            continue
        if ref.group(1) in seen:
            raise SystemExit(f"{sch.name} duplicate {ref.group(1)}")
        seen.add(ref.group(1))
        if not fp or not fp.group(1):
            raise SystemExit(f"{sch.name} {ref.group(1)} has no footprint")
        parts.append({"ref": ref.group(1), "value": val.group(1) if val else "", "fp": fp.group(1)})
    return parts


_FP_CACHE: dict[str, pcbnew.FOOTPRINT] = {}


def load_fp(fp_id: str) -> pcbnew.FOOTPRINT:
    if fp_id not in _FP_CACHE:
        lib, name = fp_id.split(":", 1)
        fp = pcbnew.FootprintLoad(str(FP_ROOT / f"{lib}.pretty"), name)
        if fp is None:
            raise SystemExit(f"missing footprint {fp_id}")
        _FP_CACHE[fp_id] = fp
    fp = pcbnew.FOOTPRINT(_FP_CACHE[fp_id])
    fp.ResetUuid()
    for pad in fp.Pads():
        pad.ResetUuid()
    return fp


def courtyard_box(fp: pcbnew.FOOTPRINT) -> tuple[float, float, float, float]:
    box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if box.GetWidth() <= 0:
        box = fp.GetBoundingBox(False, False)
    return to_mm(box.GetLeft()), to_mm(box.GetTop()), to_mm(box.GetRight()), to_mm(box.GetBottom())


def overlaps(a, b, gap=0.40) -> bool:
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def add_outline(board, w, h, title, front) -> None:
    pts = [(0, 0), (w, 0), (w, h), (0, h), (0, 0)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetWidth(mm(0.1))
        board.Add(seg)
    for text, x, y, size in ((title, 6.0, h - 2.4, 1.4), (front, 6.0, 2.2, 1.2)):
        item = pcbnew.PCB_TEXT(board)
        item.SetText(text)
        item.SetLayer(pcbnew.F_SilkS)
        item.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        item.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        item.SetTextThickness(mm(0.18))
        board.Add(item)


def set_rules(board) -> None:
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_ViasMinSize = mm(0.50)
    ds.m_MinThroughDrill = mm(0.30)
    ds.m_HoleClearance = mm(0.25)
    ds.m_CopperEdgeClearance = mm(0.30)
    try:
        ds.m_MinClearance = mm(0.15)
    except Exception:
        pass
    board.SetCopperLayerCount(2)


class Placer:
    def __init__(self, name: str) -> None:
        self.name = name
        self.spec = BOARDS[name]
        self.w, self.h = self.spec["size"]
        self.board = pcbnew.BOARD()
        set_rules(self.board)
        self.nets: dict[str, pcbnew.NETINFO_ITEM] = {}
        self.fps: dict[str, pcbnew.FOOTPRINT] = {}
        self.boxes: dict[str, tuple[float, float, float, float]] = {}
        self.parts: dict[str, dict[str, str]] = {}

    def net(self, name: str) -> pcbnew.NETINFO_ITEM:
        if name not in self.nets:
            item = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(item)
            self.nets[name] = item
        return self.nets[name]

    def place(self, ref: str, value: str, fp_id: str, x: float, y: float, rot: float) -> None:
        fp = load_fp(fp_id)
        lib, name = fp_id.split(":", 1)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.Value().SetLayer(pcbnew.F_Fab)
        fp.Value().SetVisible(False)
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(rot)
        self.board.Add(fp)
        self.fps[ref] = fp
        self.boxes[ref] = courtyard_box(fp)

    def fits(self, box, ignore=None) -> bool:
        if box[0] < 0.20 or box[1] < 0.20 or box[2] > self.w - 0.20 or box[3] > self.h - 0.20:
            return False
        for ref, other in self.boxes.items():
            if ref == ignore:
                continue
            if overlaps(box, other):
                return False
        return True

    def try_place(self, part, x, y, rot=0) -> bool:
        fp = load_fp(part["fp"])
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(rot)
        box = courtyard_box(fp)
        if not self.fits(box):
            return False
        self.place(part["ref"], part["value"], part["fp"], x, y, rot)
        return True

    def preferred(self, ref: str, mapping) -> tuple[float, float]:
        owners = []
        for (r, _pin), net in mapping.items():
            if r != ref or net == "GND":
                continue
            for (other, _p), other_net in mapping.items():
                if other_net == net and other != ref and other in self.fps and other[0] in "UJYD":
                    owners.append(other)
        if not owners:
            return self.w / 2, self.h / 2
        xs = [to_mm(self.fps[o].GetPosition().x) for o in owners]
        ys = [to_mm(self.fps[o].GetPosition().y) for o in owners]
        return sum(xs) / len(xs), sum(ys) / len(ys)

    def place_near(self, part, px, py) -> None:
        for radius in [i * 0.8 for i in range(0, 80)]:
            steps = 1 if radius == 0 else max(8, int(radius * 6))
            for k in range(steps):
                ang = 0 if radius == 0 else (2 * math.pi * k / steps)
                x = px + radius * math.cos(ang)
                y = py + radius * math.sin(ang)
                if self.try_place(part, x, y, 0):
                    return
        raise SystemExit(f"{self.name}: cannot place {part['ref']}")

    def assign_nets(self, mapping) -> None:
        for ref, fp in self.fps.items():
            for pad in fp.Pads():
                num = pad.GetNumber()
                net_name = mapping.get((ref, num))
                if net_name is None and ref == "U5" and num in {"", "41"}:
                    net_name = "GND"
                if net_name is None and num == "SH":
                    net_name = "GND"
                if net_name:
                    pad.SetNet(self.net(net_name))

    def build(self) -> Path:
        folder = ROOT / self.name
        parts = parse_parts(folder / f"{self.name}.kicad_sch")
        mapping = parse_netlist(folder / f"{self.name}.net")
        self.parts = {p["ref"]: p for p in parts}
        add_outline(self.board, self.w, self.h, self.spec["title"], self.spec["front"])
        anchors = self.spec["anchors"]
        for ref, (x, y, rot) in anchors.items():
            if ref.startswith("H"):
                self.place(ref, "M2", "MountingHole:MountingHole_2.2mm_M2", x, y, rot)
                continue
            if ref not in self.parts:
                raise SystemExit(f"{self.name}: anchor {ref} missing from schematic")
            part = self.parts[ref]
            if not self.try_place(part, x, y, rot):
                box_fp = load_fp(part["fp"])
                box_fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
                box_fp.SetOrientationDegrees(rot)
                box = courtyard_box(box_fp)
                hits = [other for other, other_box in self.boxes.items() if overlaps(box, other_box)]
                raise SystemExit(
                    f"{self.name}: anchor {ref} does not fit at {(x, y, rot)} box={box} hits={hits}"
                )
        pending = [p for p in parts if p["ref"] not in self.fps]
        pending.sort(key=lambda p: 0 if p["ref"][0] in "UCQYLD" else 1)
        for part in pending:
            px, py = self.preferred(part["ref"], mapping)
            self.place_near(part, px, py)
        self.assign_nets(mapping)
        missing = [p["ref"] for p in parts if p["ref"] not in self.fps]
        if missing:
            raise SystemExit(f"{self.name}: unplaced {missing}")
        out = folder / f"{self.name}.kicad_pcb"
        pcbnew.SaveBoard(str(out), self.board)
        print(f"{self.name}: placed {len(self.fps)} footprints on {self.w:.0f}x{self.h:.0f} mm")
        return out


def main() -> None:
    failed = []
    for name in ("base", "emitter", "receiver"):
        try:
            Placer(name).build()
        except SystemExit as exc:
            failed.append(str(exc))
            print(exc)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
