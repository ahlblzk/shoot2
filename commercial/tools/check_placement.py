#!/usr/bin/env python3
"""Compare placed PCB references and nets with the schematic netlist."""
from __future__ import annotations

import re
from pathlib import Path

import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")


def sch_refs(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    refs = set()
    for block in re.finditer(r"\n\t\(symbol\n(.*?)\n\t\)\n", text, re.S):
        ref = re.search(r'\(property "Reference" "([^"]+)"', block.group(1))
        if ref and not ref.group(1).startswith("#"):
            refs.add(ref.group(1))
    return refs


def netlist_map(path: Path) -> dict[tuple[str, str], str]:
    text = path.read_text(encoding="utf-8")
    body = text[text.find("\n\t(nets") :]
    mapping = {}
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


def main() -> None:
    for name in ("emitter", "receiver", "base"):
        board = pcbnew.LoadBoard(str(ROOT / name / f"{name}.kicad_pcb"))
        refs = {fp.GetReference() for fp in board.GetFootprints()}
        expected = sch_refs(ROOT / name / f"{name}.kicad_sch")
        holes = {r for r in refs if r.startswith("H")}
        missing = sorted(expected - refs)
        extra = sorted(refs - expected - holes)
        mapping = netlist_map(ROOT / name / f"{name}.net")
        mismatches = []
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                key = (fp.GetReference(), pad.GetNumber())
                want = mapping.get(key)
                got = pad.GetNetname()
                if want and got != want:
                    mismatches.append((key, want, got))
        box = board.GetBoardEdgesBoundingBox()
        print(
            f"{name}: pcb_refs={len(refs)} sch={len(expected)} missing={missing} extra={extra} "
            f"net_mismatch={len(mismatches)} size={pcbnew.ToMM(box.GetWidth()):.2f}x{pcbnew.ToMM(box.GetHeight()):.2f}"
        )
        for item in mismatches[:12]:
            print("  ", item)


if __name__ == "__main__":
    main()
