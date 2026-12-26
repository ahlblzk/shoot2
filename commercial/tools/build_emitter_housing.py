#!/usr/bin/env python3
"""Place the emitter board on the agreed 96.0 x 34.0 mm housing outline."""
from __future__ import annotations

import math
import re
from pathlib import Path

import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")
SCH = ROOT / "emitter" / "emitter.kicad_sch"
NET = ROOT / "emitter" / "emitter.net"
OUT = ROOT / "emitter" / "emitter.kicad_pcb"
FP_ROOT = Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")

W = 96.0
H = 34.0
RADIUS = 3.0
EDGE = 0.45

# X = 0 rear / grip, X = 96 muzzle. Y = 0 antenna / slide side, Y = 34 trigger side.
ANCHORS = {
    "U4": (82.6, 24.6, -90),
    "U5": (52.0, 13.5, 0),
    "J6": (90.4, 6.2, 90),
    "J7": (78.6, 6.4, 90),
    "D2": (86.4, 12.4, 0),
    "U1": (31.2, 17.2, 0),
    "Y1": (24.6, 9.4, 0),
    "U3": (15.6, 7.6, 0),
    "L3": (15.4, 16.4, 0),
    "J2": (4.2, 8.2, 0),
    "J3": (4.2, 20.6, 0),
    "J1": (15.2, 29.0, 0),
    "U7": (33.2, 28.0, 0),
    "J9": (43.6, 31.0, 90),
    "J8": (23.8, 31.0, 90),
    "U6": (26.2, 24.6, 0),
    "J4": (56.6, 31.0, 90),
    "SW1": (65.3, 11.6, 90),
    "SW2": (65.3, 21.0, 90),
    "H1": (6.4, 30.6, 0),
    "H2": (10.0, 4.2, 0),
    "H3": (80.0, 12.6, 0),
}

