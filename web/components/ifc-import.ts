/** Reading the loads of a building model (IFC, ISO 10303-21 text) into the
 * rows of the load-list import, so that the engineer reviews them in the same
 * preview before anything is added.
 *
 * What the model states is taken; nothing else is assumed:
 * - loads: electrical terminals (appliances, light fixtures, outlets,
 *   motors) and any distribution element that carries a power property;
 * - boards: IfcElectricDistributionBoard (IFC4) and IfcElectricDistributionPoint (IFC2x3);
 * - board of a load: the circuit or system they are both assigned to
 *   (IfcRelAssignsToGroup), or a direct port connection (IfcRelConnectsPorts);
 * - power: Pset_ElectricalDeviceCommon NominalPowerConsumption, then Power
 *   (its upper bound), then a property named after power with a power
 *   measure or a W / kW unit in its name; the property used is shown;
 * - cos φ and phases: Pset_ElectricalDeviceCommon PowerFactor, NumberOfPoles
 *   or RatedVoltage; left empty otherwise, for the engineer to fill;
 * - length: the right-angled route between the device and its board
 *   (|Δx| + |Δy| + |Δz| from their placements), a minimum without any
 *   allowance for the actual cable route, flagged as an estimate.
 */

type Value = string | number | boolean | null | Ref | Typed | Value[] | Enum;
type Ref = { ref: number };
type Typed = { type: string; value: Value };
type Enum = { enum: string };
type Entity = { type: string; args: Value[] };

const isRef = (v: Value): v is Ref => typeof v === "object" && v !== null && !Array.isArray(v) && "ref" in v;
const isTyped = (v: Value): v is Typed => typeof v === "object" && v !== null && !Array.isArray(v) && "type" in v;
const isEnum = (v: Value): v is Enum => typeof v === "object" && v !== null && !Array.isArray(v) && "enum" in v;

/** ISO 10303-21 string escapes: '' and the \X2\...\X0\, \X\hh, \S\c encodings. */
function decodeString(raw: string): string {
  return raw
    .replace(/''/g, "'")
    .replace(/\\X2\\([0-9A-F]+)\\X0\\/gi, (_, hex: string) => String.fromCharCode(...(hex.match(/.{4}/g) ?? []).map((h) => parseInt(h, 16))))
    .replace(/\\X\\([0-9A-F]{2})/gi, (_, hex: string) => String.fromCharCode(parseInt(hex, 16)))
    .replace(/\\S\\(.)/g, (_, c: string) => String.fromCharCode(c.charCodeAt(0) + 128));
}

