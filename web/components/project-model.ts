import type { CatalogueEntry } from "./catalogue-import";
import type { ImportedLoad } from "./load-import";

/** Project model of the single-line editor: what the engineer enters, how it is
 * stored, sent to the API, pasted from a spreadsheet and exported. */

export type Laying = {
  method: string;
  conductor_material: "copper" | "aluminium";
  insulation: "PVC" | "XLPE" | "EPR";
  ambient_temperature_c: number;
  circuits_in_group: number;
  grouping_arrangement: string | null;
  third_harmonic_percent?: number | null;
};

/** Arc flash study of a board (IEEE 1584-2018 model): the engineer's data.
 * An empty clearing time is derived by the engine where IEC 60898-1 bounds it. */
export type ArcFlashData = {
  electrodes: "VCB" | "VCBB" | "HCB" | "VOA" | "HOA";
  gap_mm: number;
  working_distance_mm: number;
  arc_duration_ms: number | null;
  reduced_arc_duration_ms: number | null;
  width_mm: number | null;
  height_mm: number | null;
  depth_mm: number | null;
};

/** Typical gap and working distance by equipment, where the two free
 * libraries (jgrimard/arc-flash-calculator, sramharack/OpenArcs) agree; of
 * 455 and 457.2 mm the shorter distance, the safer one, is kept. Enclosure
 * sizes disagree between them and are left to the engineer. */
export const ARC_PRESETS = {
  switchgear: { gap_mm: 32, working_distance_mm: 609.6 },
  panel: { gap_mm: 25, working_distance_mm: 455 },
  junction: { gap_mm: 13, working_distance_mm: 455 },
} as const;

export const ARC_DEFAULT: ArcFlashData = {
  electrodes: "VCB",
  ...ARC_PRESETS.panel,
  arc_duration_ms: null,
  reduced_arc_duration_ms: null,
  width_mm: null,
  height_mm: null,
  depth_mm: null,
};

export type ArcFlashResult = {
  incident_energy_cal_cm2: number;
  flash_boundary_mm: number;
  arcing_current_ka: number;
  reduced_arcing_current_ka: number;
  energy_at_arcing_current_cal_cm2: number;
  energy_at_reduced_current_cal_cm2: number | null;
  governing_case: "arcing" | "reduced";
  enclosure_factor: number;
  ik_case: "max" | "min";
  arc_duration_ms: number;
  reduced_arc_duration_ms: number | null;
  durations_derived: boolean;
  provenance: string;
};

export type BoardItem = {
  id: string;
  kind: "board";
  name: string;
  parent: string | null; // board id, null: fed from the transformer
  length_m: number;
  laying: Laying;
  diversity_factor: number;
  curve: "B" | "C" | "D";
  rated_current_a: number | null;
  magnetic_setting_a: number | null;
  section_mm2: number | null;
  parallel_cables?: number | null;
  arc_flash?: ArcFlashData | null;
};

export type LoadItem = {
  id: string;
  kind: "load";
  name: string;
  board: string; // board id
  power_kw: number;
  power_factor: number;
  phases: 1 | 3;
  length_m: number;
  use: string;
  laying: Laying;
  utilisation_factor: number;
  curve: "B" | "C" | "D";
  rated_current_a: number | null;
  section_mm2: number | null;
  parallel_cables?: number | null;
  phase?: "L1" | "L2" | "L3" | null; // single-phase loads; null: chosen by the platform
  starting_current_ratio?: number | null;
  starting_power_factor?: number | null;
  starting_drop_limit_percent?: number | null;
  // NF C 15-100 dwellings (part 7-771): circuit type and number of points
  dwelling_circuit?: string | null;
  points?: number | null;
};

export type Item = BoardItem | LoadItem;

export type Supply = {
  kva: number;
  ukr: number;
  losses_w: number;
  mv_kv: number;
  mv_sc_max_ka: number;
  mv_sc_min_ka: number;
  lv_v: number;
  earthing: "TN" | "TT" | "IT";
  installation_type: string;
  rcd_ma: number | null;
  ra_ohm: number | null;
  target_pf?: number | null;
  generator?: GeneratorData | null; // backup supply
  ups?: UpsData | null; // inverter-fed board
  standard?: ProjectStandard; // absent: IEC 60364
  transformers?: number; // identical units in parallel (absent: 1)
  transformers_min?: number | null; // fewest left in service (null: all)
};

