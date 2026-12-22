/** Puts the rows the engineer kept into the project, as one undo step. */

import type { ImportedLoad } from "../load-import";
import { board, boards, importLoads, laying, type BoardItem, type ProjectState, type ProjectResult } from "../project-model.ts";
import { gaps, type Draft, type LoadRow } from "./check.ts";

/** The loads of a row: "3 climatiseurs" gives three circuits. */
export function loadsOf(row: LoadRow): ImportedLoad[] {
  if (gaps(row).length > 0) return [];
  const count = row.circuits.value ?? 1;
  return Array.from({ length: count }, (_, i) => ({
    name: count > 1 ? `${row.name} ${i + 1}` : row.name,
    board: row.board.value as string,
    power_kw: row.power_kw.value as number,
    power_factor: row.power_factor.value as number,
    phases: row.phases.value as 1 | 3,
    length_m: row.length_m.value as number,
    lighting: row.lighting,
    method: null,
    utilisation_factor: row.utilisation_factor.value,
  }));
}

export function applyDraft(state: ProjectState, draft: Draft, takeSupply: boolean): ProjectState {
  const items = [...state.items];
  const main = boards(state).find((b) => b.parent === null);
  if (!main) return state;
  const byName = (name: string | null) => items.find((i): i is BoardItem => i.kind === "board" && i.name === name);
  const kept = draft.loads.filter((l) => l.keep && gaps(l).length === 0);
  const wanted = new Set(kept.map((l) => l.board.value as string));
  for (const b of draft.boards) if (wanted.has(b.name) && b.parent.value) wanted.add(b.parent.value);

  // Every new board first hangs from the main one, then finds its own feeder.
  const created: BoardItem[] = [];
  for (const name of wanted) {
    if (byName(name)) continue;
    const read = draft.boards.find((b) => b.name === name);
    const item = board(name, main.id, read?.length_m.value ?? 0, laying("C"), read?.diversity_factor.value ?? 1);
    items.push(item);
    created.push(item);
  }
  for (const item of created) {
    const feeder = byName(draft.boards.find((b) => b.name === item.name)?.parent.value ?? null);
    if (!feeder) continue;
    // A loop (A fed from B, B fed from A) stays on the main board.
    let up: BoardItem | undefined = feeder;
    while (up && up.id !== item.id) up = items.find((i): i is BoardItem => i.id === up?.parent);
    if (!up) item.parent = feeder.id;
  }

  const supply = { ...state.supply };
  if (takeSupply && draft.transformer_kva.value !== null) supply.kva = draft.transformer_kva.value;
  if (takeSupply && draft.earthing.value !== null) supply.earthing = draft.earthing.value;
  return importLoads({ ...state, supply, items }, kept.flatMap(loadsOf));
}

/** The project and its results, as the AI receives them for a question. */
export function projectForAsk(state: ProjectState, result: ProjectResult): string {
  const nameOf = new Map(state.items.map((i) => [i.id, i.name]));
  const entries = state.items.map((item) =>
    item.kind === "board"
      ? { ...item, id: undefined, parent: item.parent ? nameOf.get(item.parent) : null }
      : { ...item, id: undefined, board: nameOf.get(item.board) },
  );
  return JSON.stringify({ supply: state.supply, entries, summary: result.summary, results: result.elements, sources: result.sources });
}
