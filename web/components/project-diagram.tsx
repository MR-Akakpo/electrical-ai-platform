"use client";

import type { Locale } from "@/i18n/messages";
import type { ProjectText } from "@/i18n/project";

import { childrenOf, times, type ElementResult, type Item, type ProjectState } from "./project-model";

const COLUMN = 150;
const LEVEL = 180;
const TOP = 80; // transformer busbar
const DROP = 130; // length of a load's line
const MARGIN = 20;

type Placed = { item: Item; x: number; y: number; width: number; depth: number };

function widthOf(state: ProjectState, item: Item): number {
  if (item.kind === "load") return COLUMN;
  const children = childrenOf(state, item.id);
  return Math.max(COLUMN, children.reduce((sum, child) => sum + widthOf(state, child), 0));
}

/** Places every item: boards as busbars, loads as columns under their board. */
export function placeAll(state: ProjectState): { placed: Placed[]; width: number; height: number } {
  const placed: Placed[] = [];
  const visit = (item: Item, left: number, depth: number, busY: number) => {
    const width = widthOf(state, item);
    const x = left + width / 2;
    if (item.kind === "board") {
      const y = busY + LEVEL;
      placed.push({ item, x, y, width, depth });
      let cursor = left;
      for (const child of childrenOf(state, item.id)) {
        visit(child, cursor, depth + 1, y);
        cursor += widthOf(state, child);
      }
    } else {
      placed.push({ item, x, y: busY + DROP, width, depth });
    }
  };
  let cursor = MARGIN;
  for (const root of childrenOf(state, null)) {
    visit(root, cursor, 0, TOP);
    cursor += widthOf(state, root);
  }
  const bottom = placed.reduce((max, p) => Math.max(max, p.y + (p.item.kind === "load" ? 40 : 26)), TOP);
  const height = bottom + MARGIN;
  return { placed, width: Math.max(cursor + MARGIN, 320), height };
}

function color(result: ElementResult | undefined): string {
  if (!result) return "var(--muted)";
  if (result.refused) return "var(--warn)";
  return result.compliant ? "var(--ok)" : "var(--error)";
}

function fmt(value: number | null | undefined, locale: Locale, digits = 1): string {
  if (value === null || value === undefined) return "–";
  return new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(value);
}

export function deviceLabel(result: ElementResult | undefined, locale: Locale): string {
  const d = result?.device;
  if (!d) return "";
  if (d.kind === "mcb") return `${d.curve ?? ""}${fmt(d.rating_a, locale, 0)} A`;
  return `Ir ${fmt(d.rating_a, locale, 0)} A`;
}

