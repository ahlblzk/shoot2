"""Report schematic label anchors that collide across nets."""
from __future__ import annotations

import importlib.util
from collections import defaultdict

spec = importlib.util.spec_from_file_location(
    "build", r"D:\十环科技\十环科技\hardware\commercial\tools\build_schematics.py"
)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def collect(sheet):
    points = []
    for ref, (lib_id, x, y, rot) in sheet.placed.items():
        for pin in build.LIB.pins(lib_id):
            px, py, angle = sheet.pin_xy(ref, pin)
            points.append((round(px, 2), round(py, 2), f"{ref}.{pin}", "pin"))
    return points


def main() -> None:
    sheet = build.build_emitter()
    # Re-simulate label endpoints from the written schematic is harder;
    # instead parse global labels from the generated file.
    text = (build.ROOT / "emitter" / "emitter.kicad_sch").read_text(encoding="utf-8")
    labels = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith('\t(global_label "'):
            name = line.split('"')[1]
            at = lines[i + 2]
            parts = at.strip()[4:-1].split()
            labels.append((float(parts[0]), float(parts[1]), name))
    buckets = defaultdict(list)
    for x, y, name in labels:
        buckets[(round(x, 1), round(y, 1))].append(name)
    collisions = {k: v for k, v in buckets.items() if len(set(v)) > 1}
    print("label collisions", len(collisions))
    for k, v in list(collisions.items())[:30]:
        print(k, v)
    # near misses within 1.0 mm, different names
    near = 0
    for i, (x1, y1, n1) in enumerate(labels):
        for x2, y2, n2 in labels[i + 1 :]:
            if n1 == n2:
                continue
            if abs(x1 - x2) <= 1.0 and abs(y1 - y2) <= 1.0:
                near += 1
                if near <= 25:
                    print("near", n1, n2, x1, y1, x2, y2)
    print("near count", near)


if __name__ == "__main__":
    main()