export type ProjectStandard = "iec" | "nf_c_15_100";

/** Backup generator set, from its data sheet: the sustained short-circuit
 * current is entered as a multiple of its rated current (excitation system). */
export type GeneratorData = { board: string; kva: number; ik_multiple: number; xd_percent: number | null };

/** UPS on battery, from its data sheet: the inverter's fault current limit as
 * a multiple of its rated current, and how long it holds it. Nothing assumed:
 * the UPS is sent to the engine only once its power and limit are given. */
export type UpsData = { board: string; kva: number | null; ik_multiple: number | null; hold_ms: number | null };

/** Nominal LV voltage the engine works with (Supply.nominal_voltage_v). */
export const NOMINAL_LV_V = 400;

/** The engineer's catalogue of devices travels with the project, so that a
 * revision recomputes with the references it was designed with. */
export type ProjectState = { version: 1; supply: Supply; items: Item[]; catalogue?: CatalogueEntry[] };

export type Check = { key: string; value: string; requirement: string; compliant: boolean };
export type Device = {
  kind: string;
  rating_a: number;
  trip_current_a: number;
  curve: string | null;
  magnetic_setting_a: number | null;
  breaking_capacity_needed_a: number | null;
};
export type ElementResult = {
  name: string;
  kind: "board" | "load";
  parent: string | null;
  compliant: boolean;
  refused: string | null;
  refused_translations?: Partial<Record<string, string>>;
  ib_a: number | null;
  device: Device | null;
  section_mm2: number | null; // per cable
  parallel: number; // cables in parallel
  pe_mm2: number | null; // per cable
  iz_a: number | null;
  length_m: number;
  drop_percent: number | null;
  drop_from_origin_percent: number | null;
  drop_limit_percent: number | null;
  max_length_m: number | null;
  starting_drop_percent: number | null;
  short_circuit_max_length_m: number | null;
  selectivity: { upstream: string; method: string; limit_a: number; total: boolean } | null;
  ik3_max_a: number | null;
  ik3_min_a: number | null;
  ik3_motors_a?: number | null; // boards: share of the maximum fed by the motors
  phase?: string | null; // single-phase loads
  phase_assigned?: boolean;
  phase_currents_a?: [number, number, number] | null; // boards
  neutral_current_a?: number | null;
  active_kw?: number | null; // boards, after diversity
  reactive_kvar?: number | null;
  apparent_kva?: number | null;
  arc_flash?: ArcFlashResult | null; // boards
  arc_flash_refused?: string | null;
  arc_flash_refused_translations?: Partial<Record<string, string>>;
  backup_ik3_min_a?: number | null;
  ups_ik_min_a?: number | null;
  reference?: { manufacturer: string; reference: string; breaking_capacity_ka: number } | null;
  checks: Check[];
  corrections: { key: string; params: Record<string, string> }[];
  unchecked: string[];
};
export type Source = { document: string; edition: string; locator: string; note?: string | null };
export type Summary = {
  active_kw: number;
  reactive_kvar: number;
  apparent_kva: number;
  power_factor: number;
  transformer_loading_percent: number;
  transformer_rating_needed_kva: number | null;
  transformers?: number;
  transformers_in_service?: number;
  compensation_kvar: number | null;
  resonance_order: number | null;
};
export type ProjectResult = { compliant: boolean; summary: Summary | null; elements: ElementResult[]; sources: Source[] };

/** The governing maximum length: short circuit or, in TN, fault protection. */
export function governingLength(e: ElementResult | undefined): number | null {
  const values = [e?.max_length_m, e?.short_circuit_max_length_m].filter((v): v is number => typeof v === "number");
  return values.length ? Math.min(...values) : null;
}

export const METHODS = ["A1", "A2", "B1", "B2", "C", "D1", "D2", "E", "F", "G"];
export const PRIVATE_SUPPLY = "B: supplied from a private LV supply";
export const STORAGE_KEY = "project-v1";