export function Diagram({
  state,
  results,
  selected,
  onSelect,
  locale,
  text,
  printable = false,
  scale = 1,
}: {
  state: ProjectState;
  results: Map<string, ElementResult>;
  selected: string | null;
  onSelect?: (id: string) => void;
  locale: Locale;
  text: ProjectText;
  printable?: boolean;
  scale?: number;
}) {
  const { placed, width, height } = placeAll(state);
  const byId = new Map(placed.map((p) => [p.item.id, p]));
  const roots = placed.filter((p) => p.item.kind === "board" && p.item.parent === null);
  const busLeft = roots.length ? Math.min(...roots.map((r) => r.x)) : width / 2;
  const busRight = roots.length ? Math.max(...roots.map((r) => r.x)) : width / 2;
  const tx = (busLeft + busRight) / 2;

  return (
    <svg
      className={printable ? "diagram diagram-print" : "diagram"}
      viewBox={`0 0 ${width} ${height}`}
      width={printable ? "100%" : width * scale}
      height={printable ? undefined : height * scale}
      role="img"
      aria-label={text.reportDiagram}
    >
      {/* transformer and LV terminals */}
      <circle cx={tx} cy={22} r={13} className="sym" />
      <circle cx={tx} cy={38} r={13} className="sym" />
      <text x={tx + 22} y={34} className="label">
        {text.transformer} {(state.supply.transformers ?? 1) > 1 ? `${state.supply.transformers} × ` : ""}{fmt(state.supply.kva, locale, 0)} kVA · {state.supply.earthing}
      </text>
      <line x1={tx} y1={51} x2={tx} y2={TOP} className="wire" />
      <line x1={busLeft - 10} y1={TOP} x2={busRight + 10} y2={TOP} className="bus" />

      {placed.map((p) => {
        const item = p.item;
        const result = results.get(item.name.trim());
        const parentY =
          item.kind === "board"
            ? item.parent
              ? (byId.get(item.parent)?.y ?? TOP)
              : TOP
            : (byId.get(item.board)?.y ?? TOP);
        const endY = p.y;
        const stroke = color(result);
        const isSelected = selected === item.id;
        const section = result?.section_mm2;
        const lines = [
          result?.phase ? `${deviceLabel(result, locale)} · ${result.phase}` : deviceLabel(result, locale),
          section ? `${times(result?.parallel, fmt(section, locale))} mm² · ${fmt(item.length_m, locale, 0)} m` : `${fmt(item.length_m, locale, 0)} m`,
          result?.drop_from_origin_percent !== null && result?.drop_from_origin_percent !== undefined
            ? `ΔU ${fmt(result.drop_from_origin_percent, locale, 2)} %`
            : "",
        ];
        const interactive = onSelect && !printable;
        const select = () => onSelect?.(item.id);
        return (
          <g
            key={item.id}
            className={`element${isSelected ? " selected" : ""}`}
            onClick={interactive ? select : undefined}
            onKeyDown={
              interactive
                ? (e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      select();
                    }
                  }
                : undefined
            }
            role={interactive ? "button" : undefined}
            tabIndex={interactive ? 0 : undefined}
            aria-label={interactive ? `${item.kind === "board" ? text.board : text.load} ${item.name}` : undefined}
            aria-pressed={interactive ? isSelected : undefined}
          >
            {isSelected && (
              <rect x={p.x - 56} y={parentY + 4} width={COLUMN - 2} height={endY - parentY + 30} rx={8} className="highlight" />
            )}
            <rect x={p.x - COLUMN / 2 + 4} y={parentY + 2} width={COLUMN - 8} height={endY - parentY + 30} fill="transparent" />
            <line x1={p.x} y1={parentY} x2={p.x} y2={endY} stroke={stroke} strokeWidth={isSelected ? 4 : 2.5} />
            {/* circuit-breaker */}
            <rect x={p.x - 7} y={parentY + 20} width={14} height={14} fill="var(--card)" stroke={stroke} strokeWidth={2} />
            <line x1={p.x - 5} y1={parentY + 22} x2={p.x + 5} y2={parentY + 32} stroke={stroke} strokeWidth={1.5} />
            {lines.map((line, i) =>
              line ? (
                <text key={i} x={p.x + 10} y={parentY + 56 + i * 15} className={i === 0 ? "label strong" : "label"}>
                  {line}
                </text>
              ) : null,
            )}
            {item.kind === "board" ? (
              <>
                <line x1={p.x - p.width / 2 + 12} y1={endY} x2={p.x + p.width / 2 - 12} y2={endY} className="bus" stroke={stroke} />
                <text x={p.x - p.width / 2 + 14} y={endY - (result?.ik3_max_a ? 23 : 8)} className="label strong name">
                  {item.name}
                </text>
                {result?.ik3_max_a ? (
                  <text x={p.x - p.width / 2 + 14} y={endY - 8} className="label">
                    Ik {fmt(result.ik3_max_a / 1000, locale, 1)} kA
                    {result.apparent_kva ? ` · ${fmt(result.apparent_kva, locale, 1)} kVA` : ""}
                    {result.arc_flash ? ` · ${text.arcShort} ${fmt(result.arc_flash.incident_energy_cal_cm2, locale, 1)} cal/cm²` : ""}
                  </text>
                ) : null}
                {item.parent && item.length_m === 0 ? (
                  <text x={p.x + 10} y={parentY + 101} className="label warn">
                    {text.lengthToFill}
                  </text>
                ) : null}
              </>
            ) : (
              <>
                <circle cx={p.x} cy={endY + 8} r={8} fill="var(--card)" stroke={stroke} strokeWidth={2} />
                <text x={p.x} y={endY + 32} textAnchor="middle" className="label name">
                  {item.name.length > 20 ? `${item.name.slice(0, 19)}…` : item.name}
                </text>
              </>
            )}
          </g>
        );
      })}
    </svg>
  );
}
