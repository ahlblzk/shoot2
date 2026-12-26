#!/usr/bin/env python3
"""Export DSN, run Freerouting headless, import SES, pour GND, and DRC."""
from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

import pcbnew

ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")
JAVA = ROOT / "tools" / "autoroute" / "jdk-21.0.5+11-jre" / "bin" / "java.exe"
JAR = ROOT / "tools" / "autoroute" / "freerouting-1.9.0.jar"
KICAD_CLI = Path(r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
ASCII_DIR = Path(r"C:\Users\Administrator\AppData\Local\Temp\fr-route")


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def add_gnd_zone(board: pcbnew.BOARD) -> None:
    box = board.GetBoardEdgesBoundingBox()
    inset = mm(0.5)
    zone = pcbnew.ZONE(board)
    zone.SetLayer(pcbnew.B_Cu)
    zone.SetNet(board.FindNet("GND"))
    zone.SetLocalClearance(mm(0.20))
    zone.SetMinThickness(mm(0.20))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    outline = zone.Outline()
    outline.NewOutline()
    x1 = box.GetLeft() + inset
    y1 = box.GetTop() + inset
    x2 = box.GetRight() - inset
    y2 = box.GetBottom() - inset
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        outline.Append(x, y)
    board.Add(zone)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())


def ascii_copy(dsn: Path, ses: Path) -> tuple[Path, Path]:
    ASCII_DIR.mkdir(parents=True, exist_ok=True)
    ascii_dsn = ASCII_DIR / dsn.name
    ascii_ses = ASCII_DIR / ses.name
    text = dsn.read_text(encoding="utf-8")
    text = text.replace(str(dsn), ascii_dsn.as_posix())
    ascii_dsn.write_text(text, encoding="utf-8")
    if ascii_ses.exists():
        ascii_ses.unlink()
    return ascii_dsn, ascii_ses


def run_router(dsn: Path, ses: Path, log: Path) -> None:
    ascii_dsn, ascii_ses = ascii_copy(dsn, ses)
    cmd = [
        str(JAVA),
        "-jar",
        str(JAR),
        "-de",
        str(ascii_dsn),
        "-do",
        str(ascii_ses),
        "-mp",
        "40",
        "-mt",
        "1",
    ]
    started = time.time()
    with log.open("w", encoding="utf-8") as fh:
        proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT)
        while True:
            rc = proc.poll()
            if rc is not None:
                break
            if time.time() - started > 1800:
                proc.kill()
                raise SystemExit(f"router timeout for {dsn.name}")
            time.sleep(2)
    if not ascii_ses.exists() or ascii_ses.stat().st_size == 0:
        raise SystemExit(f"router produced no SES for {dsn.name}; see {log}")
    shutil.copy2(ascii_ses, ses)
    text = log.read_text(encoding="utf-8", errors="replace")
    for token in ("OutOfMemoryError", "StackOverflowError", "UnsupportedClassVersionError"):
        if token in text:
            raise SystemExit(f"router crashed: {token}")


def route_one(name: str) -> None:
    folder = ROOT / name
    pcb = folder / f"{name}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb))
    dsn = folder / f"{name}.dsn"
    ses = folder / f"{name}.ses"
    log = folder / f"{name}.route.log"
    if ses.exists():
        ses.unlink()
    if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
        raise SystemExit(f"DSN export failed for {name}")
    print(f"{name}: routing")
    run_router(dsn, ses, log)
    board = pcbnew.LoadBoard(str(pcb))
    if not pcbnew.ImportSpecctraSES(board, str(ses)):
        raise SystemExit(f"SES import failed for {name}")
    add_gnd_zone(board)
    pcbnew.SaveBoard(str(pcb), board)
    report = folder / f"{name}.drc.txt"
    subprocess.run(
        [
            str(KICAD_CLI),
            "pcb",
            "drc",
            "--refill-zones",
            "--save-board",
            "--schematic-parity",
            "--severity-all",
            "-o",
            str(report),
            str(pcb),
        ],
        check=False,
    )
    text = report.read_text(encoding="utf-8", errors="replace")
    print(text[-800:])


def main() -> None:
    names = sys.argv[1:] or ["base", "emitter", "receiver"]
    for name in names:
        route_one(name)


if __name__ == "__main__":
    main()
