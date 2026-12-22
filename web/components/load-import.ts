/** Import of a load list (bilan de puissance) from any spreadsheet: columns are
 * recognised by their headers, in French, English or Spanish, and units are
 * converted. A value that cannot be read with certainty is never guessed: the
 * row is flagged and left out until the engineer corrects it. */

import { ifcRows } from "./ifc-import";

export type ColumnField =
  | "name"
  | "label"
  | "board"
  | "power"
  | "pf"
  | "phases"
  | "voltage"
  | "length"
  | "use"
  | "method"
  | "ku"
  | "quantity";

export const COLUMN_FIELDS: readonly ColumnField[] = [
  "name",
  "label",
  "board",
  "power",
  "pf",
  "phases",
  "voltage",
  "length",
  "use",
  "method",
  "ku",
  "quantity",
];

export type PowerUnit = "W" | "kW" | "VA" | "kVA";
export const POWER_UNITS: readonly PowerUnit[] = ["W", "kW", "VA", "kVA"];

export type Mapping = {
  headerRow: number | null; // index of the header row; null: no header (fixed column order)
  columns: Partial<Record<ColumnField, number>>;
  powerUnit: PowerUnit | null; // null: not stated in the header
  unitPower: boolean; // the power column is per unit, to multiply by the quantity
};

export type Issue =
  | "noName"
  | "noBoard"
  | "noPower"
  | "powerUnit"
  | "noPf"
  | "badPf"
  | "kvaNeedsPf"
  | "noPhases"
  | "badPhases"
  | "noLength"
  | "badKu"
  | "badQuantity";

export type ImportedLoad = {
  name: string;
  board: string;
  power_kw: number;
  power_factor: number;
  phases: 1 | 3;
  length_m: number;
  lighting: boolean;
  method: string | null;
  utilisation_factor: number | null;
};

export type PreviewRow = { line: number; cells: string[]; issues: Issue[]; load: ImportedLoad | null };

const strip = (s: string) =>
  s
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[_\-./]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();

/** Header patterns, tried in this order (a column takes the first field it
 * matches that is still free). Patterns run on the header without accents. */
const PATTERNS: [ColumnField, RegExp][] = [
  ["pf", /\bcos\b|cosphi|cos ?φ|facteur de puissance|power factor|\bpf\b|\bfp\b|factor de potencia/],
  ["ku", /\bku\b|utilisation|utilization|utilizacion/],
  ["quantity", /\bqte\b|\bqty\b|quantite|quantity|cantidad|\bnombre\b|\bnb\b/],
  ["phases", /phase|\bph\b|fases|\bmono\b|\btri\b/],
  ["voltage", /tension|voltage|\bu\b|^v$|\(v\)/],
  ["power", /puissance|power|potencia|\bp\b|\bpu\b|\bpn\b|\bkw\b|\bkva\b|\bw\b|\bva\b/],
  ["length", /longueur|length|longitud|distance|\blong\b|\bl\b/],
  ["board", /tableau|armoire|coffret|board|panel|cuadro|\btd\b|alimente|origine/],
  ["method", /\bpose\b|mode de pose|methode|method|metodo|installation/],
  ["use", /usage|\btype\b|nature|\buse\b|\buso\b|categorie|category/],
  ["name", /repere|\btag\b|\bref\b|reference|circuit|depart|\bnom\b|name|\bid\b/],
  ["label", /designation|libelle|description|recepteur|equipement|denominacion|receptor|equipment|\bitem\b/],
];

function unitOf(header: string): PowerUnit | null {
  const h = strip(header);
  if (/\bkva\b/.test(h)) return "kVA";
  if (/\bva\b/.test(h)) return "VA";
  if (/\bkw\b/.test(h)) return "kW";
  if (/\bw\b/.test(h)) return "W";
  return null;
}

function matchHeaders(row: string[]): Mapping["columns"] {
  const columns: Mapping["columns"] = {};
  row.forEach((cell, index) => {
    const h = strip(cell);
    if (!h) return;
    for (const [field, pattern] of PATTERNS) {
      if (columns[field] === undefined && pattern.test(h)) {
        columns[field] = index;
        return;
      }
    }
  });
  return columns;
}

