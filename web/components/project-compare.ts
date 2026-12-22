/** Comparison of the study with a previous revision (a saved project file):
 * circuits added, removed or changed, what the engineer changed and what it
 * did to the results (device, section, voltage drop, fault level, compliance). */

import type { Locale } from "@/i18n/messages";
import { VALUES, pick } from "@/i18n/tools";

import type { ElementResult, Item, ProjectResult, ProjectState } from "./project-model";

export type Baseline = { label: string; state: ProjectState; result: ProjectResult | null };

export type FieldChange = { key: string; before: string; after: string };

export type ItemChange = {
  name: string;
  kind: "board" | "load";
  change: "added" | "removed" | "changed";
  inputs: FieldChange[];
  results: FieldChange[];
};

export type Comparison = { supply: FieldChange[]; items: ItemChange[] };

function num(value: number | null | undefined, locale: Locale, digits = 2): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "–";
  return new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(value);
}

function parentName(state: ProjectState, item: Item): string {
  const id = item.kind === "board" ? item.parent : item.board;
  return state.items.find((i) => i.id === id)?.name.trim() ?? "";
}

function inputsOf(state: ProjectState, item: Item, locale: Locale): Record<string, string> {
  const common: Record<string, string> = {
    parent: parentName(state, item) || "–",
    length: `${num(item.length_m, locale)} m`,
    method: item.laying.method,
    material: item.laying.conductor_material,
    insulation: item.laying.insulation,
    curve: item.curve,
    imposedRating: item.rated_current_a ? `${num(item.rated_current_a, locale)} A` : "–",
    imposedSection: item.section_mm2 ? `${num(item.section_mm2, locale)} mm²` : "–",
  };
  if (item.kind === "board") return { ...common, diversity: num(item.diversity_factor, locale) };
  return {
    ...common,
    power: `${num(item.power_kw, locale, 3)} kW`,
    powerFactor: num(item.power_factor, locale),
    phases: String(item.phases),
    utilisation: num(item.utilisation_factor, locale),
    ...(item.dwelling_circuit
      ? { dwelling: pick(VALUES[item.dwelling_circuit], locale) ?? item.dwelling_circuit, points: item.points ? String(item.points) : "–" }
      : {}),
  };
}

function resultsOf(e: ElementResult | undefined, locale: Locale): Record<string, string> {
  if (!e) return {};
  if (e.refused) return { status: "refused" };
  const d = e.device;
  const device = d ? (d.kind === "mcb" ? `${d.curve ?? ""}${num(d.rating_a, locale, 0)} A` : `Ir ${num(d.rating_a, locale, 0)} A`) : "–";
  const n = e.parallel > 1 ? `${e.parallel} × ` : "";
  const out: Record<string, string> = {
    status: e.compliant ? "compliant" : "notCompliant",
    device,
    section: `${n}${num(e.section_mm2, locale)} mm²`,
    drop: `${num(e.drop_from_origin_percent, locale, 1)} %`, // 0.1 % steps: no noise from tiny shifts
  };
  if (e.ik3_max_a) out.ik = `${num(e.ik3_max_a / 1000, locale, 1)} kA`;
  if (e.arc_flash) out.arc = `${num(e.arc_flash.incident_energy_cal_cm2, locale, 1)} cal/cm²`;
  return out;
}

function diff(before: Record<string, string>, after: Record<string, string>): FieldChange[] {
  const keys = [...new Set([...Object.keys(before), ...Object.keys(after)])];
  return keys.filter((k) => (before[k] ?? "–") !== (after[k] ?? "–")).map((k) => ({ key: k, before: before[k] ?? "–", after: after[k] ?? "–" }));
}

export function compareProjects(baseline: Baseline, state: ProjectState, result: ProjectResult | null, locale: Locale): Comparison {
  const s0 = baseline.state.supply;
  const s1 = state.supply;
  const supplyOf = (s: typeof s0) => ({
    transformer: `${(s.transformers ?? 1) > 1 ? `${s.transformers} × ` : ""}${num(s.kva, locale, 0)} kVA${(s.transformers ?? 1) > 1 ? ` (min. ${s.transformers_min ?? s.transformers})` : ""}`,
    ukr: `${num(s.ukr, locale)} %`,
    lvVoltage: `${num(s.lv_v, locale, 0)} V`,
    earthing: s.earthing,
    standard: s.standard === "nf_c_15_100" ? "NF C 15-100" : "IEC 60364",
    ups: s.ups?.kva && s.ups.ik_multiple ? `${num(s.ups.kva, locale)} kVA, ${num(s.ups.ik_multiple, locale)} In` : "–",
    mvFault: `${num(s.mv_sc_max_ka, locale)} / ${num(s.mv_sc_min_ka, locale)} kA`,
  });
  const before = new Map(baseline.state.items.map((i) => [i.name.trim(), i]));
  const after = new Map(state.items.map((i) => [i.name.trim(), i]));
  const r0 = new Map((baseline.result?.elements ?? []).map((e) => [e.name, e]));
  const r1 = new Map((result?.elements ?? []).map((e) => [e.name, e]));
  const items: ItemChange[] = [];
  for (const [name, item] of after) {
    const old = before.get(name);
    if (!old) {
      items.push({ name, kind: item.kind, change: "added", inputs: [], results: diff({}, resultsOf(r1.get(name), locale)) });
      continue;
    }
    const inputs = old.kind === item.kind ? diff(inputsOf(baseline.state, old, locale), inputsOf(state, item, locale)) : [];
    const results = diff(resultsOf(r0.get(name), locale), resultsOf(r1.get(name), locale));
    if (inputs.length || results.length) items.push({ name, kind: item.kind, change: "changed", inputs, results });
  }
  for (const [name, item] of before) {
    if (!after.has(name)) items.push({ name, kind: item.kind, change: "removed", inputs: [], results: [] });
  }
  const order = { added: 0, removed: 1, changed: 2 };
  items.sort((a, b) => order[a.change] - order[b.change]);
  return { supply: diff(supplyOf(s0), supplyOf(s1)), items };
}
