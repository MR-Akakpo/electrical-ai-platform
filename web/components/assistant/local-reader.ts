/** Reading without AI: plain sentences, one load each, such as
 * "3 climatiseurs de 2,5 kW sur TD Bureaux, cos φ 0,85, tri, à 40 m".
 * Runs in the browser and sends nothing. What it does not recognise is
 * returned as unread, never interpreted. */

import { contains, plain } from "./check.ts";
import type { Fact, LoadField, Reading } from "./protocol.ts";

const COUNT = /^(?:[-*•]\s*)?(\d{1,3}|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|vingt|one|two|three|four|five|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|quince|veinte)\s+(?=\p{L}{2})/iu;
const POWER = /(\d+(?:[ \u00a0\u202f]\d{3})*(?:[.,]\d+)?)\s*(kVA|VA|MW|kW|W)(?![\p{L}\p{N}])/iu;
const LENGTH = /(\d+(?:[.,]\d+)?)\s*(m|ml|mètres|metres|meters|metros)(?![\p{L}\p{N}²2³3/])/iu;
const PF = /(?:cos\s*(?:φ|ϕ|phi)?|facteur de puissance|power factor|factor de potencia)\s*(?:de|of|[=:])?\s*([01](?:[.,]\d+)?)(?![\d.,]*\d)/iu;
const PHASES = /(?<!\p{L})(triphasée?s?|tri|monophasée?s?|mono|three[- ]phase|single[- ]phase|trifásic[oa]s?|monofásic[oa]s?|(?:230|400)(?=\s*V(?!\p{L})))(?!\p{L})/iu;
const BOARD = /(?<!\p{L})(TGBT|MSB|(?:TD|tableau|armoire|coffret|board|panel|cuadro)\s+(?:(?:divisionnaire|de|du|des|de la|principal)\s+)*[\p{L}\d][\p{L}\d-]*(?:\s+(?!à|a|at|de|sur|et|avec|cos|tri|mono|on|with|en|con|y|and|fed|alimenté)[\p{L}\d-]+)?)/iu;
const LIGHTING = /eclairage|luminaire|lighting|light|alumbrado|luminaria|iluminacion|projecteur|hublot/;
const GROUPED = /eclairage|luminaire|lighting|alumbrado|luminaria|projecteur|hublot|prise|socket|enchufe|toma/;

const fact = (field: LoadField, value: string, unit = ""): Fact<LoadField> => ({ field, value, unit, quote: "" });

/** Sentences of the text: lines, list items, and clauses separated by ";" or a full stop. */
function sentences(text: string): string[] {
  return text
    .split(/\r?\n|;|(?<=[^\d\s])\.\s+(?=[\p{Lu}\d])|(?<=\d)\.\s+(?=\p{Lu})/u)
    .map((s) => s.trim().replace(/\.$/, ""))
    .filter((s) => /[\p{L}\d]/u.test(s));
}

export function readLocally(text: string, projectBoards: string[]): { reading: Reading; unread: string[] } {
  const reading: Reading = { boards: [], loads: [], supply: [], questions: [] };
  const unread: string[] = [];
  for (const sentence of sentences(text)) {
    const powers = sentence.match(new RegExp(POWER, "giu")) ?? [];
    const supply = /transfo/i.test(sentence) && /(\d+(?:[.,]\d+)?)\s*(kVA)/i.exec(sentence);
    if (supply) {
      reading.supply.push({ field: "transformer_kva", value: supply[1], unit: supply[2], quote: sentence });
      const earthing = /(?<!\p{L})(TN(?:-C-S|-C|-S)?|TT|IT)(?![\p{L}])/u.exec(sentence);
      if (earthing) reading.supply.push({ field: "earthing", value: earthing[1], unit: "", quote: sentence });
      continue;
    }
    // One sentence, one power: otherwise which value goes with which load is a guess.
    if (powers.length !== 1) {
      if (powers.length > 1 || /cos|\d\s*(m|A|ch|cv|hp)(?![\p{L}\d])/iu.test(sentence)) unread.push(sentence);
      continue;
    }
    const power = POWER.exec(sentence) as RegExpExecArray;
    // "Éclairage : 24 luminaires de 36 W": the count follows the heading.
    const heading = /^[^:\d]{2,60}:\s*/.exec(sentence)?.[0] ?? "";
    const start = COUNT.exec(sentence.slice(heading.length)) ?? (heading ? null : COUNT.exec(sentence));
    const boardMatch = BOARD.exec(sentence);
    const known = projectBoards.filter((b) => contains(plain(sentence), plain(b))).sort((a, b) => b.length - a.length)[0];
    // A bare number before the power may be a quantity: not left aside in silence.
    const before = sentence.slice(heading.length + (start?.[0].length ?? 0), power.index);
    if (/(?<![\p{L}\d.,-])\d+(?![\p{L}\d.,])/u.test(before.replace(boardMatch?.[0] ?? "", "").replace(LENGTH, "").replace(PF, "").replace(/\d+\s*V(?!\p{L})/gu, ""))) {
      unread.push(sentence);
      continue;
    }
    const after = sentence.slice(start ? heading.length + start[0].length : 0).replace(/^[-*•]\s*/, "");
    const name = after
      .split(/[,:(]|\s(?:de|d'|of|à|a|at|sur|on|en)\s+(?=\d|TD\b|TGBT\b)|\s(?=\d)/iu)[0]
      .replace(/\s+(?:de|du|d'|of|à|sur|on)$/i, "")
      .trim();
    if (!name || !/\p{L}{2}/u.test(name)) {
      unread.push(sentence);
      continue;
    }
    const facts = [fact("power", power[1], power[2])];
    const grouped = GROUPED.test(plain(name));
    if (start) facts.push(fact(grouped ? "units" : "circuits", start[1]));
    const pf = PF.exec(sentence);
    if (pf) facts.push(fact("power_factor", pf[1]));
    const phases = PHASES.exec(sentence);
    if (phases) facts.push(fact("phases", phases[1], /^\d/.test(phases[1]) ? "V" : ""));
    const length = LENGTH.exec(sentence);
    if (length) facts.push(fact("length", length[1], length[2]));
    reading.loads.push({
      name: name[0].toUpperCase() + name.slice(1),
      board: known ?? boardMatch?.[1].trim() ?? "",
      lighting: LIGHTING.test(plain(name)),
      quote: sentence,
      facts,
    });
  }
  return { reading, unread };
}