/** Finds the header row among the first rows and maps its columns. Without
 * one, the historical fixed order applies: tag, board, kW, cos φ, phases, m,
 * use, installation method. */
export function detectMapping(rows: string[][]): Mapping {
  let best: { row: number; columns: Mapping["columns"] } | null = null;
  rows.slice(0, 15).forEach((row, index) => {
    const columns = matchHeaders(row);
    const count = Object.keys(columns).length;
    if (columns.power !== undefined && count >= 3 && (!best || count > Object.keys(best.columns).length)) {
      best = { row: index, columns };
    }
  });
  if (best === null) {
    return {
      headerRow: null,
      columns: { name: 0, board: 1, power: 2, pf: 3, phases: 4, length: 5, use: 6, method: 7 },
      powerUnit: "kW",
      unitPower: false,
    };
  }
  const found = best as { row: number; columns: Mapping["columns"] };
  const powerHeader = rows[found.row][found.columns.power as number] ?? "";
  return {
    headerRow: found.row,
    columns: found.columns,
    powerUnit: unitOf(powerHeader),
    unitPower: /unitaire|\bunit\b|unitario|par unite|each/.test(strip(powerHeader)),
  };
}

export function parseNumber(text: string | undefined): number {
  if (text === undefined) return NaN;
  const t = text.trim().replace(/[\s\u00a0\u202f]/g, "");
  if (!t) return NaN;
  // "1.234,5" or "1,234.5" are ambiguous between locales: refused, not guessed.
  if (/[.,].*[.,]/.test(t)) return NaN;
  return Number(t.replace(",", "."));
}

function parsePhases(text: string | undefined): 1 | 3 | null {
  const t = strip(text ?? "");
  if (!t) return null;
  if (/^(3|tri|triphase|triphasique|three|three phase|3 ph|3ph|3~|3p|3p\+n|4p|trifasico|trifasica)$/.test(t)) return 3;
  if (/^(1|mono|monophase|single|single phase|1 ph|1ph|1~|1p|1p\+n|2p|ph\+n|monofasico|monofasica)$/.test(t)) return 1;
  return null;
}

function phasesFromVoltage(text: string | undefined): 1 | 3 | null {
  const v = parseNumber(text);
  if ([220, 230, 240].includes(v)) return 1;
  if ([380, 400, 415].includes(v)) return 3;
  return null;
}

const LIGHTING = /eclairage|lighting|alumbrado|luminaire|iluminacion/;

