/** Reading the engineer's catalogue of protective devices from a spreadsheet
 * (copied from the manufacturer's price list or data sheets). The platform
 * ships no reference: each row is the engineer's data, read strictly. A row
 * with a doubtful cell is flagged, never guessed. */

import { parseNumber } from "./load-import";

export type CatalogueEntry = {
  manufacturer: string;
  reference: string;
  kind: "mcb" | "adjustable";
  rating_a: number;
  breaking_capacity_ka: number;
  curve: "B" | "C" | "D" | null;
  poles: 1 | 2 | 3 | 4 | null;
  ir_min_a: number | null;
  ir_max_a: number | null;
};

export type CatalogueField = "manufacturer" | "reference" | "kind" | "rating" | "breaking" | "curve" | "poles" | "irMin" | "irMax";

export type CatalogueIssue = "reference" | "kind" | "rating" | "breaking" | "curve" | "poles" | "ir";

export type CatalogueRow = { line: number; entry: CatalogueEntry | null; issues: CatalogueIssue[] };

/** Column titles of the template, in its order. */
export const TEMPLATE_HEADERS = [
  "Fabricant",
  "Référence",
  "Type (modulaire ou réglable)",
  "Calibre In (A)",
  "Pouvoir de coupure (kA)",
  "Courbe (B, C, D)",
  "Pôles",
  "Ir min (A)",
  "Ir max (A)",
];

function strip(text: string): string {
  return text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[_\s]+/g, " ")
    .trim();
}

// Checked in this order: "Ir min" before "In", "pouvoir de coupure" before "pôles".
const PATTERNS: [CatalogueField, RegExp][] = [
  ["irMin", /\bir\b.*\bmin|reglage min|setting min/],
  ["irMax", /\bir\b.*\bmax|reglage max|setting max/],
  ["breaking", /pouvoir de coupure|\bpdc\b|\bicu\b|\bicn\b|breaking|poder de corte/],
  ["manufacturer", /fabricant|marque|manufacturer|brand|fabricante|marca/],
  ["reference", /reference|ref\b|article|part number|code/],
  ["kind", /\btype\b|tipo|kind|famille|gamme/],
  ["curve", /courbe|curve|curva|declencheur/],
  ["poles", /poles?\b|polos?\b|\bnb p/],
  ["rating", /calibre|\bin\b|rated current|rating|intensidad/],
];

export function detectColumns(rows: string[][]): { headerRow: number; columns: Partial<Record<CatalogueField, number>> } | null {
  let best: { headerRow: number; columns: Partial<Record<CatalogueField, number>> } | null = null;
  rows.slice(0, 15).forEach((row, index) => {
    const columns: Partial<Record<CatalogueField, number>> = {};
    row.forEach((cell, i) => {
      const h = strip(cell);
      if (!h) return;
      const hit = PATTERNS.find(([field, pattern]) => columns[field] === undefined && pattern.test(h));
      if (hit) columns[hit[0]] = i;
    });
    const n = Object.keys(columns).length;
    if (columns.reference !== undefined && columns.rating !== undefined && columns.breaking !== undefined) {
      if (!best || n > Object.keys(best.columns).length) best = { headerRow: index, columns };
    }
  });
  return best;
}

function kindOf(text: string): CatalogueEntry["kind"] | null {
  const t = strip(text);
  if (/^(mcb|modulaire|modular|miniature|disjoncteur modulaire|60898|iec 60898 1)$/.test(t)) return "mcb";
  if (/^(adjustable|reglable|regulable|mccb|acb|boitier moule|disjoncteur reglable|60947|iec 60947 2)$/.test(t)) return "adjustable";
  return null;
}

function polesOf(text: string): CatalogueEntry["poles"] | "bad" {
  const t = strip(text).replace(/\s/g, "");
  if (!t) return null;
  if (/^(1|1p|1p\+n|ph\+n|1\+n)$/.test(t)) return 1;
  if (/^(2|2p)$/.test(t)) return 2;
  if (/^(3|3p)$/.test(t)) return 3;
  if (/^(4|4p|3p\+n)$/.test(t)) return 4;
  return "bad";
}

export function readCatalogue(rows: string[][]): { rows: CatalogueRow[]; found: boolean } {
  const detected = detectColumns(rows);
  if (!detected) return { rows: [], found: false };
  const { headerRow, columns } = detected;
  const cell = (row: string[], field: CatalogueField) => (columns[field] === undefined ? "" : (row[columns[field] as number] ?? "").trim());
  const out: CatalogueRow[] = [];
  rows.forEach((row, index) => {
    if (index <= headerRow || row.every((c) => !c.trim())) return;
    const issues: CatalogueIssue[] = [];
    const reference = cell(row, "reference");
    if (!reference) issues.push("reference");
    const kind = kindOf(cell(row, "kind"));
    if (!kind) issues.push("kind");
    const rating = parseNumber(cell(row, "rating"));
    if (!(rating > 0)) issues.push("rating");
    const breaking = parseNumber(cell(row, "breaking"));
    if (!(breaking > 0 && breaking <= 200)) issues.push("breaking");
    const curveText = cell(row, "curve").toUpperCase();
    const curve = (["B", "C", "D"] as const).find((c) => c === curveText) ?? null;
    if (kind === "mcb" && !curve) issues.push("curve");
    const poles = polesOf(cell(row, "poles"));
    if (poles === "bad") issues.push("poles");
    const irMin = cell(row, "irMin") ? parseNumber(cell(row, "irMin")) : null;
    const irMax = cell(row, "irMax") ? parseNumber(cell(row, "irMax")) : null;
    if ((irMin !== null && !(irMin > 0)) || (irMax !== null && !(irMax > 0)) || (irMin !== null && irMax !== null && irMin > irMax)) issues.push("ir");
    out.push({
      line: index + 1,
      issues,
      entry: issues.length
        ? null
        : {
            manufacturer: cell(row, "manufacturer") || "–",
            reference,
            kind: kind as CatalogueEntry["kind"],
            rating_a: rating,
            breaking_capacity_ka: breaking,
            curve: kind === "mcb" ? curve : null,
            poles: poles as CatalogueEntry["poles"],
            ir_min_a: kind === "adjustable" ? irMin : null,
            ir_max_a: kind === "adjustable" ? irMax : null,
          },
    });
  });
  return { rows: out, found: true };
}

/** The template: headers only, so no value can be mistaken for real data. */
export function templateCsv(): string {
  return `${TEMPLATE_HEADERS.join(";")}\n`;
}
