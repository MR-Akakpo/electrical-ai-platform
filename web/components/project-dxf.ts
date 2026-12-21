/** Single-line diagram as a DXF file (AutoCAD R12, ASCII), drawn from the same
 * layout as the screen: one layer per kind of entity, so a design office can
 * restyle it in its own CAD template. */

import type { Locale } from "@/i18n/messages";
import type { ProjectText } from "@/i18n/project";

import { deviceLabel, placeAll } from "./project-diagram";
import type { ElementResult, ProjectState } from "./project-model";

import type { Header } from "./project-report";

const LAYERS: [string, number][] = [
  ["SLD-BUSBAR", 7], // white/black
  ["SLD-CABLE-OK", 3], // green
  ["SLD-CABLE-NOK", 1], // red
  ["SLD-CABLE-REFUSED", 30], // orange
  ["SLD-DEVICE", 7],
  ["SLD-TEXT", 7],
  ["SLD-TITLE", 7],
];

/** Non-ASCII characters as AutoCAD unicode escapes (\U+XXXX), read by R12 readers. */
function escape(text: string): string {
  let out = "";
  for (const ch of text) {
    const code = ch.codePointAt(0) ?? 63;
    out += code < 128 ? ch : `\\U+${code.toString(16).toUpperCase().padStart(4, "0")}`;
  }
  return out;
}

class Dxf {
  private lines: string[] = [];
  constructor(private readonly height: number) {}

  private y(value: number): number {
    return Math.round((this.height - value) * 100) / 100;
  }

  private pair(code: number, value: string | number) {
    this.lines.push(String(code), typeof value === "number" ? String(Math.round(value * 100) / 100) : value);
  }

  line(layer: string, x1: number, y1: number, x2: number, y2: number) {
    this.pair(0, "LINE");
    this.pair(8, layer);
    this.pair(10, x1);
    this.pair(20, this.y(y1));
    this.pair(30, 0);
    this.pair(11, x2);
    this.pair(21, this.y(y2));
    this.pair(31, 0);
  }

  circle(layer: string, x: number, y: number, r: number) {
    this.pair(0, "CIRCLE");
    this.pair(8, layer);
    this.pair(10, x);
    this.pair(20, this.y(y));
    this.pair(30, 0);
    this.pair(40, r);
  }

  rect(layer: string, x: number, y: number, w: number, h: number) {
    this.line(layer, x, y, x + w, y);
    this.line(layer, x + w, y, x + w, y + h);
    this.line(layer, x + w, y + h, x, y + h);
    this.line(layer, x, y + h, x, y);
  }

  text(layer: string, x: number, y: number, height: number, value: string, center = false) {
    if (!value) return;
    this.pair(0, "TEXT");
    this.pair(8, layer);
    this.pair(10, x);
    this.pair(20, this.y(y));
    this.pair(30, 0);
    this.pair(40, height);
    this.pair(1, escape(value));
    if (center) {
      this.pair(72, 1);
      this.pair(11, x);
      this.pair(21, this.y(y));
      this.pair(31, 0);
    }
  }

  document(): string {
    const head: string[] = [];
    const p = (code: number, value: string | number) => head.push(String(code), String(value));
    p(0, "SECTION");
    p(2, "HEADER");
    p(9, "$ACADVER");
    p(1, "AC1009");
    p(9, "$DWGCODEPAGE");
    p(3, "ANSI_1252");
    p(9, "$INSUNITS");
    p(70, 4); // millimetres
    p(0, "ENDSEC");
    p(0, "SECTION");
    p(2, "TABLES");
    p(0, "TABLE");
    p(2, "LTYPE");
    p(70, 1);
    p(0, "LTYPE");
    p(2, "CONTINUOUS");
    p(70, 0);
    p(3, "Solid line");
    p(72, 65);
    p(73, 0);
    p(40, 0);
    p(0, "ENDTAB");
    p(0, "TABLE");
    p(2, "LAYER");
    p(70, LAYERS.length);
    for (const [name, color] of LAYERS) {
      p(0, "LAYER");
      p(2, name);
      p(70, 0);
      p(62, color);
      p(6, "CONTINUOUS");
    }
    p(0, "ENDTAB");
    p(0, "ENDSEC");
    p(0, "SECTION");
    p(2, "ENTITIES");
    const tail = ["0", "ENDSEC", "0", "EOF"];
    return [...head, ...this.lines, ...tail].join("\r\n") + "\r\n";
  }
}

function fmt(value: number, locale: Locale, digits = 1): string {
  return new Intl.NumberFormat(locale, { maximumFractionDigits: digits, useGrouping: false }).format(value);
}