let counter = 0;
export function newId(prefix: string): string {
  counter += 1;
  return `${prefix}-${Date.now().toString(36)}-${counter}`;
}

export function laying(method: string, insulation: Laying["insulation"] = "PVC"): Laying {
  return {
    method,
    conductor_material: "copper",
    insulation,
    ambient_temperature_c: 30,
    circuits_in_group: 1,
    grouping_arrangement: null,
  };
}

export function board(name: string, parent: string | null, length: number, lay: Laying, ks = 1): BoardItem {
  return {
    id: newId("b"),
    kind: "board",
    name,
    parent,
    length_m: length,
    laying: lay,
    diversity_factor: ks,
    curve: "C",
    rated_current_a: null,
    magnetic_setting_a: null,
    section_mm2: null,
  };
}

export function load(
  name: string,
  boardId: string,
  kw: number,
  pf: number,
  phases: 1 | 3,
  length: number,
  lay: Laying,
  use = "other uses",
): LoadItem {
  return {
    id: newId("l"),
    kind: "load",
    name,
    board: boardId,
    power_kw: kw,
    power_factor: pf,
    phases,
    length_m: length,
    use,
    laying: lay,
    utilisation_factor: 1,
    curve: "C",
    rated_current_a: null,
    section_mm2: null,
  };
}

export const DEFAULT_SUPPLY: Supply = {
  kva: 630,
  ukr: 4,
  losses_w: 6500,
  mv_kv: 20,
  mv_sc_max_ka: 14.4,
  mv_sc_min_ka: 11.5,
  lv_v: 410,
  earthing: "TN",
  installation_type: PRIVATE_SUPPLY,
  rcd_ma: null,
  ra_ohm: null,
};

export function exampleProject(): ProjectState {
  const tgbt = board("TGBT", null, 10, laying("E", "XLPE"));
  const offices = board("TD Bureaux", tgbt.id, 40, laying("C"), 0.8);
  const workshop = board("TD Atelier", tgbt.id, 60, laying("E", "XLPE"), 0.8);
  return {
    version: 1,
    supply: { ...DEFAULT_SUPPLY },
    items: [
      tgbt,
      offices,
      workshop,
      load("Éclairage bureaux", offices.id, 2, 0.9, 1, 30, laying("B1"), "lighting"),
      load("Prises bureaux", offices.id, 3.5, 0.9, 1, 25, laying("B1")),
      load("Climatisation", offices.id, 7, 0.85, 3, 35, laying("C")),
      load("Tour d'usinage", workshop.id, 15, 0.85, 3, 40, laying("C")),
      load("Compresseur", workshop.id, 22, 0.85, 3, 30, laying("C")),
      load("Pompe de relevage", tgbt.id, 30, 0.85, 3, 250, laying("C")),
    ],
  };
}

export function blankProject(): ProjectState {
  const tgbt = board("TGBT", null, 10, laying("E", "XLPE"));
  return {
    version: 1,
    supply: { ...DEFAULT_SUPPLY },
    items: [tgbt, load("Départ 1", tgbt.id, 3, 0.9, 1, 20, laying("B1"))],
  };
}

/** Typical loads: starting values the engineer adapts, never normative data. */
export const TYPICAL_LOADS: { key: string; kw: number; pf: number; phases: 1 | 3; use: string; method: string }[] = [
  { key: "lighting", kw: 1, pf: 0.9, phases: 1, use: "lighting", method: "B1" },
  { key: "sockets", kw: 3.5, pf: 0.9, phases: 1, use: "other uses", method: "B1" },
  { key: "water_heater", kw: 3, pf: 1, phases: 1, use: "other uses", method: "B1" },
  { key: "cooking", kw: 6, pf: 1, phases: 1, use: "other uses", method: "B1" },
  { key: "air_conditioning", kw: 7, pf: 0.85, phases: 3, use: "other uses", method: "C" },
  { key: "motor", kw: 15, pf: 0.85, phases: 3, use: "other uses", method: "C" },
  { key: "ev_7kw", kw: 7.4, pf: 1, phases: 1, use: "other uses", method: "C" },
  { key: "ev_22kw", kw: 22, pf: 1, phases: 3, use: "other uses", method: "C" },
];

