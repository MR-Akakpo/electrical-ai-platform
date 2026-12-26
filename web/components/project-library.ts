import { HEADER_KEY, EMPTY_HEADER, readHeader, toHeader, type Header } from "./project-report";
import { STORAGE_KEY, blankProject, exampleProject, isProjectState, newId, payload, type ProjectState } from "./project-model";

/** Several projects in this browser. The open one stays under STORAGE_KEY and
 * HEADER_KEY; the library holds the others. */
export type SavedProject = { id: string; savedAt: string; state: ProjectState; header: Header };

const LIBRARY_KEY = "projects-v1";
export const BASELINE_KEY = "baseline-v1";

export function readLibrary(): SavedProject[] {
  try {
    const saved: unknown = JSON.parse(window.localStorage.getItem(LIBRARY_KEY) ?? "[]");
    if (!Array.isArray(saved)) return [];
    return (saved as Partial<SavedProject>[]).flatMap((p) =>
      p && typeof p.id === "string" && isProjectState(p.state)
        ? [{ id: p.id, savedAt: String(p.savedAt ?? ""), state: p.state, header: toHeader(p.header) }]
        : [],
    );
  } catch {
    return [];
  }
}

const writeLibrary = (projects: SavedProject[]) => window.localStorage.setItem(LIBRARY_KEY, JSON.stringify(projects));

/** The open project as last saved; null if there is nothing of the visitor's in it. */
function openProject(): SavedProject | null {
  try {
    const state: unknown = JSON.parse(window.localStorage.getItem(STORAGE_KEY) ?? "null");
    if (!isProjectState(state)) return null;
    const header = readHeader();
    const content = JSON.stringify(payload(state));
    const untouched = [exampleProject(), blankProject()].some((p) => JSON.stringify(payload(p)) === content);
    if (untouched && !header.project && !header.reference && !header.revisions.length) return null;
    return { id: newId("p"), savedAt: new Date().toISOString(), state, header };
  } catch {
    return null;
  }
}

/** Puts the open project away, then opens another one. The open project is
 * replaced only once its copy is written: a full storage throws before that. */
export function startProject(state: ProjectState, header?: Header): void {
  const current = openProject();
  if (current) writeLibrary([current, ...readLibrary()]);
  const { author, checker, approver } = readHeader();
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  window.localStorage.setItem(HEADER_KEY, JSON.stringify(header ?? { ...EMPTY_HEADER, author, checker, approver }));
  window.localStorage.removeItem(BASELINE_KEY);
}

export function openSaved(id: string): void {
  const target = readLibrary().find((p) => p.id === id);
  if (!target) return;
  startProject(target.state, target.header);
  removeSaved(id);
}

export function removeSaved(id: string): void {
  writeLibrary(readLibrary().filter((p) => p.id !== id));
}

/** A copy of the open project beside it, to study a variant and compare. */
export function saveCopy(state: ProjectState, header: Header, name: string): void {
  const copy = { id: newId("p"), savedAt: new Date().toISOString(), state, header: { ...header, project: name } };
  writeLibrary([copy, ...readLibrary()]);
}