function parseArgs(text: string): Value[] {
  let i = 0;
  const skip = () => {
    while (i < text.length && /\s/.test(text[i])) i += 1;
  };
  const value = (): Value => {
    skip();
    const ch = text[i];
    if (ch === "'") {
      let j = i + 1;
      let out = "";
      while (j < text.length) {
        if (text[j] === "'" && text[j + 1] === "'") {
          out += "''";
          j += 2;
        } else if (text[j] === "'") break;
        else out += text[j++];
      }
      i = j + 1;
      return decodeString(out);
    }
    if (ch === "(") {
      i += 1;
      const list: Value[] = [];
      skip();
      if (text[i] === ")") {
        i += 1;
        return list;
      }
      for (;;) {
        list.push(value());
        skip();
        if (text[i] === ",") i += 1;
        else {
          i += 1; // ")"
          return list;
        }
      }
    }
    if (ch === "#") {
      const m = /^#(\d+)/.exec(text.slice(i));
      i += m ? m[0].length : 1;
      return { ref: m ? Number(m[1]) : -1 };
    }
    if (ch === "$" || ch === "*") {
      i += 1;
      return null;
    }
    if (ch === ".") {
      const m = /^\.([A-Z0-9_]+)\./i.exec(text.slice(i));
      i += m ? m[0].length : 1;
      const e = m ? m[1].toUpperCase() : "";
      return e === "T" ? true : e === "F" ? false : e === "U" ? null : { enum: e };
    }
    const typed = /^([A-Z][A-Z0-9_]*)\s*\(/i.exec(text.slice(i));
    if (typed) {
      i += typed[0].length - 1;
      const inner = value() as Value[];
      return { type: typed[1].toUpperCase(), value: inner.length === 1 ? inner[0] : inner };
    }
    const num = /^[-+]?(\d+\.?\d*|\.\d+)(E[-+]?\d+)?/i.exec(text.slice(i));
    if (num) {
      i += num[0].length;
      return Number(num[0]);
    }
    i += 1;
    return null;
  };
  const top = value();
  return Array.isArray(top) ? top : [];
}

export function parseStep(text: string): Map<number, Entity> {
  const data = text.indexOf("DATA;");
  const body = data >= 0 ? text.slice(data + 5) : text;
  const entities = new Map<number, Entity>();
  // Statements end with ";" outside strings.
  let start = 0;
  let quoted = false;
  for (let i = 0; i < body.length; i += 1) {
    const ch = body[i];
    if (ch === "'") quoted = !quoted;
    else if (!quoted && ch === "/" && body[i + 1] === "*") {
      // A comment: dropped with what precedes it in the statement buffer.
      const end = body.indexOf("*/", i + 2);
      i = end < 0 ? body.length : end + 1;
      if (!body.slice(start, i).replace(/\/\*[\s\S]*?(\*\/|$)/g, "").trim()) start = i + 1;
    } else if (ch === ";" && !quoted) {
      const statement = body.slice(start, i).replace(/\/\*[\s\S]*?\*\//g, "").trim();
      start = i + 1;
      const m = /^#(\d+)\s*=\s*([A-Z][A-Z0-9_]*)\s*(\([\s\S]*\))$/i.exec(statement);
      if (m) entities.set(Number(m[1]), { type: m[2].toUpperCase(), args: parseArgs(m[3]) });
    }
  }
  return entities;
}

const LOAD_TYPES = new Set(["IFCELECTRICAPPLIANCE", "IFCLIGHTFIXTURE", "IFCOUTLET", "IFCELECTRICMOTOR"]);
const BOARD_TYPES = new Set(["IFCELECTRICDISTRIBUTIONBOARD", "IFCELECTRICDISTRIBUTIONPOINT"]);
// Distribution elements that may carry a power property (IFC4 and IFC2x3).
const DISTRIBUTION_TYPES =
  /^IFC(FLOWTERMINAL|ENERGYCONVERSIONDEVICE|FLOWMOVINGDEVICE|UNITARYEQUIPMENT|FAN|PUMP|COMPRESSOR|CHILLER|BOILER|COIL|AIRTERMINALBOX|HUMIDIFIER|COOLINGTOWER|CONDENSER|EVAPORATIVECOOLER|HEATEXCHANGER|SPACEHEATER|ELECTRICGENERATOR|AUDIOVISUALAPPLIANCE|COMMUNICATIONSAPPLIANCE|SANITARYTERMINAL|TRANSPORTELEMENT|FLOWSTORAGEDEVICE|ELECTRICFLOWSTORAGEDEVICE)$/;

type Props = Map<string, { pset: string; value: Value; unitName: string | null }>;

export type IfcLoad = {
  name: string;
  label: string;
  board: string;
  power_w: number | null;
  power_source: string;
  power_factor: number | null;
  phases: 1 | 3 | null;
  length_m: number | null;
  lighting: boolean;
};

const CLASS_LABEL: Record<string, string> = {
  IFCELECTRICAPPLIANCE: "Appareil électrique",
  IFCLIGHTFIXTURE: "Luminaire",
  IFCOUTLET: "Prise",
  IFCELECTRICMOTOR: "Moteur",
};

export function readIfcLoads(text: string): { loads: IfcLoad[]; boards: string[] } {
  const db = parseStep(text);
  const get = (v: Value) => (isRef(v) ? db.get(v.ref) : undefined);
  const str = (v: Value) => (typeof v === "string" ? v : "");

  // Units: length and power prefixes (IFCSIUNIT(*, .LENGTHUNIT., .MILLI., .METRE.)).
  const PREFIX: Record<string, number> = { MILLI: 1e-3, CENTI: 1e-2, DECI: 0.1, KILO: 1e3, MEGA: 1e6 };
  let lengthScale = 1;
  let powerScale = 1;
  for (const e of db.values()) {
    if (e.type !== "IFCSIUNIT") continue;
    const kind = isEnum(e.args[1]) ? e.args[1].enum : "";
    const prefix = isEnum(e.args[2]) ? (PREFIX[e.args[2].enum] ?? 1) : 1;
    if (kind === "LENGTHUNIT") lengthScale = prefix;
    if (kind === "POWERUNIT") powerScale = prefix;
  }

  // Property sets of each object, instance values overriding the type's.
  const props = new Map<number, Props>();
  const addPset = (target: number, psetId: number) => {
    const pset = db.get(psetId);
    if (!pset || pset.type !== "IFCPROPERTYSET") return;
    const into = props.get(target) ?? new Map();
    for (const p of (pset.args[4] as Value[]) ?? []) {
      const prop = get(p);
      if (!prop) continue;
      const name = str(prop.args[0]);
      if (prop.type === "IFCPROPERTYSINGLEVALUE") {
        into.set(name, { pset: str(pset.args[2]), value: prop.args[2], unitName: null });
      } else if (prop.type === "IFCPROPERTYBOUNDEDVALUE") {
        // (Name, Description, UpperBoundValue, LowerBoundValue, Unit, SetPointValue)
        into.set(name, { pset: str(pset.args[2]), value: prop.args[5] ?? prop.args[2], unitName: null });
      }
    }
    props.set(target, into);
  };
  const typeOf = new Map<number, number>();
  for (const [, e] of db) {
    if (e.type === "IFCRELDEFINESBYTYPE") {
      const type = isRef(e.args[5]) ? e.args[5].ref : -1;
      for (const o of (e.args[4] as Value[]) ?? []) if (isRef(o)) typeOf.set(o.ref, type);
    }
  }
  for (const [id, e] of db) {
    if (/TYPE$/.test(e.type) && Array.isArray(e.args[5])) for (const p of e.args[5]) if (isRef(p)) addPset(id, p.ref);
  }
  for (const [, e] of db) {
    if (e.type === "IFCRELDEFINESBYPROPERTIES" && isRef(e.args[5])) {
      for (const o of (e.args[4] as Value[]) ?? []) if (isRef(o)) addPset(o.ref, (e.args[5] as Ref).ref);
    }
  }
  const propsOf = (id: number): Props => {
    const merged: Props = new Map(props.get(typeOf.get(id) ?? -1) ?? []);
    for (const [k, v] of props.get(id) ?? []) merged.set(k, v);
    return merged;
  };
  const num = (v: Value | undefined): number | null => {
    if (typeof v === "number") return v;
    if (v && isTyped(v) && typeof v.value === "number") return v.value;
    return null;
  };

  // Placements: absolute position of each product (IfcLocalPlacement chain).
  type M = { o: number[]; x: number[]; y: number[]; z: number[] };
  const cross = (a: number[], b: number[]) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const unit = (a: number[]) => {
    const n = Math.hypot(...a) || 1;
    return a.map((x) => x / n);
  };
  const coords = (v: Value): number[] => {
    const e = get(v);
    const c = ((e?.args[0] as Value[]) ?? []).map((x) => (typeof x === "number" ? x : 0));
    return [c[0] ?? 0, c[1] ?? 0, c[2] ?? 0];
  };
  const memo = new Map<number, M>();
  const placement = (id: number, depth = 0): M => {
    const cached = memo.get(id);
    if (cached) return cached;
    const identity: M = { o: [0, 0, 0], x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] };
    const e = db.get(id);
    if (!e || e.type !== "IFCLOCALPLACEMENT" || depth > 50) return identity;
    const parent = isRef(e.args[0]) ? placement(e.args[0].ref, depth + 1) : identity;
    const axis = get(e.args[1]);
    let local = identity;
    if (axis && (axis.type === "IFCAXIS2PLACEMENT3D" || axis.type === "IFCAXIS2PLACEMENT2D")) {
      const o = coords(axis.args[0]);
      const z = axis.type === "IFCAXIS2PLACEMENT3D" && axis.args[1] ? unit(coords(axis.args[1])) : [0, 0, 1];
      const ref = axis.type === "IFCAXIS2PLACEMENT3D" ? axis.args[2] : axis.args[1];
      const x0 = ref ? unit(coords(ref)) : [1, 0, 0];
      const y = unit(cross(z, x0));
      const x = cross(y, z);
      local = { o, x, y, z };
    }
    const apply = (v: number[]) => [0, 1, 2].map((k) => parent.x[k] * v[0] + parent.y[k] * v[1] + parent.z[k] * v[2]);
    const o = apply(local.o).map((c, k) => c + parent.o[k]);
    const result = { o, x: apply(local.x), y: apply(local.y), z: apply(local.z) };
    memo.set(id, result);
    return result;
  };
  const position = (id: number): number[] | null => {
    const e = db.get(id);
    const p = e && isRef(e.args[5]) ? e.args[5].ref : null;
    return p === null ? null : placement(p).o.map((c) => c * lengthScale);
  };

  // Boards and loads.
  const boards = new Map<number, string>();
  const candidates: number[] = [];
  for (const [id, e] of db) {
    if (BOARD_TYPES.has(e.type)) boards.set(id, str(e.args[2]) || str(e.args[7]) || `#${id}`);
    else if (LOAD_TYPES.has(e.type) || DISTRIBUTION_TYPES.test(e.type)) candidates.push(id);
  }

  // Board of each load: shared group, or a port connection to a board's port.
  const boardOf = new Map<number, number>();
  for (const [, e] of db) {
    if (e.type !== "IFCRELASSIGNSTOGROUP") continue;
    const members = ((e.args[4] as Value[]) ?? []).filter(isRef).map((r) => r.ref);
    const inGroup = members.filter((m) => boards.has(m));
    if (inGroup.length === 1) for (const m of members) if (!boards.has(m)) boardOf.set(m, inGroup[0]);
  }
  const hostOfPort = new Map<number, number>();
  for (const [, e] of db) {
    if (e.type === "IFCRELNESTS" && isRef(e.args[4])) {
      for (const p of (e.args[5] as Value[]) ?? []) if (isRef(p)) hostOfPort.set(p.ref, (e.args[4] as Ref).ref);
    }
    if (e.type === "IFCRELCONNECTSPORTTOELEMENT" && isRef(e.args[4]) && isRef(e.args[5])) hostOfPort.set(e.args[4].ref, e.args[5].ref);
  }
  for (const [, e] of db) {
    if (e.type !== "IFCRELCONNECTSPORTS" || !isRef(e.args[4]) || !isRef(e.args[5])) continue;
    const a = hostOfPort.get(e.args[4].ref);
    const b = hostOfPort.get(e.args[5].ref);
    if (a === undefined || b === undefined) continue;
    if (boards.has(a) && !boards.has(b) && !boardOf.has(b)) boardOf.set(b, a);
    if (boards.has(b) && !boards.has(a) && !boardOf.has(a)) boardOf.set(a, b);
  }

  const POWER_NAME = /power|puissance|potencia|leistung|electricalinput|load|charge/i;
  const loads: IfcLoad[] = [];
  for (const id of candidates) {
    const e = db.get(id) as Entity;
    const p = propsOf(id);
    let power: number | null = null;
    let source = "";
    const take = (key: string, value: Value, factor: number) => {
      const n = num(value);
      if (n !== null && n > 0 && power === null) {
        power = n * factor;
        source = `${p.get(key)?.pset ?? ""}.${key}`;
      }
    };
    const common = (key: string) => p.get(key)?.pset === "Pset_ElectricalDeviceCommon";
    for (const key of ["NominalPowerConsumption", "Power"]) {
      const entry = p.get(key);
      if (entry && common(key)) take(key, entry.value, powerScale);
    }
    for (const [key, entry] of p) {
      if (power !== null || !POWER_NAME.test(key)) continue;
      const v = entry.value;
      if (v && isTyped(v) && v.type === "IFCPOWERMEASURE") take(key, v, powerScale);
      else if (/(^|[^a-z])kw($|[^a-z])/i.test(key)) take(key, v, 1000);
      else if (/(^|[^a-z])w($|[^a-z])/i.test(key)) take(key, v, 1);
    }
    const isLoadClass = LOAD_TYPES.has(e.type);
    if (!isLoadClass && power === null) continue; // a pump without an electrical power is not a load here
    const pf = num(p.get("PowerFactor")?.value);
    const poles = num(p.get("NumberOfPoles")?.value);
    const voltage = num(p.get("RatedVoltage")?.value);
    const phases: 1 | 3 | null = poles === 1 ? 1 : poles === 3 || poles === 4 ? 3 : voltage !== null && voltage >= 220 && voltage <= 240 ? 1 : voltage !== null && voltage >= 380 && voltage <= 415 ? 3 : null;
    const boardId = boardOf.get(id);
    let length: number | null = null;
    if (boardId !== undefined) {
      const a = position(id);
      const b = position(boardId);
      if (a && b) length = Math.ceil((Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2])) * 10) / 10;
      if (length !== null && length <= 0) length = null;
    }
    loads.push({
      name: str(e.args[7]) || str(e.args[2]) || `#${id}`,
      label: str(e.args[7]) && str(e.args[2]) && str(e.args[7]) !== str(e.args[2]) ? str(e.args[2]) : (CLASS_LABEL[e.type] ?? str(e.args[4])),
      board: boardId !== undefined ? (boards.get(boardId) ?? "") : "",
      power_w: power,
      power_source: source,
      power_factor: pf !== null && pf > 0 && pf <= 1 ? pf : null,
      phases,
      length_m: length,
      lighting: e.type === "IFCLIGHTFIXTURE",
    });
  }
  return { loads, boards: [...boards.values()] };
}

const fmt = (n: number | null, digits = 3) => (n === null ? "" : String(Math.round(n * 10 ** digits) / 10 ** digits));

/** The loads as rows of the load-list import (header first). */
export function ifcRows(text: string, labels: { source: string; estimated: string }): string[][] {
  const { loads } = readIfcLoads(text);
  return [
    ["Repère", "Désignation", "Tableau", "Puissance (W)", "cos φ", "Phases", `Longueur (m) ${labels.estimated}`, "Usage", labels.source],
    ...loads.map((l) => [
      l.name,
      l.label,
      l.board,
      fmt(l.power_w, 1),
      fmt(l.power_factor),
      l.phases === null ? "" : String(l.phases),
      fmt(l.length_m, 1),
      l.lighting ? "Éclairage" : "",
      l.power_source,
    ]),
  ];
}
