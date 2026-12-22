"use client";

import { useMemo, useState, type ClipboardEvent, type KeyboardEvent } from "react";

import { fill, type ProjectText } from "@/i18n/project";
import type { Locale } from "@/i18n/messages";

import { deviceLabel } from "./project-diagram";
import { childrenOf, times, type BoardItem, type ElementResult, type Item, type LoadItem, type ProjectState } from "./project-model";

/** What is typed in the table; the panel holds the rest. */
export type CellPatch = Partial<Pick<LoadItem, "name" | "power_kw" | "power_factor" | "phases" | "length_m">>;
type Column = keyof CellPatch;

const COLUMNS: Column[] = ["name", "power_kw", "power_factor", "phases", "length_m"];
const LIMITS = { power_kw: [0.001, Infinity], power_factor: [0.05, 1], length_m: [0.1, 10000] } as const;
const SEARCH_FROM = 12; // rows

const plain = (text: string) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const editable = (item: Item, column: Column) => item.kind === "load" || column === "name" || column === "length_m";

/** Reads a typed or pasted cell; null when it does not fit the column. */
function read(column: Column, raw: string, item: Item, locale: Locale): CellPatch | null {
  let text = raw.trim();
  if (column === "name") return text ? { name: text.slice(0, 80) } : null;
  if (column === "phases") {
    if (/^(1|mono)/i.test(text)) return { phases: 1 };
    return /^(3|4|tri|three|tetra|t[ée]tra)/i.test(text) ? { phases: 3 } : null;
  }
  // 1,500 is fifteen hundred for an English reader, one and a half for a French one.
  if (locale === "en" && /^\d{1,3}(,\d{3})+(\.\d+)?$/.test(text)) text = text.replaceAll(",", "");
  const value = Number(text.replace(/[\s\u202f\u00a0]/g, "").replace(",", "."));
  const [min, max] = item.kind === "board" ? [0, LIMITS[column][1]] : LIMITS[column];
  return text !== "" && value >= min && value <= max ? { [column]: value } : null;
}

/** Boards then what they feed, in the order of the diagram. */
function inOrder(state: ProjectState): { item: Item; depth: number }[] {
  const rows: { item: Item; depth: number }[] = [];
  const visit = (item: Item, depth: number) => {
    rows.push({ item, depth });
    if (item.kind !== "board") return;
    const children = childrenOf(state, item.id);
    for (const kind of ["load", "board"] as const) for (const c of children) if (c.kind === kind) visit(c, depth + 1);
  };
  for (const root of childrenOf(state, null)) visit(root, 0);
  return rows;
}

