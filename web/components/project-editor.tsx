"use client";

import { Fragment, useEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from "react";

import { refusal } from "@/i18n/errors";
import { workspaceText } from "@/i18n/workspace";
import type { Locale } from "@/i18n/messages";
import { fill, projectText, type ProjectText } from "@/i18n/project";
import { VALUES, fieldLabel, pick } from "@/i18n/tools";

import { AssistantPanel } from "./assistant/panel";
import { Menu } from "./menu";
import { Diagram, deviceLabel, placeAll } from "./project-diagram";
import { diagramDxf } from "./project-dxf";
import { OriginSummary } from "./project-summary";
import { designProject } from "./project-api";
import { BASELINE_KEY, startProject } from "./project-library";
import { LibraryDialog } from "./project-library-dialog";
import { ProjectReview } from "./project-review";
import { CircuitTable, type CellPatch } from "./project-table";
import { DiagramFrame, ViewSwitch, savedView, type ViewName } from "./project-view";
import { useHistory } from "./use-history";
import { compareProjects, type Baseline } from "./project-compare";
import { ComparisonTable } from "./project-compare-view";
import { CataloguePanel } from "./catalogue-panel";
import { buildDossier, reportHtml } from "./dossier";
import {
  COLUMN_FIELDS,
  POWER_UNITS,
  detectMapping,
  parseDelimited,
  previewRows,
  readTableFile,
  type ColumnField,
  type ImportedLoad,
  type Mapping,
  type PowerUnit,
} from "./load-import";
import {
  ARC_DEFAULT,
  ARC_PRESETS,
  type ArcFlashData,
  METHODS,
  STORAGE_KEY,
  TYPICAL_LOADS,
  blankProject,
  board,
  boards,
  childrenOf,
  descendants,
  duplicateName,
  exampleProject,
  isProjectState,
  laying,
  load,
  newId,
  importLoads,
  payload,
  scheduleCsv,
  billOfQuantities,
  quantitiesCsv,
  uniqueName,
  type BoardItem,
  type ElementResult,
  type Item,
  type Laying,
  type LoadItem,
  type ProjectResult,
  type ProjectState,
  type Supply,
  times,
} from "./project-model";
import { HEADER_KEY, ProjectReport, nextRevisionIndex, readHeader, toHeader, type Header } from "./project-report";
import { messages } from "@/i18n/messages";

type Enums = { grouping: string[]; uses: string[]; supplies: string[]; dwelling: string[] };
const NO_ENUMS: Enums = { grouping: [], uses: ["other uses", "lighting"], supplies: [], dwelling: [] };

function subscribeNothing() {
  return () => {};
}

function readSaved(): ProjectState {
  try {
    const saved: unknown = JSON.parse(window.localStorage.getItem(STORAGE_KEY) ?? "null");
    if (isProjectState(saved)) return saved;
  } catch {
    /* a damaged save falls back to the example */
  }
  return exampleProject();
}

function enumOf(schema: unknown): string[] {
  const s = schema as { enum?: string[] } | undefined;
  return s?.enum ?? [];
}

function fmt(value: number | null | undefined, locale: Locale, digits = 1): string {
  if (value === null || value === undefined) return "–";
  return new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(value);
}

/** Field of the project named with its board or load: "Pompe, Longueur (m)". */
function requestLabel(path: (string | number)[], request: object, locale: Locale): string {
  const list = (request as Record<string, unknown>)[String(path[0])];
  const item = Array.isArray(list) ? (list[Number(path[1])] as { name?: string } | undefined) : undefined;
  return [item?.name, fieldLabel(path, locale)].filter(Boolean).join(", ");
}

/** Engine check texts use a decimal point: shown with the locale's separator. */
function decimals(textValue: string, locale: Locale): string {
  return locale === "en" ? textValue : textValue.replace(/(\d)\.(\d)/g, "$1,$2");
}

/** Brings a part of the screen into sight once it is drawn. */
function reveal(selector: string) {
  window.setTimeout(() => document.querySelector(selector)?.scrollIntoView({ block: "nearest", behavior: "smooth" }), 50);
}

function label(value: string, locale: Locale): string {
  return pick(VALUES[value], locale) ?? value;
}

export function ProjectEditor({ apiUrl, locale }: { apiUrl: string; locale: Locale }) {
  // The saved project lives in this browser: render it only once mounted.
  const mounted = useSyncExternalStore(subscribeNothing, () => true, () => false);
  const text = projectText[locale];
  const [session, setSession] = useState(0); // another project: a new editor, with its own history
  return (
    <section className="project" aria-labelledby="project-title">
      <h2 id="project-title">{text.title}</h2>
      <p className="no-print">{text.intro}</p>
      {mounted ? <Editor key={session} apiUrl={apiUrl} locale={locale} text={text} onSwitch={() => setSession((n) => n + 1)} /> : <p>{text.computing}</p>}
    </section>
  );
}

function readBaseline(): Baseline | null {
  try {
    const raw = window.localStorage.getItem(BASELINE_KEY);
    if (!raw) return null;
    const value = JSON.parse(raw) as Partial<Baseline>;
    return typeof value.label === "string" && isProjectState(value.state) ? { label: value.label, state: value.state, result: value.result ?? null } : null;
  } catch {
    return null;
  }
}

function Editor({ apiUrl, locale, text, onSwitch }: { apiUrl: string; locale: Locale; text: ProjectText; onSwitch: () => void }) {
  const work = workspaceText[locale];
  const { state, set: setState, undo, redo, canUndo, canRedo } = useHistory<ProjectState>(readSaved);
  const [selected, setSelected] = useState<string | null>(() => state.items[0]?.id ?? null);
  const [result, setResult] = useState<ProjectResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [enums, setEnums] = useState<Enums>(NO_ENUMS);
  const [pasting, setPasting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const [header, setHeader] = useState<Header>(readHeader);
  const [baseline, setBaseline] = useState<Baseline | null>(readBaseline);
  const baselineInput = useRef<HTMLInputElement>(null);
  const [view, setView] = useState<ViewName>(savedView);
  const [library, setLibrary] = useState(false);
  const [unsaved, setUnsaved] = useState(false);

  const duplicate = duplicateName(state);

  useEffect(() => {
    fetch(`${apiUrl}/openapi.json`)
      .then((r) => r.json())
      .then((spec: { components: { schemas: Record<string, { properties: Record<string, unknown> }> } }) => {
        const s = spec.components.schemas;
        setEnums({
          grouping: enumOf(s.ProjectLayingIn?.properties.grouping_arrangement),
          uses: enumOf(s.ProjectLoadIn?.properties.use),
          supplies: enumOf(s.ProjectIn?.properties.installation_type),
          dwelling: enumOf(s.ProjectLoadIn?.properties.dwelling_circuit),
        });
      })
      .catch(() => undefined);
  }, [apiUrl]);

  // Undo and redo from the keyboard, outside text fields (which keep their own).
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.isContentEditable)) return;
      if (!(e.ctrlKey || e.metaKey)) return;
      const key = e.key.toLowerCase();
      if (key === "z" && !e.shiftKey) {
        e.preventDefault();
        undo();
      } else if (key === "y" || (key === "z" && e.shiftKey)) {
        e.preventDefault();
        redo();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [undo, redo]);

  // Save and recalculate after every change (debounced).
  useEffect(() => {
    let full = false;
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      full = true;
    }
    if (duplicate) return;
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setUnsaved(full);
      setBusy(true);
      try {
        const answer = await designProject(apiUrl, state, locale, controller.signal);
        if ("refused" in answer) {
          setError(refusal(answer.refused, locale, (path) => requestLabel(path, payload(state), locale)) ?? String(answer.status));
        } else {
          setResult(answer.result);
          setError(null);
        }
      } catch (e) {
        if ((e as Error).name !== "AbortError") setError(String(e));
      } finally {
        if (!controller.signal.aborted) setBusy(false);
      }
    }, 350);
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [state, apiUrl, duplicate, locale]);

  const results = useMemo(() => new Map((result?.elements ?? []).map((e) => [e.name, e])), [result]);
  const item = state.items.find((i) => i.id === selected) ?? null;
  const stale = Boolean(error || duplicate);
  const diagramWidth = useMemo(() => placeAll(state).width, [state]);

  const counts = useMemo(() => {
    const elements = result?.elements ?? [];
    return {
      total: elements.length,
      ok: elements.filter((e) => e.compliant).length,
      ko: elements.filter((e) => !e.compliant).length,
      fixes: elements.reduce((n, e) => n + e.corrections.filter((c) => c.key.startsWith("section_raised")).length, 0),
    };
  }, [result]);

  function update(id: string, change: (item: Item) => Item) {
    setState((s) => ({ ...s, items: s.items.map((i) => (i.id === id ? change(i) : i)) }), `item:${id}`);
  }

  /** Cells of the table: one undo step for a pasted block, or for a burst of typing. */
  function editCells(patches: Map<string, CellPatch>) {
    setState(
      (s) => ({ ...s, items: s.items.map((i) => (patches.has(i.id) ? ({ ...i, ...patches.get(i.id) } as Item) : i)) }),
      patches.size === 1 ? `item:${[...patches.keys()][0]}` : null,
    );
  }

  /** One undo step: the same laying (each load keeps its own harmonics) or
   * curve on every load the board feeds directly. */
  function applyToLoads(board: BoardItem, change: { laying?: Laying; curve?: LoadItem["curve"] }) {
    setState(
      (s) => ({
        ...s,
        items: s.items.map((i) =>
          i.kind === "load" && i.board === board.id
            ? {
                ...i,
                ...(change.laying ? { laying: { ...change.laying, third_harmonic_percent: i.laying.third_harmonic_percent ?? null } } : {}),
                ...(change.curve ? { curve: change.curve } : {}),
              }
            : i,
        ),
      }),
      `bulk:${board.id}`,
    );
  }

  function updateSupply(change: Partial<Supply>) {
    setState((s) => ({ ...s, supply: { ...s.supply, ...change } }), "supply");
  }

  function add(kind: "board" | "load", parent: BoardItem) {
    const name = uniqueName(state, kind === "board" ? "TD" : text.load);
    const created = kind === "board" ? board(name, parent.id, 20, laying("C")) : load(name, parent.id, 3, 0.9, 1, 20, laying("B1"));
    setState((s) => ({ ...s, items: [...s.items, created] }));
    setSelected(created.id);
  }

  function duplicateItem(source: LoadItem) {
    const copy: LoadItem = { ...source, id: newId("l"), name: uniqueName(state, source.name), laying: { ...source.laying } };
    setState((s) => {
      const index = s.items.findIndex((i) => i.id === source.id);
      const items = [...s.items];
      items.splice(index + 1, 0, copy);
      return { ...s, items };
    });
    setSelected(copy.id);
  }

  function remove(target: Item) {
    setState((s) => ({ ...s, items: s.items.filter((i) => i.id !== target.id) }));
    setSelected(target.kind === "load" ? target.board : target.parent);
  }

  /** The open project goes to the library first. */
  function replaceProject(next: ProjectState, nextHeader?: Header) {
    try {
      startProject(next, nextHeader);
      onSwitch();
    } catch {
      setNotice(work.storageFull);
    }
  }

  function saveHeader(next: Header) {
    setHeader(next);
    window.localStorage.setItem(HEADER_KEY, JSON.stringify(next));
  }

  function exportJson() {
    // The cartouche (with its revisions) travels with the project file.
    download(`${projectFileName()}.json`, JSON.stringify({ ...state, header }, null, 2), "application/json");
  }

  function exportCsv() {
    if (!result) return;
    download(`${projectFileName()}-carnet-de-cables.csv`, scheduleCsv(state, result, locale, text.scheduleHeader), "text/csv;charset=utf-8");
  }

  function exportQuantities() {
    if (!result) return;
    const csv = quantitiesCsv(billOfQuantities(state, result), locale, text.quantitiesHeader, (n) => (n === 1 ? text.single : text.three));
    download(`${projectFileName()}-metre-des-cables.csv`, csv, "text/csv;charset=utf-8");
  }

  function exportDxf() {
    download(`${projectFileName()}-schema-unifilaire.dxf`, diagramDxf(state, results, header, locale, text), "application/dxf");
  }

  /** Everything the study delivers, in one archive (see dossier.ts). */
  function exportDossier() {
    if (!result) return;
    const base = projectFileName();
    const archive = buildDossier(
      {
        state,
        result,
        base,
        locale,
        revision: header.revisions.at(-1)?.index ?? null,
        projectJson: JSON.stringify({ ...state, header }, null, 2),
        scheduleCsv: scheduleCsv(state, result, locale, text.scheduleHeader),
        quantitiesCsv: quantitiesCsv(billOfQuantities(state, result), locale, text.quantitiesHeader, (n) => (n === 1 ? text.single : text.three)),
        dxf: diagramDxf(state, results, header, locale, text),
        noteHtml: reportHtml(header.project || text.reportTitle, locale),
      },
      text.dossier,
    );
    const url = URL.createObjectURL(new Blob([archive.slice().buffer], { type: "application/zip" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `${base}-${text.dossier.files.archive}`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function importJson(file: File) {
    file
      .text()
      .then((content) => {
        const parsed: unknown = JSON.parse(content);
        if (!isProjectState(parsed)) throw new Error("invalid");
        const { header: saved, ...project } = parsed as typeof parsed & { header?: unknown };
        replaceProject(project, saved === undefined ? undefined : toHeader(saved));
      })
      .catch(() => setNotice(text.importFailed));
  }

  async function loadBaseline(file: File) {
    try {
      const parsed: unknown = JSON.parse(await file.text());
      if (!isProjectState(parsed)) throw new Error("invalid");
      const { header: saved, ...project } = parsed as typeof parsed & { header?: unknown };
      const index = toHeader(saved).revisions.at(-1)?.index;
      const label = index || file.name.replace(/\.json$/i, "");
      await compareWith(project, label);
    } catch {
      setNotice(text.compareFailed);
    }
  }

  async function compareWith(project: ProjectState, label: string) {
    setBaseline({ label, state: project, result: null });
    setNotice(null);
    try {
      const answer = await designProject(apiUrl, project, locale);
      const computed = "result" in answer ? answer.result : null;
      const next = { label, state: project, result: computed };
      setBaseline(next);
      window.localStorage.setItem(BASELINE_KEY, JSON.stringify(next));
    } catch {
      setNotice(text.compareFailed);
    }
  }

  function clearBaseline() {
    setBaseline(null);
    window.localStorage.removeItem(BASELINE_KEY);
  }

  const comparison = useMemo(
    () => (baseline && result && !stale ? compareProjects(baseline, state, result, locale) : null),
    [baseline, state, result, stale, locale],
  );

  function printReport() {
    document.body.dataset.print = "project";
    window.print();
    delete document.body.dataset.print;
  }

  const firstFault = result?.elements.find((e) => !e.compliant);
  const goToFault = () => {
    const target = firstFault && state.items.find((i) => i.name.trim() === firstFault.name);
    if (target) setSelected(target.id);
    setView("review");
  };

  return (
    <>
      <div className="project-toolbar no-print">
        <Menu label={text.menuProject}>
          <button type="button" onClick={() => setLibrary(true)}>
            {work.myProjects}
          </button>
          <button type="button" onClick={() => replaceProject(blankProject())}>
            {text.blank}
          </button>
          <button type="button" onClick={() => replaceProject(exampleProject())}>
            {text.example}
          </button>
          <button type="button" onClick={() => fileInput.current?.click()}>
            {text.importJson}
          </button>
          <button type="button" onClick={exportJson}>
            {text.exportJson}
          </button>
          <button type="button" onClick={() => baselineInput.current?.click()}>
            {text.compare}
          </button>
        </Menu>
        <input
          ref={fileInput}
          type="file"
          accept="application/json,.json"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) importJson(file);
            e.target.value = "";
          }}
        />
        <input
          ref={baselineInput}
          type="file"
          accept="application/json,.json"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void loadBaseline(file);
            e.target.value = "";
          }}
        />
        <button type="button" onClick={() => setPasting((p) => !p)} aria-expanded={pasting}>
          {text.paste}
        </button>
        <button type="button" onClick={undo} disabled={!canUndo} title="Ctrl+Z" aria-keyshortcuts="Control+Z">
          {text.undo}
        </button>
        <button type="button" onClick={redo} disabled={!canRedo} title="Ctrl+Y" aria-keyshortcuts="Control+Y">
          {text.redo}
        </button>
        <button type="button" className="project-name" onClick={() => setLibrary(true)} title={work.myProjects}>
          {header.project || work.unnamed}
        </button>
        <span className="project-saved" title={work.storageHint}>{text.saved}</span>
        <Menu label={text.menuExport}>
          <button type="button" onClick={exportCsv} disabled={!result || stale}>
            {text.exportCsv}
          </button>
          <button type="button" onClick={exportQuantities} disabled={!result || stale}>
            {text.exportQuantities}
          </button>
          <button type="button" onClick={exportDxf} disabled={!result || stale}>
            {text.exportDxf}
          </button>
        </Menu>
        <button type="button" onClick={exportDossier} disabled={!result || stale}>
          {text.exportDossier}
        </button>
        <button type="button" className="primary" onClick={printReport} disabled={!result || stale}>
          {text.print}
        </button>
      </div>
      <AssistantPanel state={state} result={stale || busy ? null : result} locale={locale} onApply={setState} onReplace={replaceProject} />

      {library && (
        <LibraryDialog
          state={state}
          header={header}
          locale={locale}
          onRename={(project) => saveHeader({ ...header, project })}
          onSwitch={onSwitch}
          onCompare={(project, name) => {
            setLibrary(false);
            void compareWith(project.state, name);
            reveal(".compare-panel");
          }}
          onClose={() => setLibrary(false)}
        />
      )}
      {unsaved && (
        <p className="error no-print" role="alert">
          {work.storageFull}
        </p>
      )}

      {pasting && (
        <PastePanel
          text={text}
          onCancel={() => setPasting(false)}
          onApply={(loads) => {
            setState(importLoads(state, loads));
            setPasting(false);
            setNotice(null);
          }}
        />
      )}
      {notice && (
        <p className="error no-print" role="alert">
          {notice}
        </p>
      )}

      <div className="project-status no-print" aria-live="polite">
        <ViewSwitch view={view} onChange={setView} review={counts.ko && !stale ? `${work.review} (${counts.ko})` : work.review} text={text} />
        {busy && <span className="pill">{text.computing}</span>}
        {duplicate && <span className="pill pill-error">{fill(text.duplicateName, { name: duplicate })}</span>}
        {error && !duplicate && <span className="pill pill-error">{text.stale}</span>}
        {result && !stale && (
          <>
            <span className={`pill ${counts.ko ? "pill-error" : "pill-ok"}`}>
              {counts.ko ? fill(text.summary, counts) : text.allCompliant}
            </span>
            {firstFault && (
              <button type="button" className="link" onClick={goToFault}>
                {text.showFaults}
              </button>
            )}
          </>
        )}
      </div>
      {error && !duplicate && (
        <p className="error no-print" role="alert">
          {error}
        </p>
      )}

      {result?.summary && !stale && <OriginSummary summary={result.summary} locale={locale} text={text} />}

      <div className="project-layout no-print">
        {view === "table" ? (
          <CircuitTable
            state={state}
            results={results}
            selected={selected}
            stale={stale}
            locale={locale}
            text={text}
            onSelect={setSelected}
            onEdit={editCells}
            onAddLoad={(parent) => add("load", parent)}
          />
        ) : view === "review" ? (
          <ProjectReview
            state={state}
            result={result}
            results={results}
            stale={stale}
            locale={locale}
            text={text}
            valueLabel={(value) => label(value, locale)}
            decimals={(value) => decimals(value, locale)}
            design={async (candidate) => {
              const answer = await designProject(apiUrl, candidate, locale);
              return "result" in answer ? answer.result : null;
            }}
            onShow={(id) => {
              setSelected(id);
              reveal(".item-panel");
            }}
            onApply={(next) => setState(next)}
          />
        ) : (
          <DiagramFrame width={diagramWidth} selected={selected} stale={stale} text={text}>
            {(scale) => <Diagram state={state} results={results} selected={selected} onSelect={setSelected} locale={locale} text={text} scale={scale} />}
          </DiagramFrame>
        )}
        <aside className="project-panel">
          <HeaderForm
            header={header}
            locale={locale}
            text={text}
            onChange={saveHeader}
          />
          <SupplyForm supply={state.supply} boards={boards(state)} onChange={updateSupply} enums={enums} locale={locale} text={text} />
          <CataloguePanel catalogue={state.catalogue ?? []} onChange={(catalogue) => setState((s) => ({ ...s, catalogue }), "catalogue")} text={text} />
          {item ? (
            <ItemPanel
              key={item.id}
              item={item}
              state={state}
              result={results.get(item.name.trim())}
              stale={stale}
              enums={enums}
              locale={locale}
              text={text}
              onChange={(change) => update(item.id, change)}
              onAdd={add}
              onDuplicate={duplicateItem}
              onRemove={remove}
              onApplyToLoads={applyToLoads}
            />
          ) : (
            <p className="muted">{text.selectHint}</p>
          )}
        </aside>
      </div>

      {baseline && (
        <section className="compare-panel no-print">
          <div className="panel-title">
            <h3>{fill(text.compareTitle, { label: baseline.label })}</h3>
            <button type="button" onClick={clearBaseline}>
              {text.compareClear}
            </button>
          </div>
          {comparison ? <ComparisonTable comparison={comparison} label={baseline.label} text={text} /> : <p>{text.compareComputing}</p>}
        </section>
      )}
      {result && !stale && (
        <ProjectReport
          header={header}
          state={state}
          result={result}
          results={results}
          locale={locale}
          text={text}
          comparison={comparison && baseline ? { label: baseline.label, data: comparison } : null}
        />
      )}
    </>
  );
}

