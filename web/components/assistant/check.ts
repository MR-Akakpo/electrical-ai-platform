/** Control of what was read before the engineer sees it. A value counts as
 * "found" only if its passage is in the document, word for word, the value is
 * in that passage, and it reads without ambiguity as the expected quantity.
 * Otherwise it is shown as doubtful, or left empty, and the row waits for the
 * engineer. Number reading and unit conversion happen here, never in the AI. */

import type { Fact, LoadField, Reading } from "./protocol.ts";

export type Status = "found" | "doubtful" | "missing" | "edited";
export type Cell<T> = { value: T | null; status: Status; quote: string };

export type LoadRow = {
  id: number;
  name: string;
  board: Cell<string>;
  power_kw: Cell<number>; // of one circuit
  power_factor: Cell<number>;
  phases: Cell<1 | 3>;
  length_m: Cell<number>;
  utilisation_factor: Cell<number>; // optional: missing means 1
  circuits: Cell<number>; // optional: missing means 1
  detail: string; // "12 × 36 W" when the circuit feeds several appliances
  lighting: boolean;
  quote: string;
  keep: boolean;
};

export type BoardRow = {
  id: number;
  name: string;
  exists: boolean; // already in the open project: it is not created again
  parent: Cell<string>;
  length_m: Cell<number>;
  diversity_factor: Cell<number>; // optional: missing means 1
  quote: string;
};

export type Draft = {
  boards: BoardRow[];
  loads: LoadRow[];
  transformer_kva: Cell<number>;
  earthing: Cell<"TN" | "TT" | "IT">;
  questions: string[];
};