export function boards(state: ProjectState): BoardItem[] {
  return state.items.filter((i): i is BoardItem => i.kind === "board");
}

export function loads(state: ProjectState): LoadItem[] {
  return state.items.filter((i): i is LoadItem => i.kind === "load");
}

export function childrenOf(state: ProjectState, boardId: string | null): Item[] {
  return state.items.filter((i) => (i.kind === "board" ? i.parent === boardId : boardId !== null && i.board === boardId));
}

export function descendants(state: ProjectState, boardId: string): Set<string> {
  const found = new Set<string>();
  const visit = (id: string) => {
    for (const child of childrenOf(state, id)) {
      found.add(child.id);
      if (child.kind === "board") visit(child.id);
    }
  };
  visit(boardId);
  return found;
}

export function duplicateName(state: ProjectState): string | null {
  const seen = new Set<string>();
  for (const item of state.items) {
    const key = item.name.trim();
    if (seen.has(key)) return key;
    seen.add(key);
  }
  return null;
}

export function uniqueName(state: ProjectState, base: string): string {
  const names = new Set(state.items.map((i) => i.name));
  if (!names.has(base)) return base;
  for (let n = 2; ; n += 1) {
    const candidate = `${base} (${n})`;
    if (!names.has(candidate)) return candidate;
  }
}

function layingPayload(l: Laying, threePhase: boolean) {
  return {
    ...l,
    grouping_arrangement: l.grouping_arrangement,
    third_harmonic_percent: threePhase && !["F", "G"].includes(l.method) ? (l.third_harmonic_percent ?? null) : null,
  };
}

export function payload(state: ProjectState) {
  const s = state.supply;
  const nameOf = new Map(state.items.map((i) => [i.id, i.name.trim()]));
  return {
    supply: {
      feeder_voltage_v: s.mv_kv * 1000,
      feeder_sc_max_a: s.mv_sc_max_ka * 1000,
      feeder_sc_min_a: s.mv_sc_min_ka * 1000,
      transformer_power_va: s.kva * 1000,
      transformer_lv_voltage_v: s.lv_v,
      transformer_ukr_percent: s.ukr,
      transformer_losses_w: s.losses_w,
    },
    boards: boards(state).map((b) => ({
      name: b.name.trim(),
      parent: b.parent ? nameOf.get(b.parent) : null,
      length_m: b.length_m,
      laying: layingPayload(b.laying, true),
      diversity_factor: b.diversity_factor,
      curve: b.curve,
      rated_current_a: b.rated_current_a,
      magnetic_setting_a: b.magnetic_setting_a,
      section_mm2: b.section_mm2,
      parallel_cables: b.parallel_cables ?? null,
      arc_flash: b.arc_flash
        ? {
            electrodes: b.arc_flash.electrodes,
            gap_mm: b.arc_flash.gap_mm,
            working_distance_mm: b.arc_flash.working_distance_mm,
            arc_duration_ms: b.arc_flash.arc_duration_ms,
            reduced_arc_duration_ms: b.arc_flash.reduced_arc_duration_ms,
            enclosure_width_mm: b.arc_flash.width_mm,
            enclosure_height_mm: b.arc_flash.height_mm,
            enclosure_depth_mm: b.arc_flash.depth_mm,
          }
        : null,
    })),
    loads: loads(state).map((l) => ({
      name: l.name.trim(),
      board: nameOf.get(l.board),
      power_w: l.power_kw * 1000,
      power_factor: l.power_factor,
      phases: l.phases,
      length_m: l.length_m,
      use: l.use,
      laying: layingPayload(l.laying, l.phases === 3),
      utilisation_factor: l.utilisation_factor,
      curve: l.curve,
      rated_current_a: l.rated_current_a,
      section_mm2: l.section_mm2,
      parallel_cables: l.parallel_cables ?? null,
      phase: l.phases === 1 ? (l.phase ?? null) : null,
      starting_current_ratio: l.starting_current_ratio ?? null,
      starting_power_factor: l.starting_current_ratio ? (l.starting_power_factor ?? null) : null,
      starting_drop_limit_percent: l.starting_current_ratio ? (l.starting_drop_limit_percent ?? null) : null,
      dwelling_circuit: s.standard === "nf_c_15_100" ? (l.dwelling_circuit ?? null) : null,
      points: s.standard === "nf_c_15_100" && l.dwelling_circuit ? (l.points ?? null) : null,
    })),
    installation_type: s.installation_type,
    earthing: s.earthing,
    rcd_residual_current_a: s.earthing === "TT" && s.rcd_ma ? s.rcd_ma / 1000 : null,
    earth_resistance_ohm: s.earthing === "TT" ? s.ra_ohm : null,
    target_power_factor: s.target_pf ?? null,
    ups:
      s.ups && s.ups.kva && s.ups.ik_multiple && nameOf.get(s.ups.board)
        ? {
            board: nameOf.get(s.ups.board),
            rated_power_va: s.ups.kva * 1000,
            sc_current_a: (s.ups.ik_multiple * s.ups.kva * 1000) / (Math.sqrt(3) * NOMINAL_LV_V),
            sc_duration_ms: s.ups.hold_ms,
          }
        : null,
    standard: s.standard ?? "iec",
    catalogue: state.catalogue ?? [],
    transformers: s.transformers ?? 1,
    transformers_min_in_service: (s.transformers ?? 1) > 1 ? (s.transformers_min ?? null) : null,
    generator:
      s.generator && nameOf.get(s.generator.board)
        ? {
            board: nameOf.get(s.generator.board),
            rated_power_va: s.generator.kva * 1000,
            sustained_sc_current_a: (s.generator.ik_multiple * s.generator.kva * 1000) / (Math.sqrt(3) * NOMINAL_LV_V),
            subtransient_reactance_percent: s.generator.xd_percent,
          }
        : null,
  };
}

