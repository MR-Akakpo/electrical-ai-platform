// Reader of building models (IFC): run with `npm test` (Node 22 strips the types).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { ifcRows, parseStep, readIfcLoads } from "../components/ifc-import.ts";

const sample = readFileSync(new URL("./fixtures/sample-electrical.ifc", import.meta.url), "utf8");

test("strings, escapes and typed values are decoded", () => {
  const db = parseStep(sample);
  assert.equal(db.get(30).args[2], "TD Réserve");
  assert.equal(db.get(48).args[3], "Ligne 'cuisine'");
  assert.deepEqual(db.get(80).args[2], { type: "IFCPOWERMEASURE", value: 36 });
});

test("loads, boards, powers and their origin", () => {
  const { loads, boards } = readIfcLoads(sample);
  assert.deepEqual(boards, ["TGBT", "TD Réserve"]);
  const by = Object.fromEntries(loads.map((l) => [l.name, l]));
  assert.deepEqual(Object.keys(by), ["L-01", "PC-01", "FOUR-01", "P-01"]); // P-02 has no power: left out
  assert.equal(by["L-01"].power_w, 36);
  assert.equal(by["L-01"].power_factor, 0.95);
  assert.equal(by["L-01"].phases, 1);
  assert.equal(by["L-01"].lighting, true);
  assert.equal(by["PC-01"].power_w, 3500); // bounded value: upper bound
  assert.equal(by["PC-01"].power_source, "Pset_ElectricalDeviceCommon.Power");
  assert.equal(by["FOUR-01"].power_w, 7200); // the instance overrides its type (6000 W)
  assert.equal(by["FOUR-01"].phases, 3); // from the type
  assert.equal(by["P-01"].power_w, 4000); // "(kW)" in the property name
  assert.equal(by["P-01"].power_factor, null); // never assumed
  assert.equal(by["P-01"].phases, null);
});

test("board by circuit or port, length along right angles in metres", () => {
  const by = Object.fromEntries(readIfcLoads(sample).loads.map((l) => [l.name, l]));
  assert.equal(by["L-01"].board, "TD Réserve"); // circuit TD1-C1
  assert.equal(by["P-01"].board, "TGBT"); // port connection
  // Storey rotated 90° about z: the pump at local (0, 20, -2) m is 20 m along -x
  // from the board at local (0, 0, 1.5) m: 20 + 0 + 3.5.
  assert.equal(by["P-01"].length_m, 23.5);
  assert.equal(by["L-01"].length_m, 8.2); // 4 + 3 + 1.2
  assert.equal(by["FOUR-01"].length_m, 6.6); // 5 + 1 + 0.6
});

test("rows for the load-list import", () => {
  const rows = ifcRows(sample, { source: "Propriété IFC lue", estimated: "(estimée)" });
  assert.equal(rows[0][3], "Puissance (W)");
  assert.deepEqual(rows[1].slice(0, 8), ["L-01", "Luminaire bureau", "TD Réserve", "36", "0.95", "1", "8.2", "Éclairage"]);
});