/** Same text whatever its spaces, apostrophes, dashes, case and accents. */
export function plain(s: string): string {
  return s
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[’‘`´]/g, "'")
    .replace(/[‐‑‒–—−]/g, "-")
    .replace(/[«»“”]/g, '"')
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}

/** True if `part` is in `whole` without cutting a word or a number: "5" is not in "25", nor in "2,5". */
export function contains(whole: string, part: string): boolean {
  if (!part) return false;
  for (let at = whole.indexOf(part); at >= 0; at = whole.indexOf(part, at + 1)) {
    const before = whole.slice(Math.max(0, at - 2), at);
    const after = whole.slice(at + part.length, at + part.length + 2);
    const digitFirst = /^\d/.test(part);
    const digitLast = /\d$/.test(part);
    const cutBefore = digitFirst ? /\d$|\d[.,]$/.test(before) : /^[a-z]/.test(part) && /[a-z]$/.test(before);
    const cutAfter = digitLast ? /^\d|^[.,]\d/.test(after) : /[a-z]$/.test(part) && /^[a-z]/.test(after);
    if (!cutBefore && !cutAfter) return true;
  }
  return false;
}

const WORDS: Record<string, number> = {
  un: 1, une: 1, deux: 2, trois: 3, quatre: 4, cinq: 5, six: 6, sept: 7, huit: 8, neuf: 9, dix: 10, onze: 11, douze: 12, quinze: 15, vingt: 20,
  one: 1, two: 2, three: 3, four: 4, five: 5, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, fifteen: 15, twenty: 20,
  uno: 1, una: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9, diez: 10, once: 11, doce: 12, quince: 15, veinte: 20,
}; // prettier-ignore

/** The number written in `value`; null if there is none, several, or if it is ambiguous. */
export function readNumber(value: string): number | null {
  const t = plain(value);
  if (t in WORDS) return WORDS[t];
  const found = t.match(/\d+(?: \d{3})*(?:[.,]\d+)*/g);
  if (!found || found.length !== 1) return null;
  const n = found[0].replace(/ /g, "");
  // "1.234,5" and "1,234.5" depend on the country. "2,500" may be 2.5 or 2500.
  if (/[.,].*[.,]/.test(n) || /^[1-9]\d{0,2}[.,]\d{3}$/.test(n)) return null;
  return Number(n.replace(",", "."));
}

type Unit = { kind: "W" | "VA"; scale: number };
const POWER: Record<string, Unit> = {
  w: { kind: "W", scale: 0.001 },
  kw: { kind: "W", scale: 1 },
  mw: { kind: "W", scale: 1000 },
  va: { kind: "VA", scale: 0.001 },
  kva: { kind: "VA", scale: 1 },
};

const missing = { value: null, status: "missing", quote: "" } as const;

function readPhases(fact: Fact<LoadField>): 1 | 3 | null {
  const t = plain(`${fact.value} ${fact.unit}`);
  const three = /\btri|three|\b3 ?(ph|~|p\b)|\b(380|400|415)\b/.test(t) || /^3 ?$/.test(t);
  const one = /\bmono|single|\b1 ?(ph|~|p\b)|\b(220|230|240)\b/.test(t) || /^1 ?$/.test(t);
  return three === one ? null : three ? 3 : 1; // "230/400 V" names both: not decided here
}

export function checkReading(reading: Reading, document: string, projectBoards: string[]): Draft {
  const whole = plain(document);

  /** The passage of a fact, if it is really in the document and holds the value. */
  function passage(fact: Fact<string>, itemQuote: string): string | null {
    const quote = fact.quote || itemQuote;
    const q = plain(quote);
    return q && whole.includes(q) && contains(q, plain(fact.value)) ? quote : null;
  }

  function cell<F extends string, T>(facts: Fact<F>[], field: F, itemQuote: string, read: (fact: Fact<F>) => T | null): Cell<T> {
    const candidates = facts.filter((f) => f.field === field);
    if (candidates.length === 0) return missing;
    const [fact] = candidates;
    const value = read(fact);
    const quote = passage(fact, itemQuote);
    if (value === null) return { value: null, status: "missing", quote: quote ?? "" };
    // Two values for one field contradict each other: the engineer chooses.
    return { value, status: quote !== null && candidates.length === 1 ? "found" : "doubtful", quote: quote ?? "" };
  }

  const inRange = (min: number, max: number) => (fact: Fact<string>) => {
    const n = readNumber(fact.value);
    return n !== null && n > min && n <= max ? n : null;
  };
  const count = (fact: Fact<string>) => {
    const n = readNumber(fact.value);
    return n !== null && Number.isInteger(n) && n >= 1 && n <= 500 ? n : null;
  };
  const metres = (fact: Fact<string>) => {
    const unit = plain(fact.unit || fact.value.replace(/[\d.,\s]/g, ""));
    return ["", "m", "ml", "metre", "metres", "meter", "meters", "metro", "metros"].includes(unit) ? inRange(0, 10_000)(fact) : null;
  };

  const known = new Map(projectBoards.map((name) => [plain(name), name]));
  const boards: BoardRow[] = [];
  for (const b of reading.boards) {
    const name = b.name.trim();
    if (!name || boards.some((x) => plain(x.name) === plain(name))) continue;
    const parent = known.get(plain(b.fed_from)) ?? b.fed_from.trim();
    boards.push({
      id: boards.length,
      name: known.get(plain(name)) ?? name,
      exists: known.has(plain(name)),
      parent: parent ? { value: parent, status: contains(whole, plain(b.fed_from)) ? "found" : "doubtful", quote: b.quote } : missing,
      length_m: cell(b.facts, "length", b.quote, metres),
      diversity_factor: cell(b.facts, "diversity_factor", b.quote, inRange(0, 1)),
      quote: whole.includes(plain(b.quote)) ? b.quote : "",
    });
  }
  const boardNames = new Map([...known, ...boards.map((b) => [plain(b.name), b.name] as const)]);

  const loads = reading.loads.map((l, id): LoadRow => {
    const pf = cell(l.facts, "power_factor", l.quote, inRange(0, 1));
    const units = cell(l.facts, "units", l.quote, count);
    let detail = "";
    let apparent = false;
    const power = cell(l.facts, "power", l.quote, (fact) => {
      const n = readNumber(fact.value);
      const written = plain(fact.unit) || plain(fact.value).replace(/[\d.,\s]/g, "");
      const unit = POWER[written];
      if (n === null || !(n > 0) || !unit || !contains(whole, written)) return null;
      apparent = unit.kind === "VA";
      if (apparent && pf.value === null) return null; // kVA without cos φ: no active power
      const several = units.value ?? 1;
      if (several > 1) detail = `${several} × ${fact.value.trim()}${fact.unit && !plain(fact.value).endsWith(written) ? ` ${fact.unit.trim()}` : ""}`;
      return Math.round(n * several * unit.scale * (apparent ? (pf.value as number) : 1) * 1e6) / 1e6;
    });
    // A power is as sure as what it was worked out from.
    if (power.status === "found" && (units.status === "doubtful" || (apparent && pf.status === "doubtful"))) power.status = "doubtful";
    const boardName = l.board.trim();
    const board = boardNames.get(plain(boardName)) ?? boardName;
    const row: LoadRow = {
      id,
      name: l.name.trim() || `${id + 1}`,
      board: board ? { value: board, status: contains(whole, plain(boardName)) ? "found" : "doubtful", quote: l.quote } : missing,
      power_kw: power,
      power_factor: pf,
      phases: cell(l.facts, "phases", l.quote, readPhases),
      length_m: cell(l.facts, "length", l.quote, metres),
      utilisation_factor: cell(l.facts, "utilisation_factor", l.quote, inRange(0, 1)),
      circuits: cell(l.facts, "circuits", l.quote, count),
      detail,
      lighting: l.lighting,
      quote: whole.includes(plain(l.quote)) ? l.quote : "",
      keep: false,
    };
    return { ...row, keep: gaps(row).length === 0 && doubts(row).length === 0 };
  });

  return {
    boards,
    loads,
    transformer_kva: cell(reading.supply, "transformer_kva", "", (fact) => {
      const unit = plain(fact.unit) || plain(fact.value).replace(/[\d.,\s]/g, "");
      return unit === "kva" ? inRange(0, 10_000)(fact) : null;
    }),
    earthing: cell(reading.supply, "earthing", "", (fact) => (/^(tn|tt|it)\b/.exec(plain(fact.value))?.[1].toUpperCase() ?? null) as "TN" | "TT" | "IT" | null),
    questions: reading.questions,
  };
}

/** Passages that give a power and that no load has taken up: what a reading may have forgotten. */
export function leftOut(reading: Reading, document: string): string[] {
  const taken = reading.loads.flatMap((l) => [l.quote, ...l.facts.map((f) => f.quote)]).map(plain).filter(Boolean);
  return document
    .split(/\r?\n|;|(?<=[^\d\s])\.\s+(?=[\p{Lu}\d])/u)
    .map((s) => s.trim())
    .filter((s) => {
      const p = plain(s);
      return /\d\s*(kva|va|kw|w)(?![a-z0-9])/.test(p) && !/transfo/.test(p) && !taken.some((q) => p.includes(q) || q.includes(p));
    });
}

const REQUIRED = ["board", "power_kw", "power_factor", "phases", "length_m"] as const;
const OPTIONAL = ["utilisation_factor", "circuits"] as const;
export type RowField = (typeof REQUIRED)[number] | (typeof OPTIONAL)[number];

/** Fields the engine needs and that nobody has given yet. */
export function gaps(row: LoadRow): RowField[] {
  const read = OPTIONAL.filter((f) => row[f].status === "missing" && row[f].quote); // written, but unreadable
  return [...REQUIRED.filter((f) => row[f].value === null), ...read];
}

/** Values the document does not confirm. */
export function doubts(row: LoadRow): RowField[] {
  return [...REQUIRED, ...OPTIONAL].filter((f) => row[f].status === "doubtful");
}

// -- answers about the project

const WITH_UNIT = /(\d+(?:[ \u00a0\u202f]\d{3})*(?:[.,]\d+)?)[ \u00a0\u202f]?(kVA|kvar|kW|VA|W|kA|mA|A|kV|V|mm²|mm2|mm|cm|km|m|%|Ω|ohms?|ms|s|cal\/cm²|Hz)(?![\p{L}\p{N}])/gu;

/** Splits an answer so that each figure with a unit that is neither in the
 * project nor in the question can be marked. A figure may be rounded, and
 * given in thousands (6 kA for 6000 A): it must still match an entry. */
export function markFigures(answer: string, sources: string[]): { text: string; known: boolean }[] {
  const values: number[] = [];
  for (const source of sources) for (const m of source.matchAll(/\d+(?:[.,]\d+)?/g)) values.push(Number(m[0].replace(",", ".")));
  const parts: { text: string; known: boolean }[] = [];
  let last = 0;
  for (const m of answer.matchAll(WITH_UNIT)) {
    const written = m[1].replace(/[ \u00a0\u202f]/g, "").replace(",", ".");
    const n = Number(written);
    const step = 10 ** -(written.split(".")[1]?.length ?? 0);
    const known = values.some((v) => [v, v / 1000, v * 1000].some((x) => Math.abs(x - n) <= step / 2 + 1e-9));
    parts.push({ text: answer.slice(last, m.index), known: true }, { text: m[0], known });
    last = m.index + m[0].length;
  }
  parts.push({ text: answer.slice(last), known: true });
  return parts.filter((p) => p.text);
}
