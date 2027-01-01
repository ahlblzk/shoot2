// AIM10 trigger test board placement. Board frame: mm from outline top-left, x right, y down.
// Front of the board for the trigger fixture is the RIGHT edge (Hall toward the magnet).
// Blue Pill USB toward the TOP; pin 1 of J1/J2 is the USB end. Row spacing 15.24 mm is typical, not measured.
import { writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(fileURLToPath(import.meta.url));

const J1 = [12.0, 12.0];
const ROW = 15.24; // Blue Pill header row spacing, typical, not measured
const parts = {
  H1: [4.0, 4.0, 0],
  H2: [76.0, 4.0, 0],
  H3: [4.0, 68.0, 0],
  H4: [76.0, 68.0, 0],
  J1: [J1[0], J1[1], 0],
  J2: [J1[0] + ROW, J1[1], 0],
  U1: [73.0, 16.0, 0],
  C1: [67.2, 14.0, 90],
  R1: [67.2, 19.5, 90],
  C2: [67.2, 24.0, 90],
  JP1: [58.0, 14.0, 0],
  J3: [74.0, 30.0, 0],
  U2: [50.0, 40.0, 0],
  C3: [43.5, 36.0, 0],
  C4: [56.5, 33.5, 0],
  C5: [50.0, 50.5, 0],
  J4: [74.0, 50.0, 0],
  J5: [38.0, 46.0, 0],
};

writeFileSync(join(root, "placement.json"), JSON.stringify({ parts }, null, 2));
console.log("wrote placement.json", Object.keys(parts).length, "parts");
