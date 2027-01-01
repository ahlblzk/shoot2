// AIM10 trigger test board schematic generator.
// Writes calls/10_schematic.json and build/design.json.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(fileURLToPath(import.meta.url));
const sch = join(root, "trigger-test.kicad_sch");
mkdirSync(join(root, "calls"), { recursive: true });
mkdirSync(join(root, "build"), { recursive: true });

const FP = {
  R: "Resistor_SMD:R_0805_2012Metric",
  C: "Capacitor_SMD:C_0805_2012Metric",
  C10U: "Capacitor_SMD:C_1206_3216Metric",
  SOT23: "Package_TO_SOT_SMD:SOT-23",
  SOIC16: "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
  SOCK20: "Connector_PinSocket_2.54mm:PinSocket_1x20_P2.54mm_Vertical",
  HDR3: "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
  HDR4: "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
  HDR8: "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical",
  MH: "MountingHole:MountingHole_2.2mm_M2",
};

const parts = [
  { symbol: "Connector_Generic:Conn_01x20", reference: "J1", value: "BP_LEFT", footprint: FP.SOCK20, position: { x: 40, y: 80 } },
  { symbol: "Connector_Generic:Conn_01x20", reference: "J2", value: "BP_RIGHT", footprint: FP.SOCK20, position: { x: 70, y: 80 } },
  { symbol: "Sensor_Magnetic:DRV5055A2xDBZxQ1", reference: "U1", value: "DRV5055A2", footprint: FP.SOT23, position: { x: 140, y: 40 } },
  { symbol: "Analog_ADC:HX711", reference: "U2", value: "HX711", footprint: FP.SOIC16, position: { x: 200, y: 90 } },
  { symbol: "Connector_Generic:Conn_01x03", reference: "J3", value: "HALL_EXT", footprint: FP.HDR3, position: { x: 140, y: 70 } },
  { symbol: "Connector_Generic:Conn_01x04", reference: "J4", value: "LOADCELL", footprint: FP.HDR4, position: { x: 250, y: 90 } },
  { symbol: "Connector_Generic:Conn_01x08", reference: "J5", value: "LOG", footprint: FP.HDR8, position: { x: 40, y: 150 } },
  { symbol: "Jumper:Jumper_3_Open", reference: "JP1", value: "HALL_SEL", footprint: FP.HDR3, position: { x: 165, y: 55 } },
  { symbol: "Device:R", reference: "R1", value: "1k", footprint: FP.R, position: { x: 175, y: 40 } },
  { symbol: "Device:C", reference: "C1", value: "100nF", footprint: FP.C, position: { x: 125, y: 40 } },
  { symbol: "Device:C", reference: "C2", value: "10nF", footprint: FP.C, position: { x: 190, y: 40 } },
  { symbol: "Device:C", reference: "C3", value: "100nF", footprint: FP.C, position: { x: 185, y: 70 } },
  { symbol: "Device:C", reference: "C4", value: "100nF", footprint: FP.C, position: { x: 185, y: 110 } },
  { symbol: "Device:C", reference: "C5", value: "10uF", footprint: FP.C10U, position: { x: 110, y: 120 } },
  { symbol: "Mechanical:MountingHole", reference: "H1", value: "M2", footprint: FP.MH, position: { x: 30, y: 180 } },
  { symbol: "Mechanical:MountingHole", reference: "H2", value: "M2", footprint: FP.MH, position: { x: 45, y: 180 } },
  { symbol: "Mechanical:MountingHole", reference: "H3", value: "M2", footprint: FP.MH, position: { x: 60, y: 180 } },
  { symbol: "Mechanical:MountingHole", reference: "H4", value: "M2", footprint: FP.MH, position: { x: 75, y: 180 } },
  { symbol: "power:PWR_FLAG", reference: "#FLG1", value: "PWR_FLAG", position: { x: 100, y: 150 } },
  { symbol: "power:PWR_FLAG", reference: "#FLG2", value: "PWR_FLAG", position: { x: 115, y: 150 } },
  { symbol: "power:PWR_FLAG", reference: "#FLG3", value: "PWR_FLAG", position: { x: 130, y: 150 } },
];

