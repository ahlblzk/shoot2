"""Find label anchors that land on another net's pin or label."""
from __future__ import annotations

import importlib.util
import re
from collections import defaultdict
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "build", r"D:\十环科技\十环科技\hardware\commercial\tools\build_schematics.py"
)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")


def nets_of(net_path: Path) -> dict[tuple[str, str], str]:
    text = net_path.read_text(encoding="utf-8")
    mapping = {}
    current = None
    ref = None
    for line in text.splitlines():
        m = re.search(r'\(name "([^"]+)"\)', line)
        if m and current is None and line.strip().startswith("(name"):
            current = m.group(1)
        if "(net" in line:
            current = None
        m = re.search(r'\(ref "([^"]+)"\)', line)
        if m:
            ref = m.group(1)
        m = re.search(r'\(pin "([^"]+)"\)', line)
        if m and ref and current:
            mapping[(ref, m.group(1))] = current
    return mapping


def main() -> None:
    net = ROOT / "emitter" / "emitter.net"
    mapping = nets_of(net)
    shorted = []
    by_ref = defaultdict(set)
    for (ref, pin), name in mapping.items():
        by_ref[ref].add(name)
    for ref, names in sorted(by_ref.items()):
        if ref.startswith(("R", "C", "L")) and len(names) == 1:
            shorted.append((ref, next(iter(names))))
    print("two-pin parts on one net:", shorted[:40], "count", len(shorted))
    print("GND present", any(n == "GND" for n in mapping.values()))
    print("+3V3 pins", sum(1 for n in mapping.values() if n == "+3V3"))
    print("GND pins", sum(1 for n in mapping.values() if n == "GND"))


if __name__ == "__main__":
    main()