export function previewRows(rows: string[][], mapping: Mapping): PreviewRow[] {
  const start = mapping.headerRow === null ? 0 : mapping.headerRow + 1;
  const c = mapping.columns;
  const cell = (row: string[], field: ColumnField) => (c[field] === undefined ? undefined : (row[c[field] as number] ?? "").trim());
  const out: PreviewRow[] = [];
  rows.slice(start).forEach((row, offset) => {
    if (!row.some((x) => x.trim())) return;
    const issues: Issue[] = [];
    const name = [cell(row, "name"), cell(row, "label")].filter((x) => x).join(" ").trim();
    const boardName = cell(row, "board") ?? "";
    const rawPower = parseNumber(cell(row, "power"));
    const pfText = cell(row, "pf");
    const pf = parseNumber(pfText);
    const quantityText = cell(row, "quantity");
    const quantity = mapping.unitPower && quantityText ? parseNumber(quantityText) : 1;
    const phases = parsePhases(cell(row, "phases")) ?? phasesFromVoltage(cell(row, "voltage"));
    const length = parseNumber(cell(row, "length"));
    const kuText = cell(row, "ku");
    const ku = kuText ? parseNumber(kuText) : null;
    if (!name) issues.push("noName");
    if (!boardName) issues.push("noBoard");
    if (!(rawPower > 0)) issues.push("noPower");
    else if (mapping.powerUnit === null) issues.push("powerUnit");
    if (!pfText) issues.push(mapping.powerUnit === "kVA" || mapping.powerUnit === "VA" ? "kvaNeedsPf" : "noPf");
    else if (!(pf > 0 && pf <= 1)) issues.push("badPf");
    if (phases === null) issues.push(cell(row, "phases") || cell(row, "voltage") ? "badPhases" : "noPhases");
    if (!(length > 0)) issues.push("noLength");
    if (ku !== null && !(ku > 0 && ku <= 1)) issues.push("badKu");
    if (!(quantity >= 1) || !Number.isInteger(quantity)) issues.push("badQuantity");
    // Reject a repeated header or a totals line with nothing but a number.
    if (issues.length >= 4 && !(rawPower > 0 && name)) return;
    let load: ImportedLoad | null = null;
    if (issues.length === 0 && mapping.powerUnit !== null && phases !== null) {
      const scale = { W: 0.001, kW: 1, VA: 0.001, kVA: 1 }[mapping.powerUnit];
      const apparent = mapping.powerUnit === "VA" || mapping.powerUnit === "kVA";
      const kw = rawPower * quantity * scale * (apparent ? pf : 1);
      const method = (cell(row, "method") ?? "").toUpperCase();
      load = {
        name,
        board: boardName,
        power_kw: Math.round(kw * 1e6) / 1e6,
        power_factor: pf,
        phases,
        length_m: length,
        lighting: LIGHTING.test(strip(cell(row, "use") ?? "")) || LIGHTING.test(strip(name)),
        method: method || null,
        utilisation_factor: ku,
      };
    }
    out.push({ line: start + offset + 1, cells: row, issues, load });
  });
  return out;
}

// -- reading files

function splitDelimited(text: string): string[][] {
  const lines = text.replace(/^\ufeff/, "").split(/\r?\n/);
  const sample = lines.slice(0, 20).join("\n");
  const count = (d: string) => sample.split(d).length - 1;
  const delimiter = ["\t", ";", ","].reduce((a, b) => (count(b) > count(a) ? b : a), "\t");
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;
  const body = lines.join("\n");
  for (let i = 0; i < body.length; i += 1) {
    const ch = body[i];
    if (quoted) {
      if (ch === '"' && body[i + 1] === '"') {
        field += '"';
        i += 1;
      } else if (ch === '"') quoted = false;
      else field += ch;
    } else if (ch === '"' && field === "") quoted = true;
    else if (ch === delimiter) {
      row.push(field);
      field = "";
    } else if (ch === "\n") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else field += ch;
  }
  row.push(field);
  rows.push(row);
  while (rows.length && !rows[rows.length - 1].some((x) => x.trim())) rows.pop();
  return rows; // row i is line i + 1
}

/** Text pasted from a spreadsheet, or a CSV file (tab, semicolon or comma). */
export function parseDelimited(text: string): string[][] {
  return splitDelimited(text);
}