/** The diagram, a title block and a legend, 1 drawing unit = 1 mm. */
export function diagramDxf(
  state: ProjectState,
  results: Map<string, ElementResult>,
  header: Header,
  locale: Locale,
  text: ProjectText,
): string {
  const { placed, width, height } = placeAll(state);
  const titleHeight = 40;
  const total = height + titleHeight + 20;
  const dxf = new Dxf(total);
  const byId = new Map(placed.map((p) => [p.item.id, p]));
  const top = 80;
  const roots = placed.filter((p) => p.item.kind === "board" && p.item.parent === null);
  const left = roots.length ? Math.min(...roots.map((r) => r.x)) : width / 2;
  const right = roots.length ? Math.max(...roots.map((r) => r.x)) : width / 2;
  const tx = (left + right) / 2;

  dxf.circle("SLD-DEVICE", tx, 22, 13);
  dxf.circle("SLD-DEVICE", tx, 38, 13);
  dxf.text("SLD-TEXT", tx + 22, 34, 4, `${text.transformer} ${fmt(state.supply.kva, locale, 0)} kVA - ${state.supply.earthing}`);
  dxf.line("SLD-BUSBAR", tx, 51, tx, top);
  dxf.line("SLD-BUSBAR", left - 10, top, right + 10, top);

  for (const p of placed) {
    const item = p.item;
    const result = results.get(item.name.trim());
    const layer = !result
      ? "SLD-CABLE-OK"
      : result.refused
        ? "SLD-CABLE-REFUSED"
        : result.compliant
          ? "SLD-CABLE-OK"
          : "SLD-CABLE-NOK";
    const parentY =
      item.kind === "board"
        ? item.parent
          ? (byId.get(item.parent)?.y ?? top)
          : top
        : (byId.get(item.board)?.y ?? top);
    dxf.line(layer, p.x, parentY, p.x, parentY + 20);
    dxf.rect("SLD-DEVICE", p.x - 7, parentY + 20, 14, 14);
    dxf.line("SLD-DEVICE", p.x - 5, parentY + 22, p.x + 5, parentY + 32);
    dxf.line(layer, p.x, parentY + 34, p.x, p.y);
    const labels = [
      deviceLabel(result, locale),
      result?.section_mm2 ? `${result.parallel > 1 ? `${result.parallel}x` : ""}${fmt(result.section_mm2, locale)} mm2 - ${fmt(item.length_m, locale, 0)} m` : `${fmt(item.length_m, locale, 0)} m`,
      result?.drop_from_origin_percent !== null && result?.drop_from_origin_percent !== undefined
        ? `dU ${fmt(result.drop_from_origin_percent, locale, 2)} %`
        : "",
    ];
    labels.forEach((label, i) => dxf.text("SLD-TEXT", p.x + 10, parentY + 56 + i * 15, i === 0 ? 4 : 3.5, label));
    if (item.kind === "board") {
      dxf.line("SLD-BUSBAR", p.x - p.width / 2 + 12, p.y, p.x + p.width / 2 - 12, p.y);
      dxf.text("SLD-TEXT", p.x - p.width / 2 + 14, p.y - 8, 4.5, item.name);
      if (result?.ik3_max_a) dxf.text("SLD-TEXT", p.x - p.width / 2 + 14, p.y + 18, 3.5, `Ik ${fmt(result.ik3_max_a / 1000, locale)} kA`);
    } else {
      dxf.circle(layer, p.x, p.y + 8, 8);
      dxf.text("SLD-TEXT", p.x, p.y + 32, 4, item.name, true);
    }
  }

  // Title block along the bottom.
  const y0 = height + 10;
  const w = Math.max(width - 20, 300);
  dxf.rect("SLD-TITLE", 10, y0, w, titleHeight);
  dxf.line("SLD-TITLE", 10 + w * 0.6, y0, 10 + w * 0.6, y0 + titleHeight);
  dxf.text("SLD-TITLE", 16, y0 + 14, 6, header.project || text.reportDiagram);
  dxf.text("SLD-TITLE", 16, y0 + 30, 4, text.reportDiagram);
  const date = new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(new Date());
  const revision = header.revisions.at(-1);
  const meta = [header.reference, header.author, revision ? `${text.revisionIndex} ${revision.index}` : "", date].filter(Boolean).join(" - ");
  dxf.text("SLD-TITLE", 16 + w * 0.6, y0 + 14, 4, meta);
  dxf.text("SLD-TITLE", 16 + w * 0.6, y0 + 30, 3, text.dxfLegend);
  return dxf.document();
}