function HeaderForm({
  header,
  onChange,
  locale,
  text,
}: {
  header: Header;
  onChange: (header: Header) => void;
  locale: Locale;
  text: ProjectText;
}) {
  const labels = messages[locale].report;
  return (
    <details className="panel-block">
      <summary>
        {text.cartouche}
        {header.project ? ` : ${header.project}` : ""}
      </summary>
      <div className="fields">
        {(["project", "reference", "author", "checker", "approver"] as const).map((key) => (
          <Field key={key} label={key === "checker" ? text.checker : key === "approver" ? text.approver : labels[key]}>
            <input value={header[key]} maxLength={120} onChange={(e) => onChange({ ...header, [key]: e.target.value })} />
          </Field>
        ))}
      </div>
      <h4>{text.revisions}</h4>
      {header.revisions.map((r, i) => {
        const setRevision = (patch: Partial<typeof r>) =>
          onChange({ ...header, revisions: header.revisions.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
        return (
          <div className="fields revision" key={i}>
            <Field label={text.revisionIndex}>
              <input value={r.index} maxLength={4} onChange={(e) => setRevision({ index: e.target.value })} />
            </Field>
            <Field label={labels.date}>
              <input type="date" value={r.date} onChange={(e) => setRevision({ date: e.target.value })} />
            </Field>
            <Field label={text.revisionNote}>
              <input value={r.note} maxLength={160} onChange={(e) => setRevision({ note: e.target.value })} />
            </Field>
            <button type="button" className="danger" onClick={() => onChange({ ...header, revisions: header.revisions.filter((_, j) => j !== i) })}>
              {text.remove}
            </button>
          </div>
        );
      })}
      <button
        type="button"
        onClick={() =>
          onChange({
            ...header,
            revisions: [
              ...header.revisions,
              { index: nextRevisionIndex(header.revisions), date: new Date().toISOString().slice(0, 10), note: header.revisions.length ? "" : text.firstIssue },
            ],
          })
        }
      >
        {text.addRevision}
      </button>
    </details>
  );
}

function projectFileName(): string {
  try {
    const header = JSON.parse(window.localStorage.getItem("report-header") ?? "{}") as { project?: string };
    const name = (header.project ?? "").trim().replace(/[^\p{L}\p{N}_-]+/gu, "-");
    return name || "projet";
  } catch {
    return "projet";
  }
}

function download(name: string, content: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

function PastePanel({ text, onApply, onCancel }: { text: ProjectText; onApply: (loads: ImportedLoad[]) => void; onCancel: () => void }) {
  const [content, setContent] = useState("");
  const [rows, setRows] = useState<string[][]>([]);
  const [mapping, setMapping] = useState<Mapping | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [ifc, setIfc] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  const load = (table: string[][]) => {
    setRows(table);
    setMapping(table.length ? detectMapping(table) : null);
  };
  const preview = mapping ? previewRows(rows, mapping) : [];
  const ready = preview.filter((r) => r.load).map((r) => r.load as ImportedLoad);
  const columns = mapping?.headerRow !== null && mapping ? rows[mapping.headerRow] : (rows[0] ?? []).map((_, i) => `${i + 1}`);
  const setCell = (row: number, column: number, value: string) =>
    setRows((current) => current.map((r, i) => (i === row ? Object.assign([...r], { [column]: value }) : r)));
  const setColumn = (field: ColumnField, value: string) => {
    if (!mapping) return;
    const next = { ...mapping.columns };
    if (value === "") delete next[field];
    else next[field] = Number(value);
    setMapping({ ...mapping, columns: next });
  };
  return (
    <div className="paste-panel no-print">
      <label htmlFor="paste-area">{text.pasteHelp}</label>
      <div className="row">
        <button type="button" onClick={() => file.current?.click()}>
          {text.importFile}
        </button>
        <input
          ref={file}
          type="file"
          accept=".xlsx,.csv,.txt,.ifc,text/csv"
          hidden
          onChange={async (e) => {
            const chosen = e.target.files?.[0];
            e.target.value = "";
            if (!chosen) return;
            try {
              setFailure(null);
              load(await readTableFile(chosen, { source: text.ifcSource, estimated: text.ifcEstimated }));
              setIfc(/\.ifc$/i.test(chosen.name));
            } catch (error) {
              setFailure(error instanceof Error && error.message === "xls" ? text.importXls : text.importError);
            }
          }}
        />
      </div>
      <textarea
        id="paste-area"
        rows={5}
        value={content}
        onChange={(e) => {
          setContent(e.target.value);
          load(e.target.value.trim() ? parseDelimited(e.target.value) : []);
        }}
        placeholder={"Repère\tTableau\tPuissance (kW)\tcos φ\tPhases\tLongueur (m)\nÉclairage hall\tTD Bureaux\t1,2\t0,9\t1\t25"}
      />
      {ifc && <p className="hint">{text.ifcNote}</p>}
      {failure && (
        <p className="error" role="alert">
          {failure}
        </p>
      )}
      {mapping && (
        <>
          <h4>{text.importDetected}</h4>
          <div className="fields">
            {COLUMN_FIELDS.map((field) => (
              <Field key={field} label={text.importFields[field] ?? field}>
                <select value={mapping.columns[field] ?? ""} onChange={(e) => setColumn(field, e.target.value)}>
                  <option value="">{text.importNone}</option>
                  {columns.map((name, i) => (
                    <option key={i} value={i}>
                      {name || `${i + 1}`}
                    </option>
                  ))}
                </select>
              </Field>
            ))}
            <Field label={text.importUnit}>
              <select
                value={mapping.powerUnit ?? ""}
                onChange={(e) => setMapping({ ...mapping, powerUnit: (e.target.value || null) as PowerUnit | null })}
              >
                <option value="">–</option>
                {POWER_UNITS.map((u) => (
                  <option key={u} value={u}>
                    {u}
                  </option>
                ))}
              </select>
            </Field>
            <label className="check">
              <input type="checkbox" checked={mapping.unitPower} onChange={(e) => setMapping({ ...mapping, unitPower: e.target.checked })} />
              {text.importUnitPower}
            </label>
          </div>
          <p role="status">
            {preview.length === ready.length
              ? fill(text.importAllReady, { n: ready.length })
              : fill(text.importReady, { n: ready.length, m: preview.length - ready.length })}
          </p>
          <div className="import-preview">
            <table className="schedule">
              <thead>
                <tr>
                  <th scope="col">{text.importLine}</th>
                  {columns.map((name, i) => (
                    <th key={i} scope="col">
                      {name || `${i + 1}`}
                    </th>
                  ))}
                  <th scope="col">{text.importStatus}</th>
                </tr>
              </thead>
              <tbody>
                {preview.slice(0, 200).map((r) => (
                  <tr key={r.line} className={r.load ? "" : "row-flagged"}>
                    <td className="num">{r.line}</td>
                    {columns.map((_, i) => (
                      <td key={i}>
                        {r.load ? (
                          (r.cells[i] ?? "")
                        ) : (
                          <input
                            className="cell-edit"
                            aria-label={`${text.importLine} ${r.line}, ${columns[i] || i + 1}`}
                            value={r.cells[i] ?? ""}
                            onChange={(e) => setCell(r.line - 1, i, e.target.value)}
                          />
                        )}
                      </td>
                    ))}
                    <td className={r.load ? "status-ok" : "status-fail"}>
                      {r.load ? text.importOk : r.issues.map((x) => text.importIssues[x] ?? x).join(", ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      <div className="row">
        <button type="button" className="primary" onClick={() => onApply(ready)} disabled={ready.length === 0}>
          {fill(text.importApply, { n: ready.length })}
        </button>
        <button type="button" onClick={onCancel}>
          {text.cancel}
        </button>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ form fields

function Field({ label: name, children }: { label: string; children: ReactNode }) {
  return (
    <label className="field">
      <span>{name}</span>
      {children}
    </label>
  );
}

function NumberInput({
  value,
  onChange,
  min,
  max,
  step = "any",
  optional = false,
  placeholder,
}: {
  value: number | null;
  onChange: (value: number | null) => void;
  min?: number;
  max?: number;
  step?: string;
  optional?: boolean;
  placeholder?: string;
}) {
  // Keeps what is typed (e.g. "0," on the way to "0,85") while sending numbers;
  // shows a decimal comma except in English.
  const show = (v: number | null) =>
    v === null ? "" : document.documentElement.lang === "en" ? String(v) : String(v).replace(".", ",");
  const [draft, setDraft] = useState(() => show(value));
  const [last, setLast] = useState(value);
  if (value !== last) {
    setLast(value);
    setDraft(show(value));
  }
  return (
    <input
      inputMode="decimal"
      value={draft}
      placeholder={placeholder}
      onChange={(e) => {
        const raw = e.target.value;
        setDraft(raw);
        if (!raw.trim() && optional) {
          setLast(null);
          onChange(null);
          return;
        }
        const n = Number(raw.replace(",", "."));
        if (Number.isFinite(n) && (min === undefined || n >= min) && (max === undefined || n <= max)) {
          setLast(n);
          onChange(n);
        }
      }}
      data-step={step}
      aria-invalid={draft.trim() !== "" && !Number.isFinite(Number(draft.replace(",", ".")))}
    />
  );
}

function Select<T extends string | number>({
  value,
  options,
  onChange,
}: {
  value: T;
  options: { value: T; label: string }[];
  onChange: (value: T) => void;
}) {
  return (
    <select
      value={String(value)}
      onChange={(e) => {
        const found = options.find((o) => String(o.value) === e.target.value);
        if (found) onChange(found.value);
      }}
    >
      {options.map((o) => (
        <option key={String(o.value)} value={String(o.value)}>
          {o.label}
        </option>
      ))}
    </select>
  );
}

function SupplyForm({
  supply,
  boards: boardList,
  onChange,
  enums,
  locale,
  text,
}: {
  supply: Supply;
  boards: BoardItem[];
  onChange: (change: Partial<Supply>) => void;
  enums: Enums;
  locale: Locale;
  text: ProjectText;
}) {
  return (
    <details className="panel-block">
      <summary>
        {text.supply} : {(supply.transformers ?? 1) > 1 ? `${supply.transformers} × ` : ""}
        {fmt(supply.kva, locale, 0)} kVA · {supply.earthing} · {supply.standard === "nf_c_15_100" ? "NF C 15-100" : "IEC 60364"}
      </summary>
      <div className="fields">
        <Field label={text.standard}>
          <Select
            value={supply.standard ?? "iec"}
            options={[
              { value: "iec" as const, label: text.standardIec },
              { value: "nf_c_15_100" as const, label: text.standardNf },
            ]}
            onChange={(v) => onChange({ standard: v })}
          />
        </Field>
        <Field label={text.transformerKva}>
          <NumberInput value={supply.kva} min={1} onChange={(v) => v && onChange({ kva: v })} />
        </Field>
        <Field label={text.transformers}>
          <Select
            value={supply.transformers ?? 1}
            options={[1, 2, 3, 4].map((n) => ({ value: n, label: String(n) }))}
            onChange={(n) => onChange({ transformers: n, transformers_min: n > 1 ? Math.min(supply.transformers_min ?? n - 1, n) : null })}
          />
        </Field>
        {(supply.transformers ?? 1) > 1 && (
          <>
            <Field label={text.transformersMin}>
              <Select
                value={supply.transformers_min ?? supply.transformers ?? 1}
                options={Array.from({ length: supply.transformers ?? 1 }, (_, k) => k + 1).map((n) => ({ value: n, label: String(n) }))}
                onChange={(n) => onChange({ transformers_min: n })}
              />
            </Field>
            <p className="hint">{text.transformersHint}</p>
          </>
        )}
        <Field label={text.ukr}>
          <NumberInput value={supply.ukr} min={0.5} max={20} onChange={(v) => v && onChange({ ukr: v })} />
        </Field>
        <Field label={text.losses}>
          <NumberInput value={supply.losses_w} min={0} onChange={(v) => v !== null && onChange({ losses_w: v })} />
        </Field>
        <Field label={text.mvVoltage}>
          <NumberInput value={supply.mv_kv} min={1} max={230} onChange={(v) => v && onChange({ mv_kv: v })} />
        </Field>
        <Field label={text.mvScMax}>
          <NumberInput value={supply.mv_sc_max_ka} min={0.1} onChange={(v) => v && onChange({ mv_sc_max_ka: v })} />
        </Field>
        <Field label={text.mvScMin}>
          <NumberInput value={supply.mv_sc_min_ka} min={0.1} onChange={(v) => v && onChange({ mv_sc_min_ka: v })} />
        </Field>
        <Field label={text.lvVoltage}>
          <NumberInput value={supply.lv_v} min={100} max={1000} onChange={(v) => v && onChange({ lv_v: v })} />
        </Field>
        <Field label={text.earthing}>
          <Select
            value={supply.earthing}
            options={(["TN", "TT", "IT"] as const).map((v) => ({ value: v, label: v }))}
            onChange={(v) => onChange({ earthing: v })}
          />
        </Field>
        {enums.supplies.length > 0 && (
          <Field label={text.installationType}>
            <Select
              value={supply.installation_type}
              options={enums.supplies.map((v) => ({ value: v, label: label(v, locale) }))}
              onChange={(v) => onChange({ installation_type: v })}
            />
          </Field>
        )}
        <Field label={text.targetPf}>
          <NumberInput value={supply.target_pf ?? null} min={0.5} max={1} optional onChange={(v) => onChange({ target_pf: v })} />
        </Field>
        <label className="check">
          <input
            type="checkbox"
            checked={Boolean(supply.generator)}
            onChange={(e) =>
              onChange({
                generator: e.target.checked && boardList[0] ? { board: boardList[0].id, kva: 100, ik_multiple: 3, xd_percent: null } : null,
              })
            }
          />
          {text.genEnable}
        </label>
        {supply.generator && (
          <>
            <p className="hint">{text.genHint}</p>
            <Field label={text.genBoard}>
              <Select
                value={supply.generator.board}
                options={boardList.map((b) => ({ value: b.id, label: b.name }))}
                onChange={(board) => supply.generator && onChange({ generator: { ...supply.generator, board } })}
              />
            </Field>
            <Field label={text.genKva}>
              <NumberInput
                value={supply.generator.kva}
                min={1}
                onChange={(v) => v && supply.generator && onChange({ generator: { ...supply.generator, kva: v } })}
              />
            </Field>
            <Field label={text.genIkMultiple}>
              <NumberInput
                value={supply.generator.ik_multiple}
                min={0.1}
                max={50}
                onChange={(v) => v && supply.generator && onChange({ generator: { ...supply.generator, ik_multiple: v } })}
              />
            </Field>
            <Field label={text.genXd}>
              <NumberInput
                value={supply.generator.xd_percent}
                min={1}
                max={100}
                optional
                onChange={(v) => supply.generator && onChange({ generator: { ...supply.generator, xd_percent: v } })}
              />
            </Field>
          </>
        )}
        <label className="check">
          <input
            type="checkbox"
            checked={Boolean(supply.ups)}
            onChange={(e) =>
              onChange({ ups: e.target.checked && boardList[0] ? { board: boardList[0].id, kva: null, ik_multiple: null, hold_ms: null } : null })
            }
          />
          {text.upsEnable}
        </label>
        {supply.ups && (
          <>
            <p className="hint">{text.upsHint}</p>
            <Field label={text.upsBoard}>
              <Select
                value={supply.ups.board}
                options={boardList.map((b) => ({ value: b.id, label: b.name }))}
                onChange={(board) => supply.ups && onChange({ ups: { ...supply.ups, board } })}
              />
            </Field>
            <Field label={text.upsKva}>
              <NumberInput value={supply.ups.kva} min={0.1} optional placeholder={text.toEnter} onChange={(v) => supply.ups && onChange({ ups: { ...supply.ups, kva: v } })} />
            </Field>
            <Field label={text.upsIkMultiple}>
              <NumberInput
                value={supply.ups.ik_multiple}
                min={0.1}
                max={20}
                optional
                placeholder={text.toEnter}
                onChange={(v) => supply.ups && onChange({ ups: { ...supply.ups, ik_multiple: v } })}
              />
            </Field>
            <Field label={text.upsHold}>
              <NumberInput value={supply.ups.hold_ms} min={1} max={60000} optional onChange={(v) => supply.ups && onChange({ ups: { ...supply.ups, hold_ms: v } })} />
            </Field>
          </>
        )}
        {supply.earthing === "TT" && (
          <>
            <Field label={text.rcd}>
              <NumberInput value={supply.rcd_ma} min={1} optional onChange={(v) => onChange({ rcd_ma: v })} />
            </Field>
            <Field label={text.earthResistance}>
              <NumberInput value={supply.ra_ohm} min={0.01} optional onChange={(v) => onChange({ ra_ohm: v })} />
            </Field>
          </>
        )}
      </div>
    </details>
  );
}

function LayingFields({
  value,
  onChange,
  enums,
  locale,
  text,
  threePhase,
}: {
  threePhase: boolean;
  value: Laying;
  onChange: (value: Laying) => void;
  enums: Enums;
  locale: Locale;
  text: ProjectText;
}) {
  const set = (change: Partial<Laying>) => onChange({ ...value, ...change });
  return (
    <>
      <Field label={text.method}>
        <Select value={value.method} options={METHODS.map((m) => ({ value: m, label: m }))} onChange={(m) => set({ method: m })} />
      </Field>
      <Field label={text.material}>
        <Select
          value={value.conductor_material}
          options={(["copper", "aluminium"] as const).map((m) => ({ value: m, label: label(m, locale) }))}
          onChange={(m) => set({ conductor_material: m })}
        />
      </Field>
      <Field label={text.insulation}>
        <Select
          value={value.insulation}
          options={(["PVC", "XLPE", "EPR"] as const).map((m) => ({ value: m, label: m }))}
          onChange={(m) => set({ insulation: m })}
        />
      </Field>
      <Field label={text.ambient}>
        <NumberInput value={value.ambient_temperature_c} min={-40} max={90} onChange={(v) => v !== null && set({ ambient_temperature_c: v })} />
      </Field>
      <Field label={text.circuits}>
        <NumberInput
          value={value.circuits_in_group}
          min={1}
          max={50}
          onChange={(v) => v && set({ circuits_in_group: Math.round(v), grouping_arrangement: value.grouping_arrangement ?? enums.grouping[0] ?? null })}
        />
      </Field>
      {threePhase && !["F", "G"].includes(value.method) && (
        <Field label={text.harmonics}>
          <NumberInput
            value={value.third_harmonic_percent ?? null}
            min={0}
            max={100}
            optional
            placeholder="0"
            onChange={(v) => set({ third_harmonic_percent: v })}
          />
        </Field>
      )}
      {enums.grouping.length > 0 &&
        (value.circuits_in_group > 1 ? (
          <Field label={text.arrangement}>
            <Select
              value={value.grouping_arrangement ?? enums.grouping[0]}
              options={enums.grouping.map((g) => ({ value: g, label: label(g, locale) }))}
              onChange={(g) => set({ grouping_arrangement: g })}
            />
          </Field>
        ) : (
          // Alone, the arrangement only matters if the cable has to be laid
          // in parallel: then the cables form a group whose arrangement is
          // never assumed.
          <Field label={text.arrangementParallel}>
            <Select
              value={value.grouping_arrangement ?? ""}
              options={[
                { value: "", label: text.arrangementNone },
                ...enums.grouping.map((g) => ({ value: g, label: label(g, locale) })),
              ]}
              onChange={(g) => set({ grouping_arrangement: g || null })}
            />
          </Field>
        ))}
    </>
  );
}

function BulkLoads({
  board,
  state,
  enums,
  locale,
  text,
  onApply,
}: {
  board: BoardItem;
  state: ProjectState;
  enums: Enums;
  locale: Locale;
  text: ProjectText;
  onApply: (board: BoardItem, change: { laying?: Laying; curve?: LoadItem["curve"] }) => void;
}) {
  const loads = childrenOf(state, board.id).filter((i): i is LoadItem => i.kind === "load");
  const [value, setValue] = useState<Laying>(() => loads[0]?.laying ?? laying("B1"));
  const [curve, setCurve] = useState<LoadItem["curve"]>(() => loads[0]?.curve ?? "C");
  if (loads.length < 2) return null;
  return (
    <details className="advanced">
      <summary>{fill(text.bulkTitle, { n: loads.length })}</summary>
      <div className="fields">
        <LayingFields value={value} onChange={setValue} enums={enums} locale={locale} text={text} threePhase={false} />
      </div>
      <div className="row">
        <button type="button" onClick={() => onApply(board, { laying: value })}>
          {text.bulkLaying}
        </button>
      </div>
      <div className="fields">
        <Field label={text.curve}>
          <Select value={curve} options={(["B", "C", "D"] as const).map((c) => ({ value: c, label: c }))} onChange={setCurve} />
        </Field>
      </div>
      <div className="row">
        <button type="button" onClick={() => onApply(board, { curve })}>
          {text.bulkCurve}
        </button>
      </div>
    </details>
  );
}

const ELECTRODES: ArcFlashData["electrodes"][] = ["VCB", "VCBB", "HCB", "VOA", "HOA"];

function ArcFlashFields({
  board,
  locale,
  text,
  onChange,
}: {
  board: BoardItem;
  locale: Locale;
  text: ProjectText;
  onChange: (value: ArcFlashData | null) => void;
}) {
  const value = board.arc_flash ?? null;
  const set = (change: Partial<ArcFlashData>) => value && onChange({ ...value, ...change });
  const enclosed = value !== null && value.electrodes !== "VOA" && value.electrodes !== "HOA";
  return (
    <details className="advanced" open={value !== null}>
      <summary>{text.arcTitle}</summary>
      <label className="check">
        <input type="checkbox" checked={value !== null} onChange={(e) => onChange(e.target.checked ? { ...ARC_DEFAULT } : null)} />
        {text.arcEnable}
      </label>
      {value && (
        <div className="fields">
          <Field label={text.arcPreset}>
            <select
              value=""
              title={text.arcPresetHint}
              onChange={(e) => {
                const preset = ARC_PRESETS[e.target.value as keyof typeof ARC_PRESETS];
                if (preset) set(preset);
              }}
            >
              <option value="">–</option>
              <option value="switchgear">{text.arcPresetSwitchgear}</option>
              <option value="panel">{text.arcPresetPanel}</option>
              <option value="junction">{text.arcPresetJunction}</option>
            </select>
          </Field>
          <Field label={text.arcElectrodes}>
            <Select
              value={value.electrodes}
              options={ELECTRODES.map((e) => ({ value: e, label: pick(VALUES[e], locale) ?? e }))}
              onChange={(electrodes) => set({ electrodes })}
            />
          </Field>
          <Field label={text.arcGap}>
            <NumberInput value={value.gap_mm} min={1} max={300} onChange={(v) => v && set({ gap_mm: v })} />
          </Field>
          <Field label={text.arcDistance}>
            <NumberInput value={value.working_distance_mm} min={1} onChange={(v) => v && set({ working_distance_mm: v })} />
          </Field>
          <Field label={text.arcDuration}>
            <NumberInput
              value={value.arc_duration_ms}
              min={0.1}
              optional
              placeholder={text.arcAutoDuration}
              onChange={(v) => set({ arc_duration_ms: v })}
            />
          </Field>
          <Field label={text.arcReducedDuration}>
            <NumberInput
              value={value.reduced_arc_duration_ms}
              min={0.1}
              optional
              placeholder={text.arcAutoDuration}
              onChange={(v) => set({ reduced_arc_duration_ms: v })}
            />
          </Field>
          {enclosed && (
            <>
              <Field label={text.arcWidth}>
                <NumberInput value={value.width_mm} min={1} optional onChange={(v) => set({ width_mm: v })} />
              </Field>
              <Field label={text.arcHeight}>
                <NumberInput value={value.height_mm} min={1} optional onChange={(v) => set({ height_mm: v })} />
              </Field>
              <Field label={text.arcDepth}>
                <NumberInput value={value.depth_mm} min={1} optional onChange={(v) => set({ depth_mm: v })} />
              </Field>
            </>
          )}
        </div>
      )}
    </details>
  );
}

function ItemPanel({
  item,
  state,
  result,
  stale,
  enums,
  locale,
  text,
  onChange,
  onAdd,
  onDuplicate,
  onRemove,
  onApplyToLoads,
}: {
  item: Item;
  state: ProjectState;
  result: ElementResult | undefined;
  stale: boolean;
  enums: Enums;
  locale: Locale;
  text: ProjectText;
  onChange: (change: (item: Item) => Item) => void;
  onAdd: (kind: "board" | "load", parent: BoardItem) => void;
  onDuplicate: (item: LoadItem) => void;
  onRemove: (item: Item) => void;
  onApplyToLoads: (board: BoardItem, change: { laying?: Laying; curve?: LoadItem["curve"] }) => void;
}) {
  const set = (change: Partial<BoardItem> | Partial<LoadItem>) => onChange((i) => ({ ...i, ...change }) as Item);
  const hasChildren = item.kind === "board" && childrenOf(state, item.id).length > 0;
  const excluded = item.kind === "board" ? descendants(state, item.id) : new Set<string>();
  const parentOptions = boards(state).filter((b) => b.id !== item.id && !excluded.has(b.id));

  return (
    <div className="panel-block item-panel">
      <div className="panel-title">
        <span className="kind">{item.kind === "board" ? text.board : text.load}</span>
        <ResultBadge result={result} stale={stale} text={text} />
      </div>
      {result && !result.refused && !stale && (
        <dl className="key-results" aria-label={workspaceText[locale].keyResults}>
          {[
            ["IB", `${fmt(result.ib_a, locale)} A`],
            [text.device, deviceLabel(result, locale) || "–"],
            [text.section, `${times(result.parallel, fmt(result.section_mm2, locale))} mm²`],
            ["ΔU", `${fmt(result.drop_from_origin_percent, locale, 2)} %`],
          ].map(([name, value]) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      )}
      <div className="fields">
        <Field label={text.name}>
          <input value={item.name} maxLength={80} onChange={(e) => set({ name: e.target.value })} />
        </Field>
        {item.kind === "board" ? (
          <Field label={text.parent}>
            <Select
              value={item.parent ?? ""}
              options={[{ value: "", label: text.fromTransformer }, ...parentOptions.map((b) => ({ value: b.id, label: b.name }))]}
              onChange={(v) => set({ parent: v || null })}
            />
          </Field>
        ) : (
          <Field label={text.parent}>
            <Select value={item.board} options={parentOptions.map((b) => ({ value: b.id, label: b.name }))} onChange={(v) => set({ board: v })} />
          </Field>
        )}
        {item.kind === "load" && (
          <>
            <Field label={text.typical}>
              <select
                value=""
                title={text.typicalHint}
                onChange={(e) => {
                  const preset = TYPICAL_LOADS.find((t) => t.key === e.target.value);
                  if (preset)
                    set({
                      power_kw: preset.kw,
                      power_factor: preset.pf,
                      phases: preset.phases,
                      use: preset.use,
                      laying: { ...item.laying, method: preset.method },
                    });
                }}
              >
                <option value="">…</option>
                {TYPICAL_LOADS.map((t) => (
                  <option key={t.key} value={t.key}>
                    {text.typicalNames[t.key]}
                  </option>
                ))}
              </select>
            </Field>
            <Field label={text.powerKw}>
              <NumberInput value={item.power_kw} min={0.001} onChange={(v) => v && set({ power_kw: v })} />
            </Field>
            <Field label={text.powerFactor}>
              <NumberInput value={item.power_factor} min={0.05} max={1} onChange={(v) => v && set({ power_factor: v })} />
            </Field>
            <Field label={text.phases}>
              <Select
                value={item.phases}
                options={[
                  { value: 1 as const, label: text.single },
                  { value: 3 as const, label: text.three },
                ]}
                onChange={(v) => set({ phases: v })}
              />
            </Field>
            {item.phases === 1 && (
              <Field label={text.phase}>
                <Select
                  value={item.phase ?? ""}
                  options={[{ value: "", label: text.phaseAuto }, ...(["L1", "L2", "L3"] as const).map((p) => ({ value: p, label: p }))]}
                  onChange={(v) => set({ phase: v === "" ? null : (v as "L1" | "L2" | "L3") })}
                />
              </Field>
            )}
            <Field label={text.use}>
              <Select value={item.use} options={enums.uses.map((u) => ({ value: u, label: label(u, locale) }))} onChange={(v) => set({ use: v })} />
            </Field>
            {state.supply.standard === "nf_c_15_100" && enums.dwelling.length > 0 && (
              <>
                <Field label={text.dwellingCircuit}>
                  <Select
                    value={item.dwelling_circuit ?? ""}
                    options={[
                      { value: "", label: text.dwellingNone },
                      ...enums.dwelling
                        .filter((d) => d.includes("three-phase") === (item.phases === 3))
                        .map((d) => ({ value: d, label: label(d, locale) })),
                    ]}
                    onChange={(v) =>
                      set({
                        dwelling_circuit: v || null,
                        ...(v === "lighting" ? { use: "lighting" } : v ? { use: "other uses" } : {}),
                      })
                    }
                  />
                </Field>
                {item.dwelling_circuit && (
                  <>
                    <Field label={text.points}>
                      <NumberInput value={item.points ?? null} min={1} max={100} optional onChange={(v) => set({ points: v })} />
                    </Field>
                    <p className="hint">{text.dwellingHint}</p>
                  </>
                )}
              </>
            )}
          </>
        )}
        <Field label={text.length}>
          <NumberInput value={item.length_m} min={item.kind === "load" ? 0.1 : 0} max={10000} onChange={(v) => v !== null && set({ length_m: v })} />
        </Field>
        {item.kind === "board" && (
          <Field label={text.ks}>
            <NumberInput value={item.diversity_factor} min={0.05} max={1} onChange={(v) => v && set({ diversity_factor: v })} />
          </Field>
        )}
        <Field label={text.curve}>
          <Select value={item.curve} options={(["B", "C", "D"] as const).map((c) => ({ value: c, label: c }))} onChange={(v) => set({ curve: v })} />
        </Field>
      </div>

      <details className="advanced">
        <summary>{text.advanced}</summary>
        <div className="fields">
          <LayingFields
            value={item.laying}
            onChange={(l) => set({ laying: l })}
            enums={enums}
            locale={locale}
            text={text}
            threePhase={item.kind === "board" || item.phases === 3}
          />
          {item.kind === "load" && (
            <Field label={text.ku}>
              <NumberInput value={item.utilisation_factor} min={0.05} max={1} onChange={(v) => v && set({ utilisation_factor: v })} />
            </Field>
          )}
          {item.kind === "load" && (
            <>
              <p className="fields-heading">{text.motorStart}</p>
              <Field label={text.startRatio}>
                <NumberInput value={item.starting_current_ratio ?? null} min={1} max={20} optional onChange={(v) => set({ starting_current_ratio: v })} />
              </Field>
              {item.starting_current_ratio ? (
                <>
                  <Field label={text.startPf}>
                    <NumberInput value={item.starting_power_factor ?? null} min={0.05} max={1} optional onChange={(v) => set({ starting_power_factor: v })} />
                  </Field>
                  <Field label={text.startLimit}>
                    <NumberInput value={item.starting_drop_limit_percent ?? null} min={0.5} max={50} optional onChange={(v) => set({ starting_drop_limit_percent: v })} />
                  </Field>
                </>
              ) : null}
            </>
          )}
          <Field label={text.imposedRating}>
            <NumberInput value={item.rated_current_a} min={0.5} optional placeholder={text.automatic} onChange={(v) => set({ rated_current_a: v })} />
          </Field>
          {item.kind === "board" && (
            <Field label={text.imposedMagnetic}>
              <NumberInput value={item.magnetic_setting_a} min={1} optional placeholder={text.automatic} onChange={(v) => set({ magnetic_setting_a: v })} />
            </Field>
          )}
          <Field label={text.imposedSection}>
            <NumberInput value={item.section_mm2} min={1.5} optional placeholder={text.automatic} onChange={(v) => set({ section_mm2: v })} />
          </Field>
          <Field label={text.imposedParallel}>
            <NumberInput
              value={item.parallel_cables ?? null}
              min={1}
              max={8}
              step="1"
              optional
              placeholder={text.automatic}
              onChange={(v) => set({ parallel_cables: v === null ? null : Math.round(v) })}
            />
          </Field>
        </div>
      </details>

      {item.kind === "board" && (
        <BulkLoads board={item} state={state} enums={enums} locale={locale} text={text} onApply={onApplyToLoads} />
      )}
      {item.kind === "board" && (
        <ArcFlashFields board={item} locale={locale} text={text} onChange={(arc_flash) => set({ arc_flash })} />
      )}

      <div className="row">
        {item.kind === "board" ? (
          <>
            <button type="button" onClick={() => onAdd("load", item)}>
              {text.addLoad}
            </button>
            <button type="button" onClick={() => onAdd("board", item)}>
              {text.addBoard}
            </button>
          </>
        ) : (
          <button type="button" onClick={() => onDuplicate(item)}>
            {text.duplicate}
          </button>
        )}
        <button
          type="button"
          className="danger"
          onClick={() => onRemove(item)}
          disabled={hasChildren || (item.kind === "board" && item.parent === null && boards(state).filter((b) => b.parent === null).length === 1)}
          title={hasChildren ? text.removeBlocked : undefined}
        >
          {text.remove}
        </button>
      </div>

      {result && !stale && <ResultDetails result={result} locale={locale} text={text} />}
    </div>
  );
}

function ResultBadge({ result, stale, text }: { result: ElementResult | undefined; stale: boolean; text: ProjectText }) {
  if (!result || stale) return null;
  if (result.refused) return <span className="badge badge-warn">{text.refused}</span>;
  return <span className={`badge ${result.compliant ? "badge-ok" : "badge-ko"}`}>{result.compliant ? text.ok : text.ko}</span>;
}

function ResultDetails({ result, locale, text }: { result: ElementResult; locale: Locale; text: ProjectText }) {
  if (result.refused) {
    return (
      <p className="error" role="status">
        {text.refused} : {result.refused}
      </p>
    );
  }
  const d = result.device;
  const rows: [string, string][] = [
    [text.ib, `${fmt(result.ib_a, locale)} A`],
    [
      text.device,
      d
        ? `${d.kind === "mcb" ? text.mcb : text.adjustable} ${deviceLabel(result, locale)}${d.magnetic_setting_a ? ` · Im ${fmt(d.magnetic_setting_a, locale, 0)} A` : ""}`
        : "–",
    ],
    [text.breaking, d?.breaking_capacity_needed_a ? `≥ ${fmt(d.breaking_capacity_needed_a / 1000, locale)} kA` : "–"],
    [
      text.section,
      `${times(result.parallel, fmt(result.section_mm2, locale))} mm² · ${text.pe} ${times(result.parallel, fmt(result.pe_mm2, locale))} mm²`,
    ],
    [text.iz, `${fmt(result.iz_a, locale)} A`],
    [text.drop, `${fmt(result.drop_percent, locale, 2)} %`],
    [
      text.dropTotal,
      `${fmt(result.drop_from_origin_percent, locale, 2)} %${result.drop_limit_percent ? ` (≤ ${fmt(result.drop_limit_percent, locale)} %)` : ""}`,
    ],
  ];
  if (result.starting_drop_percent !== null) rows.push([text.startDrop, `${fmt(result.starting_drop_percent, locale, 2)} %`]);
  if (result.short_circuit_max_length_m !== null)
    rows.push([text.scLmax, `${fmt(result.short_circuit_max_length_m, locale, 0)} m`]);
  if (result.max_length_m !== null) rows.push([text.lmax, `${fmt(result.max_length_m, locale, 0)} m`]);
  const sel = result.selectivity;
  if (sel)
    rows.push([
      `${text.selectivity} (${sel.upstream})`,
      sel.total
        ? text.selectivityText.total
        : sel.limit_a > 0
          ? fill(text.selectivityText.partial, {
              limit: sel.limit_a < 1000 ? `${fmt(sel.limit_a, locale, 0)} A` : `${fmt(sel.limit_a / 1000, locale, 1)} kA`,
            })
          : text.selectivityText.none,
    ]);
  if (result.phase) rows.push([text.phase, result.phase_assigned ? `${result.phase} (${text.phaseChosen})` : result.phase]);
  if (result.phase_currents_a) {
    const [l1, l2, l3] = result.phase_currents_a;
    const mean = (l1 + l2 + l3) / 3;
    rows.push([
      text.phaseCurrents,
      `L1 ${fmt(l1, locale)} · L2 ${fmt(l2, locale)} · L3 ${fmt(l3, locale)} · N ${fmt(result.neutral_current_a ?? 0, locale)} A`,
    ]);
    if (mean > 0) rows.push([text.imbalance, `${fmt(((Math.max(l1, l2, l3) - mean) / mean) * 100, locale, 0)} %`]);
  }
  if (result.apparent_kva != null && result.active_kw != null && result.reactive_kvar != null)
    rows.push([
      text.boardBalance,
      `${fmt(result.active_kw, locale)} kW · ${fmt(result.reactive_kvar, locale)} kvar · ${fmt(result.apparent_kva, locale)} kVA · cos φ ${fmt(
        result.apparent_kva > 0 ? result.active_kw / result.apparent_kva : null,
        locale,
        2,
      )}`,
    ]);
  if (result.ik3_max_a !== null) rows.push([text.ik3max, `${fmt(result.ik3_max_a / 1000, locale, 2)} kA`]);
  if (result.ik3_motors_a) rows.push([text.ik3motors, `${fmt(result.ik3_motors_a / 1000, locale, 2)} kA`]);
  if (result.ik3_min_a !== null) rows.push([text.ik3min, `${fmt(result.ik3_min_a / 1000, locale, 2)} kA`]);
  if (result.backup_ik3_min_a) rows.push([text.backupIk, `${fmt(result.backup_ik3_min_a / 1000, locale, 2)} kA`]);
  if (result.ups_ik_min_a) rows.push([text.upsIk, `${fmt(result.ups_ik_min_a, locale, 0)} A`]);
  if (result.reference)
    rows.push([text.catReference, `${result.reference.manufacturer} ${result.reference.reference} (${fmt(result.reference.breaking_capacity_ka, locale)} kA)`]);
  const arc = result.arc_flash;
  if (arc) {
    rows.push([text.arcEnergy, `${fmt(arc.incident_energy_cal_cm2, locale, 2)} cal/cm² (${fmt(arc.incident_energy_cal_cm2 * 4.184, locale, 1)} J/cm²)`]);
    rows.push([text.arcBoundary, `${fmt(arc.flash_boundary_mm, locale, 0)} mm`]);
    rows.push([text.arcCurrents, `${fmt(arc.arcing_current_ka, locale, 2)} / ${fmt(arc.reduced_arcing_current_ka, locale, 2)} kA`]);
    rows.push([text.arcIkCase, arc.ik_case === "min" ? text.arcIkMin : text.arcIkMax]);
    rows.push([
      text.arcDurations,
      `${fmt(arc.arc_duration_ms, locale, 0)} / ${arc.reduced_arc_duration_ms === null ? "–" : fmt(arc.reduced_arc_duration_ms, locale, 0)} ms${arc.durations_derived ? ` (${text.arcDerived})` : ""}`,
    ]);
  }
  return (
    <div className="result-details">
      <h4>{text.results}</h4>
      <dl>
        {rows.map(([k, v]) => (
          <div key={k} className="result-row">
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      {arc && <p className="hint">{text.arcProvenance}</p>}
      {result.arc_flash_refused && (
        <p className="error" role="status">
          {text.arcRefused} : {result.arc_flash_refused}
        </p>
      )}
      <h4>{text.checks}</h4>
      <ul className="checks">
        {result.checks.map((c) => (
          <li key={c.key} className={c.compliant ? "status-ok" : "status-fail"}>
            <span aria-hidden="true">{c.compliant ? "✓" : "✗"}</span> {text.checkNames[c.key] ?? c.key} : {decimals(`${c.value} ${c.requirement}`, locale)}
          </li>
        ))}
      </ul>
      {[
        [text.corrections, result.corrections.filter((c) => !c.key.startsWith("alternative_"))] as const,
        [text.alternatives, result.corrections.filter((c) => c.key.startsWith("alternative_"))] as const,
      ].map(
        ([heading, list]) =>
          list.length > 0 && (
            <Fragment key={heading}>
              <h4>{heading}</h4>
              <ul>
                {list.map((c, i) => (
                  <li key={i}>{fill(text.correctionText[c.key] ?? c.key, c.params, locale)}</li>
                ))}
              </ul>
            </Fragment>
          ),
      )}
      {result.unchecked.length > 0 && (
        <>
          <h4>{text.unchecked}</h4>
          <ul className="muted">
            {result.unchecked.map((u) => (
              <li key={u}>{text.uncheckedText[u] ?? u}</li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