NEAR = {
    "C24": "U5",
    "C22": "U5",
    "C23": "U5",
    "R21": "U5",
    "R22": "U5",
    "C20": "U4",
    "C21": "U4",
    "R20": "U4",
    "C12": "U1",
    "C13": "U1",
    "C14": "U1",
    "C15": "U1",
    "C16": "U1",
    "C17": "U1",
    "C10": "Y1",
    "C11": "Y1",
    "R10": "U1",
    "R11": "SW1",
    "R12": "SW2",
    "C31": "U3",
    "C32": "U3",
    "C33": "L3",
    "C34": "L3",
    "C1": "L3",
    "F1": "J2",
    "Q1": "J2",
    "D1": "J2",
    "R3": "J2",
    "R4": "U1",
    "R5": "U1",
    "R6": "U1",
    "C2": "U1",
    "R1": "J1",
    "R2": "J1",
    "R30": "J6",
    "Q2": "J6",
    "R31": "Q2",
    "R32": "Q2",
    "Q3": "J6",
    "R33": "Q3",
    "R34": "Q3",
    "R35": "Q3",
    "R36": "D2",
    "C30": "U6",
    "R37": "U6",
    "C35": "U6",
    "Q4": "J8",
    "D3": "J8",
    "R38": "Q4",
    "R39": "Q4",
    "Q5": "J8",
    "C40": "U7",
    "C41": "U7",
    "C42": "U7",
    "R40": "U7",
    "D4": "U1",
    "R41": "D4",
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
            raise SystemExit(f"duplicate {ref.group(1)}")
        seen.add(ref.group(1))
        if not fp or not fp.group(1):
            raise SystemExit(f"{ref.group(1)} has no footprint")
        parts.append({"ref": ref.group(1), "value": val.group(1) if val else "", "fp": fp.group(1)})
    return parts


_FP_CACHE: dict[str, pcbnew.FOOTPRINT] = {}
_GEOM_CACHE: dict[tuple[str, float], tuple] = {}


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
    for item in fp.GraphicalItems():
        item.ResetUuid()
    for zone in fp.Zones():
        zone.ResetUuid()
    return fp


def box_of(fp: pcbnew.FOOTPRINT) -> tuple[float, float, float, float]:
    box = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if box.GetWidth() <= 0:
        box = fp.GetBoundingBox(False, False)
    return to_mm(box.GetLeft()), to_mm(box.GetTop()), to_mm(box.GetRight()), to_mm(box.GetBottom())


def fab_box(fp: pcbnew.FOOTPRINT) -> tuple[float, float, float, float]:
    xs: list[float] = []
    ys: list[float] = []
    for item in fp.GraphicalItems():
        if item.GetLayer() != pcbnew.F_Fab:
            continue
        box = item.GetBoundingBox()
        xs += [to_mm(box.GetLeft()), to_mm(box.GetRight())]
        ys += [to_mm(box.GetTop()), to_mm(box.GetBottom())]
    if not xs:
        return box_of(fp)
    return min(xs), min(ys), max(xs), max(ys)


def keepout_boxes(fp: pcbnew.FOOTPRINT) -> list[tuple[float, float, float, float]]:
    boxes = []
    for zone in fp.Zones():
        if not zone.GetIsRuleArea():
            continue
        box = zone.GetBoundingBox()
        boxes.append((to_mm(box.GetLeft()), to_mm(box.GetTop()), to_mm(box.GetRight()), to_mm(box.GetBottom())))
    return boxes


def overlaps(a, b, gap=0.15) -> bool:
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def inside_board(box, margin=EDGE) -> bool:
    return box[0] >= margin and box[1] >= margin and box[2] <= W - margin and box[3] <= H - margin


def add_outline(board: pcbnew.BOARD) -> None:
    r = RADIUS
    segs = [
        ((r, 0), (W - r, 0)),
        ((W, r), (W, H - r)),
        ((W - r, H), (r, H)),
        ((0, H - r), (0, r)),
    ]
    for (x1, y1), (x2, y2) in segs:
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetWidth(mm(0.1))
        board.Add(seg)
    k = r * (1 - math.sqrt(0.5))
    arcs = [
        ((W - r, 0), (W - k, k), (W, r)),
        ((W, H - r), (W - k, H - k), (W - r, H)),
        ((r, H), (k, H - k), (0, H - r)),
        ((0, r), (k, k), (r, 0)),
    ]
    for (sx, sy), (mx, my), (ex, ey) in arcs:
        arc = pcbnew.PCB_SHAPE(board)
        arc.SetShape(pcbnew.SHAPE_T_ARC)
        arc.SetLayer(pcbnew.Edge_Cuts)
        arc.SetArcGeometry(
            pcbnew.VECTOR2I(mm(sx), mm(sy)),
            pcbnew.VECTOR2I(mm(mx), mm(my)),
            pcbnew.VECTOR2I(mm(ex), mm(ey)),
        )
        arc.SetWidth(mm(0.1))
        board.Add(arc)
    for text, x, y, size in (
        ("REAR / PACK", 8.0, 2.0, 1.0),
        ("FRONT / UWB", 78.0, 2.0, 1.0),
        ("SHKJ EMITTER 96x34", 36.0, 32.4, 1.0),
    ):
        item = pcbnew.PCB_TEXT(board)
        item.SetText(text)
        item.SetLayer(pcbnew.F_SilkS)
        item.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        item.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        item.SetTextThickness(mm(0.15))
        board.Add(item)


def set_rules(board: pcbnew.BOARD) -> None:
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
    def __init__(self) -> None:
        self.board = pcbnew.BOARD()
        set_rules(self.board)
        self.nets: dict[str, pcbnew.NETINFO_ITEM] = {}
        self.fps: dict[str, pcbnew.FOOTPRINT] = {}
        self.boxes: dict[str, tuple[float, float, float, float]] = {}
        self.keepouts: list[tuple[str, tuple[float, float, float, float]]] = []

    def net(self, name: str) -> pcbnew.NETINFO_ITEM:
        if name not in self.nets:
            item = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(item)
            self.nets[name] = item
        return self.nets[name]

    def collision_box(self, ref: str, fp: pcbnew.FOOTPRINT):
        if ref == "U5":
            box = fab_box(fp)
            return (box[0] - 0.35, box[1] - 0.35, box[2] + 0.35, box[3] + 0.35)
        return box_of(fp)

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
        self.boxes[ref] = self.collision_box(ref, fp)
        for box in keepout_boxes(fp):
            self.keepouts.append((ref, box))

    def fits(self, ref: str, box, body) -> bool:
        check = body if ref == "U5" else box
        if not inside_board(check):
            return False
        for other, other_box in self.boxes.items():
            if overlaps(box, other_box):
                return False
        for owner, keep in self.keepouts:
            if owner == ref:
                continue
            if overlaps(box, keep, gap=0.20):
                return False
        return True

    def geom(self, fp_id: str, rot: float):
        key = (fp_id, rot)
        if key not in _GEOM_CACHE:
            fp = load_fp(fp_id)
            fp.SetPosition(pcbnew.VECTOR2I(0, 0))
            fp.SetOrientationDegrees(rot)
            _GEOM_CACHE[key] = (box_of(fp), fab_box(fp), keepout_boxes(fp))
        return _GEOM_CACHE[key]

    def try_place(self, part, x, y, rot=0) -> bool:
        crt, fab, keeps = self.geom(part["fp"], rot)
        box = (crt[0] + x, crt[1] + y, crt[2] + x, crt[3] + y)
        body = (fab[0] + x, fab[1] + y, fab[2] + x, fab[3] + y)
        if part["ref"] == "U5":
            box = (body[0] - 0.35, body[1] - 0.35, body[2] + 0.35, body[3] + 0.35)
        if not self.fits(part["ref"], box, body):
            return False
        for keep in keeps:
            shifted = (keep[0] + x, keep[1] + y, keep[2] + x, keep[3] + y)
            for other, other_box in self.boxes.items():
                if overlaps(shifted, other_box, gap=0.20):
                    return False
        self.place(part["ref"], part["value"], part["fp"], x, y, rot)
        return True

    def place_near(self, part, px, py) -> None:
        candidates = []
        step = 0.4
        x = EDGE + 1.0
        while x <= W - EDGE - 1.0:
            y = EDGE + 1.0
            while y <= H - EDGE - 1.0:
                candidates.append((math.hypot(x - px, y - py), x, y))
                y += step
            x += step
        candidates.sort()
        for _dist, x, y in candidates:
            for rot in (0, 90):
                if self.try_place(part, x, y, rot):
                    return
        raise SystemExit(f"cannot place {part['ref']} near {(px, py)}")

    def bottom_obstacles(self) -> list[tuple[float, float, float, float]]:
        boxes = []
        for ref, fp in self.fps.items():
            through = ref.startswith("H") or any(pad.GetDrillSize().x > 0 for pad in fp.Pads())
            if through:
                boxes.append(box_of(fp))
            for keep in keepout_boxes(fp):
                boxes.append(keep)
        return boxes

    def place_bottom(self, parts, missing) -> None:
        by_ref = {p["ref"]: p for p in parts}
        print("bottom start", missing)
        obstacles = self.bottom_obstacles()
        print("bottom obstacles", len(obstacles))
        for ref in missing:
            part = by_ref[ref]
            placed = False
            for rot in (0, 90):
                crt, fab, _keeps = self.geom(part["fp"], rot)
                w = crt[2] - crt[0]
                h = crt[3] - crt[1]
                y = 1.2
                while y + h <= H - 1.2 and not placed:
                    x = 1.2
                    while x + w <= W - 1.2 and not placed:
                        box = (x, y, x + w, y + h)
                        if all(not overlaps(box, other, gap=0.25) for other in obstacles):
                            fp = load_fp(part["fp"])
                            lib, name = part["fp"].split(":", 1)
                            fp.SetFPID(pcbnew.LIB_ID(lib, name))
                            fp.SetReference(ref)
                            fp.SetValue(part["value"])
                            fp.Reference().SetLayer(pcbnew.B_Fab)
                            fp.Value().SetLayer(pcbnew.B_Fab)
                            fp.Value().SetVisible(False)
                            fp.SetPosition(pcbnew.VECTOR2I(mm(x - crt[0]), mm(y - crt[1])))
                            fp.SetOrientationDegrees(rot)
                            self.board.Add(fp)
                            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
                            self.fps[ref] = fp
                            obstacles.append(box)
                            placed = True
                            print("bottom", ref, round(x, 2), round(y, 2), rot)
                        x += 0.4
                    y += 0.4
                if placed:
                    break
            if not placed:
                print("bottom failed", ref)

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

    def build(self) -> None:
        parts = parse_parts(SCH)
        mapping = parse_netlist(NET)
        by_ref = {p["ref"]: p for p in parts}
        add_outline(self.board)
        for ref, (x, y, rot) in ANCHORS.items():
            if ref.startswith("H"):
                if not self.try_place({"ref": ref, "value": "M2", "fp": "MountingHole:MountingHole_2.2mm_M2"}, x, y, rot):
                    fp = load_fp("MountingHole:MountingHole_2.2mm_M2")
                    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
                    box = box_of(fp)
                    hits = [other for other, other_box in self.boxes.items() if overlaps(box, other_box)]
                    raise SystemExit(f"anchor {ref} does not fit at {(x, y)} box={box} hits={hits}")
                continue
            part = by_ref[ref]
            if not self.try_place(part, x, y, rot):
                fp = load_fp(part["fp"])
                fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
                fp.SetOrientationDegrees(rot)
                box = self.collision_box(ref, fp)
                hits = [other for other, other_box in self.boxes.items() if overlaps(box, other_box)]
                raise SystemExit(f"anchor {ref} does not fit at {(x, y, rot)} box={box} hits={hits} keep={self.keepouts}")
        pending = [p for p in parts if p["ref"] not in self.fps]
        pending.sort(key=lambda p: (
            0 if p["ref"][0] in "JSDQ" else 1,
            0 if p["ref"] in NEAR else 1,
            0 if p["ref"][0] in "UCYL" else 1,
            p["ref"],
        ))
        failed = []
        for part in pending:
            owner = NEAR.get(part["ref"])
            if owner and owner in self.fps:
                pos = self.fps[owner].GetPosition()
                px, py = to_mm(pos.x), to_mm(pos.y)
            else:
                px, py = W / 2, H / 2
            try:
                self.place_near(part, px, py)
                print("placed", part["ref"])
            except SystemExit:
                failed.append(part["ref"])
                print("failed", part["ref"])
        missing = [p["ref"] for p in parts if p["ref"] not in self.fps]
        if missing:
            self.place_bottom(parts, missing)
            missing = [p["ref"] for p in parts if p["ref"] not in self.fps]
        self.assign_nets(mapping)
        pcbnew.SaveBoard(str(OUT), self.board)
        print(f"placed {len(self.fps)} footprints on {W:.1f} x {H:.1f} mm")
        if missing:
            print("UNPLACED", missing)
            raise SystemExit(f"unplaced {missing}")
        pcbnew.SaveBoard(str(OUT), self.board)
        print(f"placed {len(self.fps)} footprints on {W:.1f} x {H:.1f} mm")
        for ref in ("U4", "U5", "U1", "L3", "J1", "J2", "J6"):
            fp = self.fps[ref]
            print(ref, "fab", tuple(round(v, 2) for v in fab_box(fp)), "keep", keepout_boxes(fp))


if __name__ == "__main__":
    Placer().build()
