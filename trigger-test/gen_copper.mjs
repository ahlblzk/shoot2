// Power copper for the trigger test board: net classes and GND pours on both layers.
// Board current ~20 mA; pours are for return path and analog quiet, not ampacity.
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(fileURLToPath(import.meta.url));
mkdirSync(join(root, "calls"), { recursive: true });

const calls = [
  {
    name: "create_netclass",
    arguments: {
      name: "Power",
      traceWidth: 0.4,
      clearance: 0.2,
      viaDiameter: 0.6,
      viaDrill: 0.3,
      nets: ["+3V3", "+5V", "GND", "/+3V3", "/+5V", "/GND"],
    },
  },
  {
    name: "create_netclass",
    arguments: {
      name: "Signal",
      traceWidth: 0.25,
      clearance: 0.2,
      viaDiameter: 0.6,
      viaDrill: 0.3,
      nets: [
        "HALL_ADC", "HALL_RAW", "HALL_ONBOARD", "HALL_EXT",
        "HX_SCK", "HX_DOUT", "LC_SP", "LC_SN",
        "/HALL_ADC", "/HALL_RAW", "/HALL_ONBOARD", "/HALL_EXT",
        "/HX_SCK", "/HX_DOUT", "/LC_SP", "/LC_SN",
      ],
    },
  },
  {
    name: "add_copper_pour",
    arguments: { layer: "F.Cu", net: "GND", clearance: 0.2, minWidth: 0.2, priority: 0, padConnection: "thermal" },
  },
  {
    name: "add_copper_pour",
    arguments: { layer: "B.Cu", net: "GND", clearance: 0.2, minWidth: 0.2, priority: 0, padConnection: "thermal" },
  },
];

writeFileSync(join(root, "calls", "50_copper.json"), JSON.stringify(calls, null, 2));
console.log("wrote calls/50_copper.json");