export function CircuitTable({
  state,
  results,
  selected,
  stale,
  locale,
  text,
  onSelect,
  onEdit,
  onAddLoad,
}: {
  state: ProjectState;
  results: Map<string, ElementResult>;
  selected: string | null;
  stale: boolean;
  locale: Locale;
  text: ProjectText;
  onSelect: (id: string) => void;
  onEdit: (patches: Map<string, CellPatch>) => void;
  onAddLoad: (board: BoardItem) => void;
}) {
  const [query, setQuery] = useState("");
  const [faults, setFaults] = useState(false);
  const [held, setHeld] = useState<string | null>(null); // row being edited: a filter never takes it away
  const [skipped, setSkipped] = useState(0);
  const rows = useMemo(() => inOrder(state), [state]);
  const faulty = (item: Item) => results.get(item.name.trim())?.compliant === false;
  const shown = rows.filter(
    ({ item }) => item.id === held || ((!faults || faulty(item)) && plain(item.name).includes(plain(query.trim()))),
  );
  const n = (value: number | null | undefined, digits = 1) =>
    value === null || value === undefined ? "–" : new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(value);

  /** Enter and the vertical arrows go to the same column of the next row, as in a spreadsheet. */
  const move = (e: KeyboardEvent<HTMLElement>, row: number, column: Column) => {
    const step = e.key === "ArrowUp" ? -1 : e.key === "Enter" || (e.key === "ArrowDown" && column !== "phases") ? 1 : 0;
    if (!step || (e.key === "ArrowUp" && column === "phases")) return;
    e.preventDefault();
    const table = e.currentTarget.closest("table");
    for (let r = row + step; r >= 0 && r < shown.length; r += step) {
      const cell = table?.querySelector<HTMLInputElement>(`[data-cell="${r}:${column}"]`);
      if (!cell) continue;
      cell.focus();
      cell.select?.();
      return;
    }
  };

  /** Several cells copied from a spreadsheet fill the rows below and the columns to the right. */
  const paste = (e: ClipboardEvent, row: number, column: Column) => {
    const lines = e.clipboardData.getData("text").replace(/\r?\n$/, "").split(/\r?\n/).map((line) => line.split("\t"));
    if (lines.length === 1 && lines[0].length === 1) return;
    e.preventDefault();
    const patches = new Map<string, CellPatch>();
    let lost = 0;
    // Boards take no power: a block copied for circuits skips their rows.
    const targets = shown.slice(row).filter(({ item }) => item.kind === shown[row].item.kind);
    lines.forEach((cells, i) => {
      const item = targets[i]?.item;
      cells.forEach((cell, j) => {
        const target = COLUMNS[COLUMNS.indexOf(column) + j];
        const patch = item && target && editable(item, target) ? read(target, cell, item, locale) : null;
        if (!patch) lost += cell.trim() ? 1 : 0;
        else patches.set(item.id, { ...patches.get(item.id), ...patch });
      });
    });
    setSkipped(lost);
    if (patches.size) onEdit(patches);
  };

  const cell = (item: Item, row: number, column: Exclude<Column, "phases">, name: string) => (
    <Cell
      value={String((item as LoadItem)[column])}
      decimal={column !== "name"}
      locale={locale}
      label={`${name}, ${item.name}`}
      position={`${row}:${column}`}
      accept={(raw) => {
        const patch = read(column, raw, item, locale);
        setSkipped(0);
        if (patch) onEdit(new Map([[item.id, patch]]));
        return patch !== null;
      }}
      onKeyDown={(e) => move(e, row, column)}
      onPaste={(e) => paste(e, row, column)}
    />
  );

  return (
    <div className="circuit-table">
      {(rows.length > SEARCH_FROM || faults) && (
        <div className="circuit-filter" onFocus={() => setHeld(null)}>
          <input type="search" value={query} placeholder={text.tableSearch} aria-label={text.tableSearch} onChange={(e) => setQuery(e.target.value)} />
          <label>
            <input type="checkbox" checked={faults} onChange={(e) => setFaults(e.target.checked)} />
            {text.tableFaults}
          </label>
          <span className="muted">{fill(text.tableCount, { n: shown.length, total: rows.length }, locale)}</span>
        </div>
      )}
      <div className={`circuit-scroll${stale ? " stale" : ""}`}>
        <table>
          <thead>
            <tr>
              <th>{text.name}</th>
              <th className="num">{text.powerKw}</th>
              <th className="num">{text.powerFactor}</th>
              <th>{text.phases}</th>
              <th className="num">{text.length}</th>
              <th className="num">{text.tableIb}</th>
              <th>{text.device}</th>
              <th className="num">{text.tableSection}</th>
              <th className="num">ΔU (%)</th>
              <th>{text.verdict}</th>
            </tr>
          </thead>
          <tbody>
            {shown.map(({ item, depth }, row) => {
              const r = results.get(item.name.trim());
              return (
                <tr key={item.id} className={`${item.kind}${item.id === selected ? " selected" : ""}`} onClick={() => onSelect(item.id)} onFocus={() => {
                    setHeld(item.id);
                    onSelect(item.id);
                  }}>
                  <th scope="row" style={{ paddingLeft: 8 + depth * 16 }}>
                    {cell(item, row, "name", text.name)}
                  </th>
                  {item.kind === "load" ? (
                    <>
                      <td>{cell(item, row, "power_kw", text.powerKw)}</td>
                      <td>{cell(item, row, "power_factor", text.powerFactor)}</td>
                      <td>
                        <select
                          value={item.phases}
                          data-cell={`${row}:phases`}
                          aria-label={`${text.phases}, ${item.name}`}
                          onKeyDown={(e) => move(e, row, "phases")}
                          onChange={(e) => onEdit(new Map([[item.id, { phases: Number(e.target.value) as 1 | 3 }]]))}
                        >
                          <option value={1}>{text.single}</option>
                          <option value={3}>{text.three}</option>
                        </select>
                      </td>
                    </>
                  ) : (
                    <td colSpan={3}>
                      <div className="board-power">
                        <span>                      {r?.apparent_kva != null && !stale ? `${n(r.active_kw)} kW, ${n(r.apparent_kva)} kVA` : ""}</span>
                        <button type="button" onClick={(e) => {
                            e.stopPropagation(); // the row would take the selection back
                            onAddLoad(item);
                          }} aria-label={`${text.addLoad}, ${item.name}`}>
                          {text.addLoad}
                        </button>
                      </div>
                    </td>
                  )}
                  <td>{cell(item, row, "length_m", text.length)}</td>
                  <td className="num result">{n(r?.ib_a)}</td>
                  <td className="result">{deviceLabel(r, locale) || "–"}</td>
                  <td className="num result">{r?.section_mm2 ? times(r.parallel, n(r.section_mm2)) : "–"}</td>
                  <td className="num result">{n(r?.drop_from_origin_percent, 2)}</td>
                  <td className="result">
                    {r && !stale ? (
                      <span className={r.refused ? "status-warn" : r.compliant ? "status-ok" : "status-fail"}>
                        <span aria-hidden="true">{r.compliant ? "✓ " : "✗ "}</span>
                        {r.refused ? text.refused : r.compliant ? text.ok : text.ko}
                      </span>
                    ) : null}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="muted" role="status">
        {skipped > 0 ? <strong className="status-warn">{fill(text.tableSkipped, { n: skipped }, locale)}</strong> : text.tableHint}
      </p>
    </div>
  );
}

/** Keeps what is being typed; sends it when it is a possible value, and goes back
 * to the last one if it is left impossible. */
function Cell({
  value,
  decimal,
  locale,
  label,
  position,
  accept,
  onKeyDown,
  onPaste,
}: {
  value: string;
  decimal: boolean;
  locale: Locale;
  label: string;
  position: string;
  accept: (raw: string) => boolean;
  onKeyDown: (e: KeyboardEvent<HTMLInputElement>) => void;
  onPaste: (e: ClipboardEvent<HTMLInputElement>) => void;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const [invalid, setInvalid] = useState(false);
  const shown = decimal && locale !== "en" ? value.replace(".", ",") : value;
  return (
    <input
      value={draft ?? shown}
      inputMode={decimal ? "decimal" : undefined}
      className={decimal ? "num" : undefined}
      maxLength={80}
      aria-label={label}
      aria-invalid={invalid || undefined}
      data-cell={position}
      onChange={(e) => {
        setDraft(e.target.value);
        setInvalid(!accept(e.target.value));
      }}
      onBlur={() => {
        setDraft(null);
        setInvalid(false);
      }}
      onKeyDown={onKeyDown}
      onPaste={(e) => {
        onPaste(e);
        if (e.defaultPrevented) setDraft(null);
      }}
    />
  );
}
