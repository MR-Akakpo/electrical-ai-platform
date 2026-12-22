// The study archive: a valid ZIP that standard tools read back.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { crc32, zip } from "../components/zip.ts";

test("CRC-32 of a known string", () => {
  assert.equal(crc32(new TextEncoder().encode("123456789")), 0xcbf43926);
});

test("archive read back by unzip, UTF-8 names included", (t) => {
  const archive = zip([
    { name: "LISEZ-MOI.txt", content: "Dossier d'étude" },
    { name: "carnet-de-câbles.csv", content: "a;b\r\n1;2" },
  ]);
  const dir = mkdtempSync(join(tmpdir(), "zip-"));
  const file = join(dir, "dossier.zip");
  writeFileSync(file, archive);
  let listing;
  try {
    listing = execFileSync("unzip", ["-l", file], { encoding: "utf8" });
  } catch {
    t.skip("unzip not available");
    return;
  }
  assert.match(listing, /LISEZ-MOI\.txt/);
  assert.match(listing, /carnet-de-câbles\.csv/);
  assert.equal(execFileSync("unzip", ["-p", file, "LISEZ-MOI.txt"], { encoding: "utf8" }), "Dossier d'étude");
  execFileSync("unzip", ["-tq", file]); // CRCs checked
});

test("list of protective devices: one row per device, then quantities", async () => {
  const { devicesCsv } = await import("../components/device-list.ts");
  const t = { devicesHeader: ["h"], devicesSummaryHeader: ["s"], mcb: "MCB", adjustable: "ADJ" };
  const state = { items: [{ name: "A", kind: "load", phases: 1 }, { name: "B", kind: "load", phases: 1 }] };
  const device = { kind: "mcb", curve: "C", rating_a: 16, breaking_capacity_needed_a: 4500 };
  const result = {
    elements: [
      { name: "A", parent: "TD", device, reference: { manufacturer: "X", reference: "R16", breaking_capacity_ka: 6 } },
      { name: "B", parent: "TD", device, reference: { manufacturer: "X", reference: "R16", breaking_capacity_ka: 6 } },
      { name: "TD", parent: null, device: null },
    ],
  };
  const rows = devicesCsv(state, result, "fr", t).replace("\ufeff", "").split("\r\n");
  assert.deepEqual(rows, ["h", "A;TD;MCB;C16;1P+N;4,5;X;R16;6,0", "B;TD;MCB;C16;1P+N;4,5;X;R16;6,0", "", "s", "MCB;C16;1P+N;X;R16;2"]);
});
