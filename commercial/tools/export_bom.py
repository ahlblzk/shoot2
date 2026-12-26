"""Export a schematic BOM. Prices are ESTIMATE until read from a live listing."""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")
BOARDS = ("emitter", "receiver", "base")


def components(sch: Path) -> list[dict[str, str]]:
    text = sch.read_text(encoding="utf-8")
    rows = []
    for block in re.finditer(r"\n\t\(symbol\n(.*?)\n\t\)\n", text, re.S):
        body = block.group(1)
        ref = re.search(r'\(property "Reference" "([^"]+)"', body)
        val = re.search(r'\(property "Value" "([^"]+)"', body)
        fp = re.search(r'\(property "Footprint" "([^"]*)"', body)
        lib = re.search(r'\(lib_id "([^"]+)"', body)
        if not ref or ref.group(1).startswith("#"):
            continue
        rows.append(
            {
                "ref": ref.group(1),
                "value": val.group(1) if val else "",
                "footprint": fp.group(1) if fp else "",
                "lib": lib.group(1) if lib else "",
            }
        )
    return rows


def main() -> None:
    out = ROOT / "BOM.csv"
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["board", "ref", "value", "footprint", "lib", "price", "price_status"],
        )
        writer.writeheader()
        for board in BOARDS:
            for row in components(ROOT / board / f"{board}.kicad_sch"):
                writer.writerow(
                    {
                        "board": board,
                        **row,
                        "price": "",
                        "price_status": "ESTIMATE",
                    }
                )
    print(out)


if __name__ == "__main__":
    main()