const connections = {
  J1: {
    5: "HALL_ADC",
    13: "HX_SCK",
    14: "HX_DOUT",
    18: "+3V3",
    19: "GND",
    20: "GND",
  },
  J2: {
    1: "+3V3",
    2: "GND",
    3: "+5V",
  },
  U1: { 1: "+3V3", 2: "HALL_ONBOARD", 3: "GND" },
  U2: {
    1: "+3V3",
    3: "+3V3",
    4: "GND",
    5: "GND",
    7: "LC_SN",
    8: "LC_SP",
    9: "GND",
    10: "GND",
    11: "HX_SCK",
    12: "HX_DOUT",
    14: "GND",
    15: "+3V3",
    16: "+3V3",
  },
  J3: { 1: "+3V3", 2: "HALL_EXT", 3: "GND" },
  J4: { 1: "+3V3", 2: "GND", 3: "LC_SP", 4: "LC_SN" },
  J5: {
    1: "+3V3",
    2: "GND",
    3: "HALL_ADC",
    4: "HX_DOUT",
    5: "HX_SCK",
    6: "+5V",
    7: "GND",
  },
  JP1: { 1: "HALL_ONBOARD", 2: "HALL_RAW", 3: "HALL_EXT" },
  R1: { 1: "HALL_RAW", 2: "HALL_ADC" },
  C1: { 1: "+3V3", 2: "GND" },
  C2: { 1: "HALL_ADC", 2: "GND" },
  C3: { 1: "+3V3", 2: "GND" },
  C4: { 1: "+3V3", 2: "GND" },
  C5: { 1: "+3V3", 2: "GND" },
  "#FLG1": { 1: "+3V3" },
  "#FLG2": { 1: "GND" },
  "#FLG3": { 1: "+5V" },
};

const noConnects = [];
for (const pin of [1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 15, 16, 17]) noConnects.push({ componentRef: "J1", pinNumber: String(pin) });
for (const pin of [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]) noConnects.push({ componentRef: "J2", pinNumber: String(pin) });
noConnects.push({ componentRef: "J5", pinNumber: "8" });
noConnects.push({ componentRef: "U2", pinNumber: "2" });
noConnects.push({ componentRef: "U2", pinNumber: "6" });
noConnects.push({ componentRef: "U2", pinNumber: "13" });

const nets = {};
for (const [ref, pins] of Object.entries(connections)) {
  for (const [pin, net] of Object.entries(pins)) {
    (nets[net] ||= []).push(`${ref}.${pin}`);
  }
}

const design = {
  nets,
  noConnects: noConnects.map((n) => ({ componentRef: n.componentRef, pinName: n.pinNumber })),
  pinmap: {
    J1: ["VBAT", "PC13", "PC14", "PC15", "PA0", "PA1", "PA2", "PA3", "PA4", "PA5", "PA6", "PA7", "PB0", "PB1", "PB10", "PB11", "NRST", "3V3", "GND", "GND"],
    J2: ["3V3", "GND", "5V", "PB9", "PB8", "PB7", "PB6", "PB5", "PB4", "PB3", "PA15", "PA12", "PA11", "PA10", "PA9", "PA8", "PB15", "PB14", "PB13", "PB12"],
    J5: ["3V3", "GND", "HALL_ADC", "HX_DOUT", "HX_SCK", "5V", "GND", "NC"],
  },
  parts: parts.map((p) => ({ ref: p.reference, value: p.value, footprint: p.footprint || "", symbol: p.symbol })),
};

const calls = [
  { name: "batch_add_components", arguments: { schematicPath: sch, components: parts } },
  { name: "batch_connect", arguments: { schematicPath: sch, connections, labelType: "global_label", stubLength: 2.54 } },
];
for (const nc of noConnects) {
  calls.push({ name: "add_no_connect", arguments: { schematicPath: sch, componentRef: nc.componentRef, pinNumber: nc.pinNumber } });
}
calls.push({ name: "save_project", arguments: {} });

writeFileSync(join(root, "calls", "10_schematic.json"), JSON.stringify(calls, null, 2));
writeFileSync(join(root, "build", "design.json"), JSON.stringify(design, null, 2));
console.log(`parts ${parts.length}, nets ${Object.keys(nets).length}, no-connects ${noConnects.length}`);
