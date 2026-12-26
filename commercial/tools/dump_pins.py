"""Dump KiCad symbol pin names for the commercial schematic parts."""
from __future__ import annotations

import re
from pathlib import Path

SYM = Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")


def extract_symbol(lib_text: str, name: str) -> str:
    needle = f'(symbol "{name}"'
    start = lib_text.find(needle)
    if start < 0:
        raise SystemExit(f"missing {name}")
    i = start
    depth = 0
    while i < len(lib_text):
        ch = lib_text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return lib_text[start : i + 1]
        i += 1
    raise SystemExit(f"unclosed {name}")


def resolve(lib_file: str, name: str) -> str:
    text = (SYM / lib_file).read_text(encoding="utf-8")
    body = extract_symbol(text, name)
    m = re.search(r'\(extends "([^"]+)"\)', body)
    if m:
        parent = extract_symbol(text, m.group(1))
        return parent
    return body


def pins(body: str) -> list[tuple[str, str, str, str]]:
    out = []
    for m in re.finditer(
        r'\(pin\s+(\S+)\s+(\S+)\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\)[\s\S]*?\(name\s+"([^"]*)"[\s\S]*?\(number\s+"([^"]+)"',
        body,
    ):
        out.append((m.group(7), m.group(6), m.group(1), m.group(2)))
    return out


PARTS = [
    ("MCU_ST_STM32G4.kicad_sym", "STM32G431CBTx"),
    ("MCU_ST_STM32H7.kicad_sym", "STM32H743VITx"),
    ("RF_Module.kicad_sym", "ESP32-S3-WROOM-1"),
    ("RF_Module.kicad_sym", "DWM3000"),
    ("Regulator_Switching.kicad_sym", "AP63203WU"),
    ("Regulator_Switching.kicad_sym", "AP63205WU"),
    ("Amplifier_Audio.kicad_sym", "PAM8403D"),
    ("Sensor_Magnetic.kicad_sym", "DRV5055A2xDBZxQ1"),
    ("Connector.kicad_sym", "USB_C_Receptacle_USB2.0_16P"),
    ("Connector.kicad_sym", "Barrel_Jack"),
    ("Device.kicad_sym", "D_Photo"),
    ("Device.kicad_sym", "D_Laser_1C2A"),
    ("Transistor_FET.kicad_sym", "AO3400A"),
    ("Transistor_FET.kicad_sym", "AO3401A"),
    ("Device.kicad_sym", "Crystal_GND24"),
    ("Connector_Generic.kicad_sym", "Conn_02x10_Odd_Even"),
]

for lib, name in PARTS:
    body = resolve(lib, name)
    print(f"\n== {name} ==")
    for num, pname, etype, style in pins(body):
        print(f"  {num:>4}  {pname:<16} {etype}")
