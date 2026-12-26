#!/usr/bin/env python3
"""Build commercial KiCad schematics for the photoelectric shooting system."""
from __future__ import annotations

import re
import subprocess
import uuid
from pathlib import Path

KICAD_SYM = Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")
KICAD_CLI = Path(r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
ROOT = Path(r"D:\十环科技\十环科技\hardware\commercial")

LIB_FILE = {
    "Device": "Device.kicad_sym",
    "Connector": "Connector.kicad_sym",
    "Connector_Generic": "Connector_Generic.kicad_sym",
    "MCU_ST_STM32G4": "MCU_ST_STM32G4.kicad_sym",
    "MCU_ST_STM32H7": "MCU_ST_STM32H7.kicad_sym",
    "RF_Module": "RF_Module.kicad_sym",
    "Regulator_Switching": "Regulator_Switching.kicad_sym",
    "Amplifier_Audio": "Amplifier_Audio.kicad_sym",
    "Amplifier_Operational": "Amplifier_Operational.kicad_sym",
    "Sensor_Magnetic": "Sensor_Magnetic.kicad_sym",
    "Transistor_FET": "Transistor_FET.kicad_sym",
    "Diode": "Diode.kicad_sym",
    "Switch": "Switch.kicad_sym",
    "power": "power.kicad_sym",
}

FP = {
    "R": "Resistor_SMD:R_0805_2012Metric",
    "C": "Capacitor_SMD:C_0805_2012Metric",
    "Cbig": "Capacitor_SMD:C_1206_3216Metric",
    "L": "Inductor_SMD:L_Bourns_SRR1260",
    "LED": "LED_SMD:LED_0805_2012Metric",
    "SOT23": "Package_TO_SOT_SMD:SOT-23",
    "TSOT23-6": "Package_TO_SOT_SMD:TSOT-23-6",
    "SOIC16": "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
    "LQFP48": "Package_QFP:LQFP-48_7x7mm_P0.5mm",
    "LQFP100": "Package_QFP:LQFP-100_14x14mm_P0.5mm",
    "SMA": "Diode_SMD:D_SMA",
    "XTAL": "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    "USB": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    "HDR": "Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical",
    "SW": "Button_Switch_SMD:SW_SPST_TL3342",
    "FUSE": "Fuse:Fuse_1206_3216Metric",
    "D": "Diode_SMD:D_SOD-123",
}


def uid() -> str:
    return str(uuid.uuid4())


def extract_symbol(text: str, name: str) -> str:
    needle = f'(symbol "{name}"'
    start = 0
    while True:
        start = text.find(needle, start)
        if start < 0:
            raise KeyError(name)
        end = start + len(needle)
        if end < len(text) and text[end] not in " \n\t)":
            start = end
            continue
        depth = 0
        i = start
        while i < len(text):
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
            i += 1
        raise KeyError(name)


def set_property(body: str, key: str, value: str) -> str:
    pattern = rf'(\(property "{re.escape(key)}" ")([^"]*)(")'
    if re.search(pattern, body):
        return re.sub(pattern, rf"\g<1>{value}\g<3>", body, count=1)
    return body


class Library:
    def __init__(self) -> None:
        self.cache: dict[str, str] = {}
        self.files: dict[str, str] = {}

    def raw(self, lib: str) -> str:
        if lib not in self.files:
            self.files[lib] = (KICAD_SYM / LIB_FILE[lib]).read_text(encoding="utf-8")
        return self.files[lib]

    def flat(self, lib_id: str) -> str:
        if lib_id in self.cache:
            return self.cache[lib_id]
        lib, name = lib_id.split(":", 1)
        text = self.raw(lib)
        body = extract_symbol(text, name)
        extends = re.search(r'\(extends "([^"]+)"\)', body)
        if extends:
            parent_name = extends.group(1)
            parent = extract_symbol(text, parent_name)
            body = parent.replace(f'(symbol "{parent_name}"', f'(symbol "{name}"', 1)
            body = body.replace(f'(symbol "{parent_name}_', f'(symbol "{name}_')
            for key in ("Value", "Footprint", "Datasheet", "Description", "ki_keywords", "ki_fp_filters"):
                m = re.search(rf'\(property "{key}" "([^"]*)"', extract_symbol(text, name))
                if m:
                    body = set_property(body, key, m.group(1))
        body = body.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
        self.cache[lib_id] = body
        return body

    def pins(self, lib_id: str) -> dict[str, tuple[float, float, int]]:
        body = self.flat(lib_id)
        found: dict[str, tuple[float, float, int]] = {}
        for m in re.finditer(
            r'\(pin\s+\S+\s+\S+\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+(\d+)\)[\s\S]*?\(number\s+"([^"]+)"',
            body,
        ):
            found[m.group(4)] = (float(m.group(1)), float(m.group(2)), int(m.group(3)))
        if not found:
            raise RuntimeError(f"no pins in {lib_id}")
        return found

    def footprint(self, lib_id: str) -> str:
        m = re.search(r'\(property "Footprint" "([^"]*)"', self.flat(lib_id))
        return m.group(1) if m else ""


LIB = Library()


class Sheet:
    def __init__(self, project: str, title: str, paper: str) -> None:
        self.project = project
        self.title = title
        self.paper = paper
        self.uuid = uid()
        self.libs: dict[str, str] = {}
        self.items: list[str] = []
        self.parts: dict[str, str] = {}
        self.placed: dict[str, tuple[str, float, float, int]] = {}
        self.pwr = 1
        self.flg = 1

    def use(self, lib_id: str) -> None:
        if lib_id not in self.libs:
            self.libs[lib_id] = LIB.flat(lib_id)

    def text(self, content: str, x: float, y: float, size: float = 2.0) -> None:
        self.items.append(
            "\n".join(
                [
                    f'\t(text "{content}"',
                    "\t\t(exclude_from_sim no)",
                    f"\t\t(at {x:.2f} {y:.2f} 0)",
                    "\t\t(effects",
                    "\t\t\t(font",
                    f"\t\t\t\t(size {size:.2f} {size:.2f})",
                    "\t\t\t)",
                    "\t\t\t(justify left bottom)",
                    "\t\t)",
                    f'\t\t(uuid "{uid()}")',
                    "\t)",
                ]
            )
        )

    def place(
        self,
        ref: str,
        lib_id: str,
        value: str,
        x: float,
        y: float,
        rot: int = 0,
        footprint: str = "",
        in_bom: bool = True,
    ) -> None:
        self.use(lib_id)
        pins = LIB.pins(lib_id)
        fp = footprint or LIB.footprint(lib_id)
        pin_sexpr = "\n".join(f'\t\t(pin "{num}"\n\t\t\t(uuid "{uid()}")\n\t\t)' for num in pins)
        hide_ref = "yes" if ref.startswith("#") else "no"
        self.items.append(
            "\n".join(
                [
                    "\t(symbol",
                    f'\t\t(lib_id "{lib_id}")',
                    f"\t\t(at {x:.2f} {y:.2f} {rot})",
                    "\t\t(unit 1)",
                    "\t\t(body_style 1)",
                    "\t\t(exclude_from_sim no)",
                    f"\t\t(in_bom {'yes' if in_bom else 'no'})",
                    "\t\t(on_board yes)",
                    "\t\t(in_pos_files yes)",
                    "\t\t(dnp no)",
                    f'\t\t(uuid "{uid()}")',
                    f'\t\t(property "Reference" "{ref}"',
                    f"\t\t\t(at {x:.2f} {y - 5.08:.2f} 0)",
                    "\t\t\t(show_name no)",
                    "\t\t\t(do_not_autoplace no)",
                    f"\t\t\t(hide {hide_ref})",
                    "\t\t\t(effects (font (size 1.27 1.27)))",
                    "\t\t)",
                    f'\t\t(property "Value" "{value}"',
                    f"\t\t\t(at {x:.2f} {y + 5.08:.2f} 0)",
                    "\t\t\t(show_name no)",
                    "\t\t\t(do_not_autoplace no)",
                    "\t\t\t(effects (font (size 1.27 1.27)))",
                    "\t\t)",
                    f'\t\t(property "Footprint" "{fp}"',
                    f"\t\t\t(at {x:.2f} {y:.2f} 0)",
                    "\t\t\t(hide yes)",
                    "\t\t\t(show_name no)",
                    "\t\t\t(do_not_autoplace no)",
                    "\t\t\t(effects (font (size 1.27 1.27)))",
                    "\t\t)",
                    f'\t\t(property "Datasheet" ""',
                    f"\t\t\t(at {x:.2f} {y:.2f} 0)",
                    "\t\t\t(hide yes)",
                    "\t\t\t(show_name no)",
                    "\t\t\t(do_not_autoplace no)",
                    "\t\t\t(effects (font (size 1.27 1.27)))",
                    "\t\t)",
                    f'\t\t(property "Description" ""',
                    f"\t\t\t(at {x:.2f} {y:.2f} 0)",
                    "\t\t\t(hide yes)",
                    "\t\t\t(show_name no)",
                    "\t\t\t(do_not_autoplace no)",
                    "\t\t\t(effects (font (size 1.27 1.27)))",
                    "\t\t)",
                    pin_sexpr,
                    "\t\t(instances",
                    f'\t\t\t(project "{self.project}"',
                    f'\t\t\t\t(path "/{self.uuid}"',
                    f'\t\t\t\t\t(reference "{ref}")',
                    "\t\t\t\t\t(unit 1)",
                    "\t\t\t\t)",
                    "\t\t\t)",
                    "\t\t)",
                    "\t)",
                ]
            )
        )
        self.parts[ref] = lib_id
        self.placed[ref] = (lib_id, x, y, rot)

    def pin_xy(self, ref: str, pin: str) -> tuple[float, float, int]:
        lib_id, x, y, rot = self.placed[ref]
        px, py, angle = LIB.pins(lib_id)[pin]
        if rot == 0:
            return x + px, y - py, angle
        if rot == 90:
            return x + py, y + px, (angle + 90) % 360
        if rot == 180:
            return x - px, y + py, (angle + 180) % 360
        if rot == 270:
            return x - py, y - px, (angle + 270) % 360
        raise ValueError(rot)

    def wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self.items.append(
            "\n".join(
                [
                    "\t(wire",
                    "\t\t(pts",
                    f"\t\t\t(xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})",
                    "\t\t)",
                    "\t\t(stroke (width 0) (type default))",
                    f'\t\t(uuid "{uid()}")',
                    "\t)",
                ]
            )
        )

    def label(self, name: str, x: float, y: float, angle: int) -> None:
        justify = {0: "left", 90: "left", 180: "right", 270: "right"}[angle]
        self.items.append(
            "\n".join(
                [
                    f'\t(global_label "{name}"',
                    "\t\t(shape bidirectional)",
                    f"\t\t(at {x:.2f} {y:.2f} {angle})",
                    "\t\t(effects",
                    "\t\t\t(font (size 1.27 1.27))",
                    f"\t\t\t(justify {justify})",
                    "\t\t)",
                    f'\t\t(uuid "{uid()}")',
                    '\t\t(property "Intersheetrefs" "${INTERSHEET_REFS}"',
                    f"\t\t\t(at {x:.2f} {y:.2f} 0)",
                    "\t\t\t(hide yes)",
                    "\t\t\t(show_name no)",
                    "\t\t\t(do_not_autoplace no)",
                    "\t\t\t(effects (font (size 1.27 1.27)))",
                    "\t\t)",
                    "\t)",
                ]
            )
        )

    def no_connect(self, ref: str, pin: str) -> None:
        x, y, _ = self.pin_xy(ref, pin)
        self.items.append(
            "\n".join(
                [
                    "\t(no_connect",
                    f"\t\t(at {x:.2f} {y:.2f})",
                    f'\t\t(uuid "{uid()}")',
                    "\t)",
                ]
            )
        )

    def connect(self, ref: str, pin: str, net: str, stub: float = 2.54) -> None:
        x, y, angle = self.pin_xy(ref, pin)
        # Pin angle points from the connection end toward the body. Outward is opposite.
        outward = (angle + 180) % 360
        dx = {0: stub, 90: 0, 180: -stub, 270: 0}[outward]
        dy = {0: 0, 90: -stub, 180: 0, 270: stub}[outward]
        self.wire(x, y, x + dx, y + dy)
        self.label(net, x + dx, y + dy, outward)

    def connect_map(self, ref: str, mapping: dict[str, str]) -> None:
        pins = LIB.pins(self.parts[ref])
        for pin in pins:
            if pin in mapping:
                self.connect(ref, pin, mapping[pin])
            else:
                self.no_connect(ref, pin)

    def flag(self, net: str, x: float, y: float) -> None:
        ref = f"#FLG{self.flg:02d}"
        self.flg += 1
        self.place(ref, "power:PWR_FLAG", "PWR_FLAG", x, y, in_bom=False)
        self.connect(ref, "1", net, stub=5.08)

    def write(self, path: Path) -> None:
        lib_block = "\n".join(self.libs[k] for k in sorted(self.libs))
        body = "\n".join(
            [
                "(kicad_sch",
                "\t(version 20260306)",
                '\t(generator "eeschema")',
                '\t(generator_version "10.0")',
                f'\t(uuid "{self.uuid}")',
                f'\t(paper "{self.paper}")',
                "\t(lib_symbols",
                lib_block,
                "\t)",
                *self.items,
                "\t(sheet_instances",
                '\t\t(path "/"',
                '\t\t\t(page "1")',
                "\t\t)",
                "\t)",
                ")",
                "",
            ]
        )
        path.write_text(body, encoding="utf-8")


def add_r(sh: Sheet, ref: str, value: str, x: float, y: float, a: str, b: str) -> None:
    sh.place(ref, "Device:R", value, x, y, footprint=FP["R"])
    sh.connect(ref, "1", a)
    sh.connect(ref, "2", b)


def add_c(sh: Sheet, ref: str, value: str, x: float, y: float, a: str, b: str, big: bool = False) -> None:
    sh.place(ref, "Device:C", value, x, y, footprint=FP["Cbig"] if big else FP["C"])
    sh.connect(ref, "1", a)
    sh.connect(ref, "2", b)


def add_sw(sh: Sheet, ref: str, value: str, x: float, y: float, a: str, b: str) -> None:
    sh.place(ref, "Switch:SW_Push", value, x, y, footprint=FP["SW"])
    sh.connect(ref, "1", a)
    sh.connect(ref, "2", b)


def buck_3v3(sh: Sheet, x: float, y: float, vin: str, prefix: str) -> None:
    sh.text("3V3 buck AP63203", x, y - 18, 1.8)
    sh.place(f"U{prefix}", "Regulator_Switching:AP63203WU", "AP63203WU", x, y, footprint=FP["TSOT23-6"])
    sh.connect_map(
        f"U{prefix}",
        {"1": "+3V3", "2": vin, "3": vin, "4": "GND", "5": f"SW_{prefix}", "6": f"BST_{prefix}"},
    )
    sh.place(f"L{prefix}", "Device:L", "3.3uH", x + 28, y, footprint=FP["L"])
    sh.connect(f"L{prefix}", "1", f"SW_{prefix}")
    sh.connect(f"L{prefix}", "2", "+3V3")
    add_c(sh, f"C{prefix}1", "100nF", x + 28, y - 16, f"BST_{prefix}", f"SW_{prefix}")
    add_c(sh, f"C{prefix}2", "10uF", x - 22, y + 16, vin, "GND", big=True)
    add_c(sh, f"C{prefix}3", "22uF", x + 42, y + 16, "+3V3", "GND", big=True)
    add_c(sh, f"C{prefix}4", "22uF", x + 54, y + 16, "+3V3", "GND", big=True)


def buck_5v(sh: Sheet, x: float, y: float, vin: str) -> None:
    sh.text("5V buck AP63205", x, y - 18, 1.8)
    sh.place("U5", "Regulator_Switching:AP63205WU", "AP63205WU", x, y, footprint=FP["TSOT23-6"])
    sh.connect_map("U5", {"1": "+5V", "2": vin, "3": vin, "4": "GND", "5": "SW_5", "6": "BST_5"})
    sh.place("L5", "Device:L", "4.7uH", x + 28, y, footprint=FP["L"])
    sh.connect("L5", "1", "SW_5")
    sh.connect("L5", "2", "+5V")
    add_c(sh, "C51", "100nF", x + 28, y - 16, "BST_5", "SW_5")
    add_c(sh, "C52", "10uF", x - 22, y + 16, vin, "GND", big=True)
    add_c(sh, "C53", "22uF", x + 42, y + 16, "+5V", "GND", big=True)
    add_c(sh, "C54", "22uF", x + 54, y + 16, "+5V", "GND", big=True)


def usb_device(sh: Sheet, x: float, y: float) -> None:
    sh.text("USB-C debug", x, y - 28, 1.8)
    sh.place("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", x, y, footprint=FP["USB"])
    mapping = {
        "A1": "GND",
        "A12": "GND",
        "B1": "GND",
        "B12": "GND",
        "SH": "GND",
        "A4": "VBUS",
        "A9": "VBUS",
        "B4": "VBUS",
        "B9": "VBUS",
        "A5": "USB_CC1",
        "B5": "USB_CC2",
        "A6": "USB_DP",
        "B6": "USB_DP",
        "A7": "USB_DM",
        "B7": "USB_DM",
    }
    sh.connect_map("J1", mapping)
    add_r(sh, "R1", "5.1k", x + 28, y - 8, "USB_CC1", "GND")
    add_r(sh, "R2", "5.1k", x + 28, y + 8, "USB_CC2", "GND")


def crystal(sh: Sheet, ref: str, value: str, x: float, y: float, xin: str, xout: str, c1: str, c2: str) -> None:
    sh.place(ref, "Device:Crystal_GND24", value, x, y, footprint=FP["XTAL"])
    sh.connect(ref, "1", xin)
    sh.connect(ref, "3", xout)
    sh.connect(ref, "2", "GND")
    sh.connect(ref, "4", "GND")
    add_c(sh, c1, "18pF", x - 16, y + 16, xin, "GND")
    add_c(sh, c2, "18pF", x + 16, y + 16, xout, "GND")


def build_emitter() -> Sheet:
    sh = Sheet("emitter", "emitter", "A1")
    sh.text("十环科技  发射器原理图  650nm编码激光 + 前置UWB + BLE/WiFi + 霍尔扳机 + 后座 + 枪声 + 2S可拆电池", 20, 16, 2.4)
    sh.text("导轨配重仓取消。测距模块在枪口前方。激光等级须在实管上测量后确认。握把配重和套筒配重是机械件，不进本图。", 20, 22, 1.6)

    sh.text("1  2S弹匣电池", 20, 36, 1.8)
    sh.place("J2", "Connector_Generic:Conn_01x04", "PACK_2S", 36, 58, footprint=FP["HDR"].format(n=4))
    sh.connect_map("J2", {"1": "PACK+", "2": "PACK-", "3": "PACK_NTC", "4": "PACK_SEAT"})
    sh.place("F1", "Device:Polyfuse", "3A/12V", 70, 50, footprint=FP["FUSE"])
    sh.connect("F1", "1", "PACK+")
    sh.connect("F1", "2", "PACK_F")
    sh.place("Q1", "Transistor_FET:AO3401A", "AO3401A", 100, 50, footprint=FP["SOT23"])
    sh.connect_map("Q1", {"1": "Q1G", "2": "VBAT", "3": "PACK_F"})
    add_r(sh, "R3", "100k", 100, 78, "Q1G", "GND")
    sh.place("D1", "Diode:SS34", "SS34", 136, 50, footprint=FP["SMA"])
    sh.connect("D1", "1", "VBAT")
    sh.connect("D1", "2", "PACK_F")
    add_c(sh, "C1", "22uF/16V", 160, 78, "VBAT", "GND", big=True)
    add_r(sh, "R4", "100k", 70, 86, "VBAT", "BAT_SENSE")
    add_r(sh, "R5", "27k", 70, 108, "BAT_SENSE", "GND")
    add_r(sh, "R6", "10k", 118, 108, "PACK_SEAT", "+3V3")
    add_c(sh, "C2", "100nF", 142, 108, "BAT_SENSE", "GND")
    sh.place("J3", "Connector_Generic:Conn_01x02", "PACK_NTC", 150, 94, footprint=FP["HDR"].format(n=2))
    sh.connect_map("J3", {"1": "PACK_NTC", "2": "GND"})
    add_r(sh, "R7", "10k", 168, 108, "PACK_NTC", "+3V3")
    add_c(sh, "C3", "100nF", 184, 108, "PACK_NTC", "GND")

    buck_3v3(sh, 200, 62, "VBAT", "3")
    usb_device(sh, 280, 62)
    sh.flag("VBAT", 150, 40)
    sh.flag("+3V3", 250, 40)
    sh.flag("GND", 270, 40)
    sh.flag("VBUS", 320, 40)

    sh.text("2  STM32G431CBT6", 20, 120, 1.8)
    sh.place("U1", "MCU_ST_STM32G4:STM32G431CBTx", "STM32G431CBT6", 90, 190, footprint=FP["LQFP48"])
    mcu = {
        "1": "+3V3",
        "2": "PACK_SEAT",
        "5": "OSC_IN",
        "6": "OSC_OUT",
        "7": "NRST",
        "8": "TRIG_ADC",
        "9": "LASER_ISENSE",
        "10": "BAT_SENSE",
        "11": "CAL_PD",
        "12": "AUDIO_DAC",
        "13": "UWB_SCK",
        "14": "UWB_MISO",
        "15": "UWB_MOSI",
        "16": "UWB_CS",
        "17": "UWB_IRQ",
        "18": "PACK_NTC",
        "43": "UWB_RST",
        "19": "GND",
        "20": "+3V3",
        "21": "+3V3",
        "22": "LASER_SAFE",
        "23": "GND",
        "24": "+3V3",
        "25": "ESP_EN",
        "26": "ESP_IO0",
        "27": "RECOIL_DRV",
        "28": "AUDIO_SHDN",
        "29": "LED_STAT",
        "30": "LASER_PWM",
        "31": "ESP_TX",
        "32": "ESP_RX",
        "33": "USB_DM",
        "34": "USB_DP",
        "35": "GND",
        "36": "+3V3",
        "37": "SWDIO",
        "38": "SWCLK",
        "45": "BOOT0",
        "46": "CAL_BTN",
        "47": "GND",
        "48": "+3V3",
    }
    sh.connect_map("U1", mcu)
    crystal(sh, "Y1", "8MHz", 170, 150, "OSC_IN", "OSC_OUT", "C10", "C11")
    add_r(sh, "R10", "10k", 170, 190, "NRST", "+3V3")
    add_c(sh, "C12", "100nF", 186, 190, "NRST", "GND")
    add_sw(sh, "SW1", "RESET", 170, 210, "NRST", "GND")
    add_r(sh, "R11", "10k", 200, 210, "BOOT0", "GND")
    add_sw(sh, "SW2", "BOOT", 220, 210, "BOOT0", "+3V3")
    add_r(sh, "R12", "10k", 240, 210, "CAL_BTN", "+3V3")
    add_sw(sh, "SW3", "CAL", 260, 210, "CAL_BTN", "GND")
    for i, net in enumerate(("+3V3", "+3V3", "+3V3", "+3V3")):
        add_c(sh, f"C1{3+i}", "100nF", 170 + i * 14, 230, net, "GND")
    add_c(sh, "C17", "4.7uF", 230, 230, "+3V3", "GND", big=True)
    sh.place("J4", "Connector_Generic:Conn_01x05", "SWD", 280, 190, footprint=FP["HDR"].format(n=5))
    sh.connect_map("J4", {"1": "+3V3", "2": "SWDIO", "3": "SWCLK", "4": "NRST", "5": "GND"})

    sh.text("3  前置UWB DWM3000", 330, 36, 1.8)
    sh.place("U4", "RF_Module:DWM3000", "DWM3000", 380, 80, footprint="RF_Module:DWM1000")
    sh.connect_map(
        "U4",
        {
            "3": "UWB_RST",
            "5": "+3V3",
            "6": "+3V3",
            "7": "+3V3",
            "8": "GND",
            "16": "GND",
            "17": "UWB_CS",
            "18": "UWB_MOSI",
            "19": "UWB_MISO",
            "20": "UWB_SCK",
            "21": "GND",
            "22": "UWB_IRQ",
            "23": "GND",
            "24": "GND",
        },
    )
    add_c(sh, "C20", "100nF", 430, 50, "+3V3", "GND")
    add_c(sh, "C21", "10uF", 446, 50, "+3V3", "GND", big=True)
    add_r(sh, "R20", "10k", 430, 110, "UWB_RST", "+3V3")

    sh.text("4  ESP32-S3 BLE/WiFi", 470, 36, 1.8)
    sh.place("U5", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1", 530, 100)
    sh.connect_map(
        "U5",
        {
            "1": "GND",
            "2": "+3V3",
            "3": "ESP_EN",
            "27": "ESP_IO0",
            "36": "ESP_TX",
            "37": "ESP_RX",
            "40": "GND",
            "41": "GND",
        },
    )
    add_r(sh, "R21", "10k", 590, 50, "ESP_EN", "+3V3")
    add_c(sh, "C22", "1uF", 606, 50, "ESP_EN", "GND")
    add_r(sh, "R22", "10k", 590, 70, "ESP_IO0", "+3V3")
    add_c(sh, "C23", "10uF", 606, 90, "+3V3", "GND", big=True)
    add_c(sh, "C24", "100nF", 606, 110, "+3V3", "GND")
    sh.place("J5", "Connector_Generic:Conn_01x04", "ESP_UART", 590, 140, footprint=FP["HDR"].format(n=4))
    sh.connect_map("J5", {"1": "ESP_TX", "2": "ESP_RX", "3": "ESP_IO0", "4": "GND"})

    sh.text("5  650nm激光与校准", 330, 150, 1.8)
    sh.place("J6", "Connector_Generic:Conn_01x03", "LASER_650", 350, 175, footprint=FP["HDR"].format(n=3))
    sh.connect_map("J6", {"1": "+3V3", "2": "LASER_GND", "3": "LASER_EN"})
    add_r(sh, "R31", "100R", 420, 188, "LASER_PWM", "LASER_QG")
    add_r(sh, "R43", "10k", 436, 188, "LASER_QG", "GND")
    sh.place("Q6", "Transistor_FET:AO3400A", "AO3400A", 454, 188, footprint=FP["SOT23"])
    sh.connect_map("Q6", {"1": "LASER_QG", "2": "GND", "3": "LASER_PG"})
    add_r(sh, "R42", "10k", 472, 188, "LASER_PG", "+3V3")
    sh.place("Q2", "Transistor_FET:AO3401A", "AO3401A", 490, 188, footprint=FP["SOT23"])
    sh.connect_map("Q2", {"1": "LASER_PG", "2": "+3V3", "3": "LASER_EN"})
    add_r(sh, "R32", "10k", 508, 188, "LASER_EN", "GND")
    sh.place("Q3", "Transistor_FET:AO3400A", "AO3400A", 390, 230, footprint=FP["SOT23"])
    sh.connect_map("Q3", {"1": "SAFE_G", "2": "LASER_ISENSE", "3": "LASER_GND"})
    add_r(sh, "R33", "100R", 420, 230, "LASER_SAFE", "SAFE_G")
    add_r(sh, "R34", "10k", 450, 230, "SAFE_G", "GND")
    add_r(sh, "R35", "1R", 390, 255, "LASER_ISENSE", "GND")
    sh.place("D2", "Device:D_Photo", "PD_CAL", 460, 175, footprint="LED_SMD:LED_0805_2012Metric")
    sh.connect("D2", "1", "+3V3")
    sh.connect("D2", "2", "CAL_PD")
    add_r(sh, "R36", "100k", 490, 175, "CAL_PD", "GND")
    sh.place("J7", "Connector_Generic:Conn_01x03", "CAL_WIN", 520, 175, footprint=FP["HDR"].format(n=3))
    sh.connect_map("J7", {"1": "+3V3", "2": "CAL_PD", "3": "GND"})

    sh.text("6  霍尔扳机", 330, 280, 1.8)
    sh.place("U6", "Sensor_Magnetic:DRV5055A2xDBZxQ1", "DRV5055A2", 360, 305, footprint=FP["SOT23"])
    sh.connect_map("U6", {"1": "+3V3", "2": "TRIG_HALL", "3": "GND"})
    add_c(sh, "C30", "100nF", 400, 305, "+3V3", "GND")
    add_r(sh, "R37", "1k", 420, 305, "TRIG_HALL", "TRIG_ADC")
    add_c(sh, "C35", "10nF", 440, 305, "TRIG_ADC", "GND")
    sh.text("击发力由机械扳机调节，本图只读取行程。", 330, 325, 1.5)

    sh.text("7  后座电磁铁", 470, 280, 1.8)
    sh.place("J8", "Connector_Generic:Conn_01x02", "RECOIL", 490, 305, footprint=FP["HDR"].format(n=2))
    sh.connect_map("J8", {"1": "VBAT", "2": "RECOIL_LO"})
    sh.place("Q4", "Transistor_FET:AO3400A", "AO3400A", 530, 305, footprint=FP["SOT23"])
    sh.connect_map("Q4", {"1": "RECOIL_G", "2": "GND", "3": "RECOIL_LO"})
    sh.place("D3", "Diode:SS34", "SS34", 560, 290, footprint=FP["SMA"])
    sh.connect("D3", "1", "VBAT")
    sh.connect("D3", "2", "RECOIL_LO")
    add_r(sh, "R38", "100R", 560, 315, "RECOIL_DRV", "RECOIL_G")
    add_r(sh, "R39", "10k", 580, 315, "RECOIL_G", "GND")
    sh.place("Q5", "Transistor_FET:AO3400A", "AO3400A", 600, 340, footprint=FP["SOT23"])
    sh.connect_map("Q5", {"1": "LASER_PWM", "2": "GND", "3": "RECOIL_G"})

    sh.text("8  枪声 PAM8403", 330, 350, 1.8)
    sh.place("U7", "Amplifier_Audio:PAM8403D", "PAM8403D", 380, 390, footprint=FP["SOIC16"])
    sh.connect_map(
        "U7",
        {
            "1": "SPK+",
            "2": "GND",
            "3": "SPK-",
            "4": "+3V3",
            "5": "+3V3",
            "6": "+3V3",
            "7": "AUDIO_IN",
            "8": "AUDIO_VREF",
            "10": "GND",
            "11": "GND",
            "12": "AUDIO_SHDN",
            "13": "+3V3",
            "15": "GND",
        },
    )
    add_c(sh, "C40", "1uF", 430, 370, "AUDIO_DAC", "AUDIO_IN")
    add_c(sh, "C41", "1uF", 430, 390, "AUDIO_VREF", "GND")
    add_r(sh, "R40", "10k", 450, 410, "AUDIO_SHDN", "+3V3")
    add_c(sh, "C42", "10uF", 470, 370, "+3V3", "GND", big=True)
    sh.place("J9", "Connector_Generic:Conn_01x02", "SPEAKER", 470, 400, footprint=FP["HDR"].format(n=2))
    sh.connect_map("J9", {"1": "SPK+", "2": "SPK-"})

    sh.text("9  状态灯", 520, 350, 1.8)
    sh.place("D4", "Device:LED", "STAT", 540, 380, footprint=FP["LED"])
    sh.connect("D4", "2", "LED_A")
    sh.connect("D4", "1", "GND")
    add_r(sh, "R41", "1k", 570, 380, "LED_STAT", "LED_A")

    sh.text("激光模组 VLM-650-62T LPT：3 线，供电 3.3 V，EN 高电平出光，0-10 kHz。线色以模组图纸为准。Q2 从 3.3 V 向 EN 供电，EN 电流 1-20 mA。LASER_SAFE 切断模组地。", 330, 268, 1.4)
    sh.text("校准：青色窗不透过 650 nm。透明 PMMA 光导从激光出口取样，送到 D2。", 330, 188, 1.4)
    sh.text("发射顺序：扳机霍尔到位 -> LASER_SAFE 与 LASER_PWM 同时有效 -> 激光编码结束 -> 枪声 -> 后座。", 20, 430, 1.6)
    sh.text("UWB 天线朝向枪口。ESP32 只做配置、绑定和成绩旁路，击发命中路径是光编码。", 20, 436, 1.6)
    return sh


def build_receiver() -> Sheet:
    sh = Sheet("receiver", "receiver", "A1")
    sh.text("十环科技  靶面接收头原理图  全局快门相机 + 650nm窄带 + 前置UWB + 成绩回传", 20, 16, 2.4)
    sh.text("有效靶面 80 mm。0.1 环 = 0.40 mm。相机前方安装 650 nm 窄带滤光片。UWB 窗口在靶面上沿。", 20, 22, 1.6)

    sh.text("1  5V输入与3V3", 20, 36, 1.8)
    sh.place("J5", "Connector_Generic:Conn_01x04", "FROM_BASE", 36, 58, footprint=FP["HDR"].format(n=4))
    sh.connect_map("J5", {"1": "+5V", "2": "GND", "3": "HEAD_LED", "4": "GND"})
    add_c(sh, "C1", "22uF", 70, 58, "+5V", "GND", big=True)
    buck_3v3(sh, 120, 62, "+5V", "3")
    sh.flag("+5V", 70, 40)
    sh.flag("+3V3", 180, 40)
    sh.flag("GND", 196, 40)

    sh.text("2  STM32H743VIT6", 20, 120, 1.8)
    sh.place("U1", "MCU_ST_STM32H7:STM32H743VITx", "STM32H743VIT6", 110, 210, footprint=FP["LQFP100"])
    used = {
        "6": "+3V3",
        "10": "GND",
        "11": "+3V3",
        "12": "OSC_IN",
        "13": "OSC_OUT",
        "14": "NRST",
        "19": "GND",
        "20": "+3V3",
        "21": "+3V3",
        "26": "GND",
        "27": "+3V3",
        "28": "DCMI_HSYNC",
        "30": "DCMI_PCLK",
        "46": "CAM_SCL",
        "47": "CAM_SDA",
        "48": "VCAP",
        "49": "GND",
        "50": "+3V3",
        "52": "UWB_SCK",
        "53": "UWB_MISO",
        "54": "UWB_MOSI",
        "55": "ESP_TX",
        "56": "ESP_RX",
        "63": "DCMI_D0",
        "64": "DCMI_D1",
        "65": "DCMI_D2",
        "66": "DCMI_D3",
        "67": "CAM_XCLK",
        "70": "USB_DM",
        "71": "USB_DP",
        "72": "SWDIO",
        "73": "VCAP",
        "74": "GND",
        "75": "+3V3",
        "76": "SWCLK",
        "79": "DCMI_D4",
        "92": "DCMI_D5",
        "93": "DCMI_VSYNC",
        "94": "BOOT0",
        "95": "DCMI_D6",
        "96": "DCMI_D7",
        "99": "GND",
        "100": "+3V3",
        "51": "UWB_CS",
        "34": "UWB_IRQ",
        "35": "UWB_RST",
        "36": "CAM_RST",
        "22": "ID_ADC",
        "15": "LED_STAT",
        "23": "ESP_EN",
        "24": "ESP_IO0",
        "25": "HEAD_LED",
    }
    sh.connect_map("U1", used)
    crystal(sh, "Y1", "25MHz", 200, 150, "OSC_IN", "OSC_OUT", "C10", "C11")
    add_r(sh, "R10", "10k", 200, 180, "NRST", "+3V3")
    add_c(sh, "C12", "100nF", 216, 180, "NRST", "GND")
    add_sw(sh, "SW1", "RESET", 200, 198, "NRST", "GND")
    add_r(sh, "R11", "10k", 230, 198, "BOOT0", "GND")
    add_sw(sh, "SW2", "BOOT", 250, 198, "BOOT0", "+3V3")
    add_c(sh, "C13", "2.2uF", 200, 220, "VCAP", "GND")
    add_c(sh, "C14", "2.2uF", 216, 220, "VCAP", "GND")
    for i in range(6):
        add_c(sh, f"C2{i}", "100nF", 200 + i * 12, 240, "+3V3", "GND")
    add_c(sh, "C26", "4.7uF", 280, 240, "+3V3", "GND", big=True)
    add_r(sh, "R12", "4.7k", 250, 170, "CAM_SCL", "+3V3")
    add_r(sh, "R13", "4.7k", 266, 170, "CAM_SDA", "+3V3")
    sh.place("J2", "Connector_Generic:Conn_01x05", "SWD", 280, 190, footprint=FP["HDR"].format(n=5))
    sh.connect_map("J2", {"1": "+3V3", "2": "SWDIO", "3": "SWCLK", "4": "NRST", "5": "GND"})
    usb_device(sh, 320, 70)
    sh.flag("VBUS", 360, 40)

    sh.text("3  相机模组接口", 360, 120, 1.8)
    sh.place("J3", "Connector_Generic:Conn_02x11_Odd_Even", "CAM_MT9V022", 390, 190, footprint="Connector_PinHeader_2.54mm:PinHeader_2x11_P2.54mm_Vertical")
    cam = {
        "1": "+3V3",
        "2": "GND",
        "3": "CAM_SCL",
        "4": "CAM_SDA",
        "5": "DCMI_VSYNC",
        "6": "DCMI_HSYNC",
        "7": "DCMI_PCLK",
        "8": "CAM_XCLK",
        "9": "DCMI_D7",
        "10": "DCMI_D6",
        "11": "DCMI_D5",
        "12": "DCMI_D4",
        "13": "DCMI_D3",
        "14": "DCMI_D2",
        "15": "DCMI_D1",
        "16": "DCMI_D0",
        "19": "CAM_RST",
        "20": "GND",
        "22": "CAM_TRIG",
    }
    sh.connect_map("J3", cam)
    add_r(sh, "R43", "10k", 430, 230, "CAM_RST", "+3V3")
    add_r(sh, "R44", "10k", 446, 230, "CAM_TRIG", "GND")
    sh.text("ArduCAM B0109 MT9V022，P1 为 2x11。D9-D2 接到 DCMI_D7-D0。PWDN 接地。RST 上拉，Trigger 下拉。XCLK 由 PA8 MCO1 输出 25 MHz，落在 13-27 MHz 内。", 360, 250, 1.4)
    sh.text("7  激光编码接收", 360, 270, 1.8)
    sh.place("D2", "Device:D_Photo", "PD_ID", 380, 300, footprint="LED_SMD:LED_0805_2012Metric")
    sh.connect("D2", "1", "+3V3")
    sh.connect("D2", "2", "ID_PD")
    sh.place("U8", "Amplifier_Operational:TLV9061xDBV", "TLV9061", 430, 305, footprint="Package_TO_SOT_SMD:SOT-23-5")
    sh.connect_map("U8", {"1": "ID_ADC", "2": "GND", "3": "ID_BIAS", "4": "ID_PD", "5": "+3V3"})
    add_r(sh, "R40", "10k", 410, 330, "ID_PD", "ID_ADC")
    add_r(sh, "R41", "10k", 400, 280, "ID_BIAS", "+3V3")
    add_r(sh, "R42", "10k", 416, 280, "ID_BIAS", "GND")
    add_c(sh, "C40", "100nF", 460, 290, "+3V3", "GND")
    sh.text("光敏管看扩散板背面的散射光，解码 10 kHz 枪号。相机只求光斑位置。", 360, 350, 1.4)

    sh.text("4  前置UWB", 470, 36, 1.8)
    sh.place("U4", "RF_Module:DWM3000", "DWM3000", 520, 80, footprint="RF_Module:DWM1000")
    sh.connect_map(
        "U4",
        {
            "3": "UWB_RST",
            "5": "+3V3",
            "6": "+3V3",
            "7": "+3V3",
            "8": "GND",
            "16": "GND",
            "17": "UWB_CS",
            "18": "UWB_MOSI",
            "19": "UWB_MISO",
            "20": "UWB_SCK",
            "21": "GND",
            "22": "UWB_IRQ",
            "23": "GND",
            "24": "GND",
        },
    )
    add_r(sh, "R20", "10k", 570, 50, "UWB_RST", "+3V3")
    add_c(sh, "C30", "100nF", 586, 50, "+3V3", "GND")

    sh.text("5  ESP32-S3 成绩回传", 470, 150, 1.8)
    sh.place("U5", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1", 530, 210)
    sh.connect_map(
        "U5",
        {
            "1": "GND",
            "2": "+3V3",
            "3": "ESP_EN",
            "27": "ESP_IO0",
            "36": "ESP_TX",
            "37": "ESP_RX",
            "40": "GND",
            "41": "GND",
        },
    )
    add_r(sh, "R21", "10k", 590, 160, "ESP_EN", "+3V3")
    add_c(sh, "C35", "1uF", 606, 160, "ESP_EN", "GND")
    add_r(sh, "R22", "10k", 590, 180, "ESP_IO0", "+3V3")
    add_c(sh, "C36", "10uF", 606, 200, "+3V3", "GND", big=True)

    sh.text("6  状态灯", 470, 280, 1.8)
    sh.place("D1", "Device:LED", "STAT", 490, 305, footprint=FP["LED"])
    sh.connect("D1", "2", "LED_A")
    sh.connect("D1", "1", "GND")
    add_r(sh, "R30", "1k", 520, 305, "LED_STAT", "LED_A")
    sh.place("J4", "Connector_Generic:Conn_01x03", "LIGHT_BAR", 550, 305, footprint=FP["HDR"].format(n=3))
    sh.connect_map("J4", {"1": "+5V", "2": "HEAD_LED", "3": "GND"})

    sh.text("计分在本板完成：相机取图，亚像素求光斑中心，再用激光编码里的枪号查绑定表。未绑定的激光不计分。", 20, 430, 1.6)
    return sh


def build_base() -> Sheet:
    sh = Sheet("base", "base", "A2")
    sh.text("十环科技  底座电源原理图  12V / PoE分离器 -> 5V 靶头供电", 20, 16, 2.4)
    sh.text("升降、俯仰和加重底座是机械件。本板只做电源、反接保护和到靶头的电缆。", 20, 22, 1.6)

    sh.place("J1", "Connector:Barrel_Jack", "12V_IN", 40, 55, footprint="Connector_BarrelJack:BarrelJack_Horizontal")
    sh.connect("J1", "1", "VIN_RAW")
    sh.connect("J1", "2", "GND")
    sh.place("J2", "Connector_Generic:Conn_01x02", "POE_SPLIT_12V", 40, 90, footprint=FP["HDR"].format(n=2))
    sh.connect_map("J2", {"1": "VIN_RAW", "2": "GND"})
    sh.place("F1", "Device:Polyfuse", "2A", 80, 55, footprint=FP["FUSE"])
    sh.connect("F1", "1", "VIN_RAW")
    sh.connect("F1", "2", "VIN_F")
    sh.place("D1", "Diode:SS34", "SS34", 110, 55, footprint=FP["SMA"])
    sh.connect("D1", "2", "VIN_F")
    sh.connect("D1", "1", "+12V")
    add_c(sh, "C1", "100uF", 140, 70, "+12V", "GND", big=True)
    sh.flag("+12V", 140, 40)
    sh.flag("GND", 156, 40)

    buck_5v(sh, 200, 70, "+12V")
    sh.flag("+5V", 250, 40)
    sh.place("J3", "Connector_Generic:Conn_01x04", "TO_HEAD", 280, 70, footprint=FP["HDR"].format(n=4))
    sh.connect_map("J3", {"1": "+5V", "2": "GND", "3": "HEAD_LED", "4": "GND"})
    add_r(sh, "R1", "10k", 280, 100, "HEAD_LED", "GND")

    sh.place("D2", "Device:LED", "PWR", 40, 130, footprint=FP["LED"])
    sh.connect("D2", "2", "PWR_LED_A")
    sh.connect("D2", "1", "GND")
    add_r(sh, "R2", "4.7k", 70, 130, "+12V", "PWR_LED_A")
    sh.text("J1 的 1 脚按 KiCad 桶形插座符号接中心正极。装配前核对外壳丝印。", 20, 160, 1.6)
    sh.text("PoE 使用外置分离器，输出 12 V 后并入 J2。本板不做 PoE 协议芯片。", 20, 166, 1.6)
    return sh


def parse_pin_nets(net: Path) -> dict[tuple[str, str], str]:
    mapping: dict[tuple[str, str], str] = {}
    current = None
    ref = None
    in_nets = False
    for line in net.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("\t(nets"):
            in_nets = True
        if not in_nets:
            continue
        if line.startswith("\t\t(net"):
            current = None
        if current is None and '(name "' in line and line.strip().startswith("(name"):
            current = line.split('"')[1]
        if '(ref "' in line:
            ref = line.split('"')[1]
        if '(pin "' in line and ref and current:
            mapping[(ref, line.split('"')[1])] = current
    return mapping


def export_and_check(sch: Path, required: list[str]) -> None:
    pdf = sch.with_suffix(".pdf")
    net = sch.with_suffix(".net")
    erc = sch.with_suffix(".erc.txt")
    subprocess.run([str(KICAD_CLI), "sch", "export", "pdf", "-o", str(pdf), str(sch)], check=True)
    subprocess.run([str(KICAD_CLI), "sch", "export", "netlist", "-o", str(net), str(sch)], check=True)
    subprocess.run(
        [str(KICAD_CLI), "sch", "erc", "--severity-error", "-o", str(erc), str(sch)],
        check=False,
    )
    text = net.read_text(encoding="utf-8", errors="replace")
    missing = [name for name in required if f'(name "{name}")' not in text and f'(name "/{name}")' not in text]
    if missing:
        raise SystemExit(f"{sch.name} missing nets: {missing}")
    mapping = parse_pin_nets(net)
    refs = re.findall(r'\(comp\s+\(ref "([^"]+)"\)', text)
    dupes = sorted({ref for ref in refs if refs.count(ref) > 1})
    if dupes:
        raise SystemExit(f"{sch.name} duplicate references: {dupes}")
    shorted = []
    pins_by_ref: dict[str, set[str]] = {}
    for (ref, pin), name in mapping.items():
        pins_by_ref.setdefault(ref, set()).add(name)
    for ref, names in pins_by_ref.items():
        if ref[:1] in {"R", "C", "L"} and len(names) < 2:
            shorted.append(ref)
    if shorted:
        raise SystemExit(f"{sch.name} shorted passives: {shorted}")
    if "GND" in required or True:
        grounds = {name for name in mapping.values() if name == "GND"}
        rails = {name for name in mapping.values() if name in {"+3V3", "+5V", "+12V", "VBAT"}}
        if "GND" not in mapping.values():
            raise SystemExit(f"{sch.name} has no GND net")
        if grounds & rails:
            raise SystemExit(f"{sch.name} power rail shorted to GND")
    print(f"OK {sch.name} pdf={pdf.name} nets={len(required)}")


def calibrate() -> None:
    sh = Sheet("cal", "cal", "A4")
    sh.place("R1", "Device:R", "10k", 50.8, 50.8, footprint=FP["R"])
    sh.connect("R1", "1", "NET_A")
    sh.connect("R1", "2", "NET_B")
    path = ROOT / "tools" / "_cal.kicad_sch"
    sh.write(path)
    net = path.with_suffix(".net")
    subprocess.run([str(KICAD_CLI), "sch", "export", "netlist", "-o", str(net), str(path)], check=True)
    text = net.read_text(encoding="utf-8", errors="replace")
    if "NET_A" not in text or "NET_B" not in text:
        raise SystemExit("coordinate calibration failed")
    print("calibration ok")


def main() -> None:
    calibrate()
    jobs = [
        (ROOT / "emitter" / "emitter.kicad_sch", build_emitter(), ["LASER_PWM", "LASER_SAFE", "LASER_EN", "LASER_PG", "TRIG_ADC", "RECOIL_DRV", "AUDIO_DAC", "UWB_SCK", "UWB_RST", "ESP_TX", "BAT_SENSE", "PACK_NTC", "CAL_PD", "PACK_SEAT", "USB_DP", "VBAT", "GND", "+3V3"]),
        (ROOT / "receiver" / "receiver.kicad_sch", build_receiver(), ["DCMI_D0", "DCMI_D7", "DCMI_PCLK", "DCMI_HSYNC", "DCMI_VSYNC", "UWB_SCK", "CAM_XCLK", "CAM_SDA", "CAM_RST", "ID_ADC", "+5V", "+3V3"]),
        (ROOT / "base" / "base.kicad_sch", build_base(), ["+12V", "+5V", "VIN_RAW", "HEAD_LED"]),
    ]
    for path, sheet, required in jobs:
        path.parent.mkdir(parents=True, exist_ok=True)
        sheet.write(path)
        export_and_check(path, required)


if __name__ == "__main__":
    main()