async function inflate(data: Uint8Array): Promise<Uint8Array> {
  const stream = new Blob([data as BlobPart]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

/** The files of a zip archive (enough for .xlsx: stored or deflated entries). */
export async function unzip(buffer: ArrayBuffer, wanted: (name: string) => boolean): Promise<Map<string, string>> {
  const view = new DataView(buffer);
  const bytes = new Uint8Array(buffer);
  let eocd = -1;
  for (let i = bytes.length - 22; i >= Math.max(0, bytes.length - 65_557); i -= 1) {
    if (view.getUint32(i, true) === 0x06054b50) {
      eocd = i;
      break;
    }
  }
  if (eocd < 0) throw new Error("zip");
  const entries = view.getUint16(eocd + 10, true);
  let offset = view.getUint32(eocd + 16, true);
  const files = new Map<string, string>();
  const decoder = new TextDecoder();
  for (let n = 0; n < entries; n += 1) {
    if (view.getUint32(offset, true) !== 0x02014b50) throw new Error("zip");
    const method = view.getUint16(offset + 10, true);
    const size = view.getUint32(offset + 20, true);
    const nameLength = view.getUint16(offset + 28, true);
    const extra = view.getUint16(offset + 30, true);
    const comment = view.getUint16(offset + 32, true);
    const local = view.getUint32(offset + 42, true);
    const name = decoder.decode(bytes.subarray(offset + 46, offset + 46 + nameLength));
    offset += 46 + nameLength + extra + comment;
    if (!wanted(name)) continue;
    const start = local + 30 + view.getUint16(local + 26, true) + view.getUint16(local + 28, true);
    const raw = bytes.subarray(start, start + size);
    if (method === 0) files.set(name, decoder.decode(raw));
    else if (method === 8) files.set(name, decoder.decode(await inflate(raw)));
    else throw new Error("zip");
  }
  return files;
}

function columnIndex(ref: string): number {
  let n = 0;
  for (const ch of ref.replace(/\d+$/, "")) n = n * 26 + (ch.charCodeAt(0) - 64);
  return n - 1;
}

/** First worksheet of an .xlsx file, as text cells (cached values of formulas). */
export async function readXlsx(buffer: ArrayBuffer): Promise<string[][]> {
  const files = await unzip(buffer, (n) => n === "xl/workbook.xml" || n === "xl/_rels/workbook.xml.rels" || n === "xl/sharedStrings.xml" || n.startsWith("xl/worksheets/sheet"));
  const parse = (xml: string | undefined) => (xml ? new DOMParser().parseFromString(xml, "application/xml") : null);
  const workbook = parse(files.get("xl/workbook.xml"));
  const rels = parse(files.get("xl/_rels/workbook.xml.rels"));
  const firstSheet = workbook?.getElementsByTagName("sheet")[0];
  const relId = firstSheet?.getAttribute("r:id") ?? firstSheet?.getAttributeNS("http://schemas.openxmlformats.org/officeDocument/2006/relationships", "id");
  const target = Array.from(rels?.getElementsByTagName("Relationship") ?? []).find((r) => r.getAttribute("Id") === relId)?.getAttribute("Target");
  const path = target ? `xl/${target.replace(/^\/?xl\//, "")}` : "xl/worksheets/sheet1.xml";
  const sheet = parse(files.get(path) ?? files.get("xl/worksheets/sheet1.xml"));
  if (!sheet) throw new Error("xlsx");
  const shared = Array.from(parse(files.get("xl/sharedStrings.xml"))?.getElementsByTagName("si") ?? []).map((si) =>
    Array.from(si.getElementsByTagName("t"))
      .map((t) => t.textContent ?? "")
      .join(""),
  );
  const rows: string[][] = [];
  for (const row of Array.from(sheet.getElementsByTagName("row"))) {
    const index = Number(row.getAttribute("r") ?? rows.length + 1) - 1;
    const cells: string[] = [];
    for (const c of Array.from(row.getElementsByTagName("c"))) {
      const type = c.getAttribute("t");
      const v = c.getElementsByTagName("v")[0]?.textContent ?? "";
      const text =
        type === "s"
          ? (shared[Number(v)] ?? "")
          : type === "inlineStr"
            ? Array.from(c.getElementsByTagName("t"))
                .map((t) => t.textContent ?? "")
                .join("")
            : v;
      cells[columnIndex(c.getAttribute("r") ?? "A1")] = text;
    }
    rows[index] = Array.from(cells, (x) => x ?? "");
  }
  return Array.from(rows, (r) => r ?? []); // row i is spreadsheet row i + 1
}

/** A spreadsheet, a CSV file or a building model (IFC, see ifc-import.ts). */
export async function readTableFile(file: File, ifcLabels: { source: string; estimated: string } = { source: "IFC", estimated: "(estimée)" }): Promise<string[][]> {
  if (/\.ifc$/i.test(file.name)) return ifcRows(await file.text(), ifcLabels);
  if (/\.xlsx$/i.test(file.name)) return readXlsx(await file.arrayBuffer());
  if (/\.xls$/i.test(file.name)) throw new Error("xls");
  return parseDelimited(await file.text());
}