export function isProjectState(value: unknown): value is ProjectState {
  if (!value || typeof value !== "object") return false;
  const v = value as Partial<ProjectState>;
  return v.version === 1 && !!v.supply && Array.isArray(v.items) && v.items.every((i) => i && (i.kind === "board" || i.kind === "load"));
}

/**
 * Adds loads read from a spreadsheet (see load-import.ts). Unknown boards are
 * created, fed from the first main board, with a length left at 0 m for the
 * engineer to fill. A name already used gets a suffix " (2)", " (3)"...
 */
export function importLoads(state: ProjectState, imported: readonly ImportedLoad[]): ProjectState {
  const items = [...state.items];
  const main = items.find((i): i is BoardItem => i.kind === "board" && i.parent === null);
  if (!main) return state;
  for (const row of imported) {
    let target = items.find((i): i is BoardItem => i.kind === "board" && i.name === row.board);
    if (!target) {
      target = board(row.board, main.id, 0, laying("C"));
      items.push(target);
    }
    const method = row.method && METHODS.includes(row.method) ? row.method : row.phases === 1 ? "B1" : "C";
    const names = new Set(items.map((i) => i.name));
    let unique = row.name;
    for (let n = 2; names.has(unique); n += 1) unique = `${row.name} (${n})`;
    const item = load(unique, target.id, row.power_kw, row.power_factor, row.phases, row.length_m, laying(method), row.lighting ? "lighting" : "other uses");
    items.push(row.utilisation_factor ? { ...item, utilisation_factor: row.utilisation_factor } : item);
  }
  return { ...state, items };
}

/** "2 × 240" for cables in parallel, the section alone otherwise. */
export function times(parallel: number | undefined, value: string): string {
  return parallel && parallel > 1 ? `${parallel} × ${value}` : value;
}

