/** List of protective devices of the study (part of the study archive):
 * one row per device with its catalogue reference, then the quantity of each
 * identical device, ready for the bill of materials. Type-only imports, so
 * the module also runs in the unit tests. */

import type { DossierText } from "./dossier";
import type { ProjectResult, ProjectState } from "./project-model";

const csvOf = (rows: string[][], locale: string) => {
  const sep = locale === "en" ? "," : ";";
  const quote = (cell: string) => (cell.includes(sep) || /["\n]/.test(cell) ? `"${cell.replace(/"/g, '""')}"` : cell);
  return "\ufeff" + rows.map((r) => r.map(quote).join(sep)).join("\r\n");
};

/** One row per protective device, then the quantities per identical device. */
export function devicesCsv(state: ProjectState, result: ProjectResult, locale: string, t: Pick<DossierText, "devicesHeader" | "devicesSummaryHeader" | "mcb" | "adjustable">): string {
  const decimal = locale === "en" ? "." : ",";
  const num = (v: number | null | undefined, digits = 1) => (v === null || v === undefined ? "" : v.toFixed(digits).replace(".", decimal));
  const phasesOf = new Map(state.items.map((i) => [i.name.trim(), i.kind === "load" ? i.phases : 3]));
  const rows: string[][] = [];
  const groups = new Map<string, { row: string[]; count: number }>();
  for (const e of result.elements) {
    const d = e.device;
    if (!d) continue;
    const kind = d.kind === "mcb" ? t.mcb : t.adjustable;
    const setting = d.kind === "mcb" ? `${d.curve ?? ""}${d.rating_a}` : `Ir ${num(d.rating_a, 0)} A, Im ${num(d.magnetic_setting_a, 0)} A`;
    const poles = phasesOf.get(e.name) === 1 ? "1P+N" : "3P / 4P";
    const ref = e.reference;
    const needed = num(d.breaking_capacity_needed_a ? d.breaking_capacity_needed_a / 1000 : null);
    rows.push([e.name, e.parent ?? "", kind, setting, poles, needed, ref?.manufacturer ?? "", ref?.reference ?? "", num(ref?.breaking_capacity_ka ?? null)]);
    const key = [kind, setting, poles, ref?.manufacturer ?? "", ref?.reference ?? ""].join("|");
    const group = groups.get(key) ?? { row: [kind, setting, poles, ref?.manufacturer ?? "", ref?.reference ?? ""], count: 0 };
    group.count += 1;
    groups.set(key, group);
  }
  const summary = [...groups.values()].map((g) => [...g.row, String(g.count)]);
  return csvOf([t.devicesHeader, ...rows, [], t.devicesSummaryHeader, ...summary], locale);
}
