import type { BoardItem, ElementResult, Item, ProjectResult, ProjectState } from "./project-model";

/** Looks for changes that settle a fault. Each one is calculated by the engine
 * on the whole project: only those that work, and that break nothing else, are
 * offered. The choice stays with the engineer. */
export type Fix = {
  key: "automatic" | "curve" | "insulation" | "copper" | "parallel" | "upstream";
  params: Record<string, string | number>;
  state: ProjectState;
  /** The element as it would be. */
  after: ElementResult;
};

const SECTIONS = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300, 400, 500, 630];

const BUNCHED = "1. bunched in air, on a surface, embedded or enclosed (methods A to F)";
const TIGHTEST: Record<string, string> = { D1: "multi-core cables, one per duct: ducts touching", D2: "touching" };

type Attempt = { key: Fix["key"]; params: Fix["params"]; state: ProjectState };

/** Families of attempts, from the least to the most costly; in one family the
 * first that works is kept. */
function attempts(state: ProjectState, item: Item, results: Map<string, ElementResult>): Attempt[][] {
  const replace = (id: string, change: Partial<Item>) => ({
    ...state,
    items: state.items.map((i) => (i.id === id ? ({ ...i, ...change } as Item) : i)),
  });
  const families: Attempt[][] = [];
  const imposed = {
    rated_current_a: null,
    section_mm2: null,
    parallel_cables: null,
    ...(item.kind === "board" ? { magnetic_setting_a: null } : {}),
  };
  if (Object.keys(imposed).some((key) => (item as unknown as Record<string, unknown>)[key] != null))
    families.push([{ key: "automatic", params: {}, state: replace(item.id, imposed) }]);
  if (item.curve !== "B")
    families.push(
      (item.curve === "D" ? (["C", "B"] as const) : (["B"] as const)).map((curve) => ({
        key: "curve",
        params: { curve },
        state: replace(item.id, { curve }),
      })),
    );
  if (item.laying.insulation === "PVC")
    families.push([{ key: "insulation", params: {}, state: replace(item.id, { laying: { ...item.laying, insulation: "XLPE" } }) }]);
  if (item.laying.conductor_material === "aluminium")
    families.push([{ key: "copper", params: {}, state: replace(item.id, { laying: { ...item.laying, conductor_material: "copper" } }) }]);
  const feeder = item.kind === "load" ? item.board : item.parent;
  const upstream = state.items.find((i): i is BoardItem => i.id === feeder && i.kind === "board");
  const section = upstream && results.get(upstream.name.trim())?.section_mm2;
  if (upstream && section)
    families.push(
      SECTIONS.filter((s) => s > section)
        .slice(0, 5)
        .map((to) => ({ key: "upstream", params: { board: upstream.name, from: section, to }, state: replace(upstream.id, { section_mm2: to }) })),
    );
  // Parallel cables form a group: with no arrangement given, the least favourable one.
  const given = item.laying.grouping_arrangement;
  const arrangement = given ?? TIGHTEST[item.laying.method] ?? BUNCHED;
  const cables = results.get(item.name.trim())?.parallel ?? 1;
  families.push(
    [...(given ? [] : [null]), cables + 1, cables + 2, cables + 3]
      .filter((n) => n === null || n <= 8)
      .map((n) => ({
        key: "parallel",
        params: { arrangement },
        state: replace(item.id, { parallel_cables: n, section_mm2: null, laying: { ...item.laying, grouping_arrangement: arrangement } }),
      })),
  );
  return families;
}

export async function findFixes(
  state: ProjectState,
  item: Item,
  results: Map<string, ElementResult>,
  design: (state: ProjectState) => Promise<ProjectResult | null>,
): Promise<Fix[]> {
  const fixes: Fix[] = [];
  for (const family of attempts(state, item, results)) {
    for (const attempt of family) {
      const result = await design(attempt.state);
      const after = result?.elements.find((e) => e.name === item.name.trim());
      const breaks = result?.elements.some((e) => !e.compliant && results.get(e.name)?.compliant);
      if (!after?.compliant || breaks || (attempt.key === "parallel" && after.parallel < 2)) continue;
      fixes.push({ ...attempt, after });
      break;
    }
  }
  return fixes;
}