/** Cable schedule as CSV for a spreadsheet (semicolons and decimal commas in French). */
export function scheduleCsv(state: ProjectState, result: ProjectResult, locale: string, header: string[]): string {
  const decimal = locale === "en" ? "." : ",";
  const sep = locale === "en" ? "," : ";";
  const num = (v: number | null | undefined, digits = 1) => (v === null || v === undefined ? "" : v.toFixed(digits).replace(".", decimal));
  const byName = new Map(result.elements.map((e) => [e.name, e]));
  const rows = state.items.map((item) => {
    const e = byName.get(item.name.trim());
    const d = e?.device;
    return [
      item.name,
      e?.parent ?? "",
      num(e?.ib_a),
      d ? (d.kind === "mcb" ? `${d.curve}${d.rating_a}` : `Ir ${d.rating_a}`) : "",
      num(d?.breaking_capacity_needed_a ? d.breaking_capacity_needed_a / 1000 : null),
      item.laying.method,
      item.laying.conductor_material === "copper" ? "Cu" : "Al",
      item.laying.insulation,
      e && e.parallel > 1 ? `${e.parallel} x ${num(e.section_mm2, 1)}` : num(e?.section_mm2, 1),
      e && e.parallel > 1 ? `${e.parallel} x ${num(e.pe_mm2, 1)}` : num(e?.pe_mm2, 1),
      num(e?.iz_a),
      num(item.length_m, 0),
      num(e?.drop_percent, 2),
      num(e?.drop_from_origin_percent, 2),
      num(governingLength(e), 0),
      e ? (e.refused ? "refused" : e.compliant ? "OK" : "NOK") : "",
      e?.phase ?? (item.kind === "load" && item.phases === 3 ? "L1-L2-L3" : ""),
    ];
  });
  const quote = (cell: string) => (cell.includes(sep) || /["\n]/.test(cell) ? `"${cell.replace(/"/g, '""')}"` : cell);
  return "\ufeff" + [header, ...rows].map((r) => r.map(quote).join(sep)).join("\r\n");
}

export type QuantityRow = {
  material: "copper" | "aluminium";
  insulation: string;
  phases: 1 | 3;
  section_mm2: number;
  pe_mm2: number | null;
  circuits: number; // departures
  cables: number; // cables, parallel ones counted
  length_m: number; // total cable length, parallel cables counted
};

/** Bill of quantities: total length per cable type, from the sized diagram
 * (refused departures left out). Lengths are the entered route lengths,
 * without any allowance for slack or terminations. */
export function billOfQuantities(state: ProjectState, result: ProjectResult): QuantityRow[] {
  const byName = new Map(result.elements.map((e) => [e.name, e]));
  const rows = new Map<string, QuantityRow>();
  for (const item of state.items) {
    const e = byName.get(item.name.trim());
    if (!e || e.refused || e.section_mm2 === null || item.length_m <= 0) continue;
    const phases: 1 | 3 = item.kind === "load" ? item.phases : 3;
    const material = item.laying.conductor_material;
    const key = [material, item.laying.insulation, phases, e.section_mm2, e.pe_mm2].join("|");
    const row = rows.get(key) ?? {
      material,
      insulation: item.laying.insulation,
      phases,
      section_mm2: e.section_mm2,
      pe_mm2: e.pe_mm2,
      circuits: 0,
      cables: 0,
      length_m: 0,
    };
    row.circuits += 1;
    row.cables += e.parallel;
    row.length_m += e.parallel * item.length_m;
    rows.set(key, row);
  }
  return [...rows.values()].sort(
    (a, b) => a.material.localeCompare(b.material) || a.phases - b.phases || a.section_mm2 - b.section_mm2 || a.insulation.localeCompare(b.insulation),
  );
}

/** Bill of quantities as CSV, in the same spreadsheet conventions as the schedule. */
export function quantitiesCsv(rows: QuantityRow[], locale: string, header: string[], phaseLabel: (phases: 1 | 3) => string): string {
  const decimal = locale === "en" ? "." : ",";
  const sep = locale === "en" ? "," : ";";
  const num = (v: number | null, digits = 1) => (v === null ? "" : v.toFixed(digits).replace(".", decimal));
  const lines = rows.map((r) => [
    r.material === "copper" ? "Cu" : "Al",
    r.insulation,
    phaseLabel(r.phases),
    num(r.section_mm2),
    num(r.pe_mm2),
    String(r.circuits),
    String(r.cables),
    num(r.length_m, 0),
  ]);
  return "\ufeff" + [header, ...lines].map((r) => r.join(sep)).join("\r\n");
}
