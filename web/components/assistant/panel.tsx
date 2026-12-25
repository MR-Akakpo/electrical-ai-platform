"use client";

import { useRef, useState } from "react";

import { assistantText, type AssistantText } from "@/i18n/assistant";
import type { Locale } from "@/i18n/messages";
import { fill } from "@/i18n/project";

import { blankProject, boards, type ProjectResult, type ProjectState } from "../project-model";
import { applyDraft, loadsOf, projectForAsk } from "./apply";
import { checkReading, doubts, gaps, leftOut, markFigures, plain, type Cell, type Draft, type LoadRow, type RowField } from "./check";
import { AccessError, askAi, isRelayAddress, isRemembered, readSettings, saveSettings, type Provider, type Settings } from "./client";
import { DocumentError, readDocument } from "./documents";
import { readLocally } from "./local-reader";
import { MAX_DOCUMENT, MAX_QUESTION, MODELS, toReading, type AssistantReply, type ModelId, type Reading } from "./protocol";

type Props = {
  state: ProjectState;
  result: ProjectResult | null; // null: none, or out of date
  locale: Locale;
  onApply: (next: ProjectState) => void;
  onReplace: (next: ProjectState) => void; // puts the open project away first
};

/** Folded under the project toolbar. It proposes entries and explains results;
 * the engineer approves, and the engine alone calculates. */
export function AssistantPanel(props: Props) {
  const text = assistantText[props.locale];
  const [settings, setSettings] = useState<Settings>(readSettings);
  const [mode, setMode] = useState<"read" | "ask">("read");
  return (
    <details className="assistant no-print">
      <summary>
        <strong>{text.title}</strong>
        <span>{text.tagline}</span>
      </summary>
      <div className="assistant-body">
        <div className="assistant-modes" role="group" aria-label={text.title}>
          {(["read", "ask"] as const).map((m) => (
            <button key={m} type="button" aria-pressed={mode === m} onClick={() => setMode(m)}>
              {m === "read" ? text.modeRead : text.modeAsk}
            </button>
          ))}
        </div>
        <div hidden={mode !== "read"}>
          <Reader {...props} text={text} settings={settings} />
        </div>
        <div hidden={mode !== "ask"}>
          <Questions {...props} text={text} settings={settings} />
        </div>
        <ConnectionForm text={text} settings={settings} onChange={setSettings} />
      </div>
    </details>
  );
}

function errorText(error: unknown, text: AssistantText): string {
  return text.failures[error instanceof AccessError ? error.failure : "unreadable"];
}

/** At least two significant decimals: "0,08", "1,24". */
function dollars(value: number, locale: Locale): string {
  return new Intl.NumberFormat(locale, { minimumFractionDigits: 2, maximumFractionDigits: value < 0.01 ? 3 : 2 }).format(value);
}

/** What the answer cost, or the free model that gave it. */
function origin(reply: AssistantReply, text: AssistantText, locale: Locale): string {
  return reply.model ? fill(text.by, { model: reply.model }) : fill(text.cost, { usd: dollars(reply.cost_usd, locale) });
}

/** Where the text goes, shown before it is sent. */
function Privacy({ settings, text }: { settings: Settings; text: AssistantText }) {
  const c = settings.connection;
  if (!c) return null;
  return c.kind === "key" && c.provider === "google" ? (
    <p className="assistant-warning" role="note">
      <strong>{text.googleWarning}</strong> {text.googleHint}
    </p>
  ) : (
    <p className="hint">{text.aiHint}</p>
  );
}

function useAi() {
  const running = useRef<AbortController | null>(null);
  const [busy, setBusy] = useState(false);
  async function run(task: (signal: AbortSignal) => Promise<void>, onError: (error: unknown) => void) {
    const controller = new AbortController();
    running.current = controller;
    setBusy(true);
    try {
      await task(controller.signal);
    } catch (error) {
      if (!controller.signal.aborted) onError(error);
    } finally {
      setBusy(false);
    }
  }
  return { busy, run, stop: () => running.current?.abort() };
}

// ------------------------------------------------------------- reading a document

type Proposal = { draft: Draft; leftOut: string[]; unread: string[]; origin: string | null };

function Reader({ state, locale, onApply, onReplace, text, settings }: Props & { text: AssistantText; settings: Settings }) {
  const [content, setContent] = useState("");
  const [proposal, setProposal] = useState<Proposal | null>(null);
  const [message, setMessage] = useState<{ error: boolean; text: string } | null>(null);
  const file = useRef<HTMLInputElement>(null);
  const { busy, run, stop } = useAi();
  const names = boards(state).map((b) => b.name.trim());

  function show(reading: Reading, unread: string[], origin: string | null) {
    const draft = checkReading(reading, content, names);
    setProposal({ draft, leftOut: origin === null ? [] : leftOut(reading, content), unread, origin });
    setMessage(draft.loads.length ? null : { error: false, text: text.nothing });
  }

  function start(withAi: boolean) {
    setMessage(null);
    setProposal(null);
    if (content.length > MAX_DOCUMENT) {
      setMessage({ error: true, text: fill(text.tooLong, { max: MAX_DOCUMENT }, locale) });
      return;
    }
    if (!withAi) {
      const { reading, unread } = readLocally(content, names);
      show(reading, unread, null);
      return;
    }
    void run(
      async (signal) => {
        const reply = await askAi(settings, { task: "read", language: locale, model: settings.model, document: content, boards: names }, signal);
        const reading = toReading(reply.text);
        if (!reading) throw new AccessError("unreadable");
        show(reading, [], origin(reply, text, locale));
      },
      (error) => setMessage({ error: true, text: errorText(error, text) }),
    );
  }

  async function open(chosen: File) {
    setMessage(null);
    try {
      setContent(await readDocument(chosen));
      setProposal(null);
    } catch (error) {
      setMessage({ error: true, text: error instanceof DocumentError && error.reason === "scan" ? text.scan : text.format });
    }
  }

  const connected = settings.connection !== null;
  return (
    <>
      <label className="field">
        <span>{text.describe}</span>
        <textarea rows={6} value={content} disabled={busy} onChange={(e) => setContent(e.target.value)} />
      </label>
      <div className="row">
        <button type="button" className={connected ? "primary" : ""} disabled={!connected || busy || !content.trim()} onClick={() => start(true)}>
          {text.read}
        </button>
        <button type="button" className={connected ? "" : "primary"} disabled={busy || !content.trim()} onClick={() => start(false)}>
          {text.readLocal}
        </button>
        <button type="button" disabled={busy} onClick={() => file.current?.click()} title={text.fileHint}>
          {text.file}
        </button>
        <button type="button" disabled={busy} onClick={() => setContent(text.exampleText)}>
          {text.example}
        </button>
        <input
          ref={file}
          type="file"
          accept=".pdf,.docx,.xlsx,.txt,.csv,.md"
          hidden
          onChange={(e) => {
            const chosen = e.target.files?.[0];
            e.target.value = "";
            if (chosen) void open(chosen);
          }}
        />
      </div>
      {connected ? <Privacy settings={settings} text={text} /> : <p className="hint">{text.localHint}</p>}
      {busy && <Working label={text.reading} stop={text.stop} onStop={stop} />}
      {message && (
        <p className={message.error ? "error" : "assistant-note"} role={message.error ? "alert" : "status"}>
          {message.text}
        </p>
      )}
      {proposal && (
        <Review
          proposal={proposal}
          names={names}
          locale={locale}
          text={text}
          onChange={(draft) => setProposal({ ...proposal, draft })}
          onDiscard={() => setProposal(null)}
          onApply={(takeSupply, replace) => {
            const base = blankProject();
            const from = replace ? { ...base, items: base.items.filter((i) => i.kind === "board") } : state;
            const count = proposal.draft.loads.filter((l) => l.keep).flatMap(loadsOf).length;
            const next = applyDraft(from, proposal.draft, takeSupply);
            if (replace) return onReplace(next);
            onApply(next);
            setProposal(null);
            setMessage({ error: false, text: fill(text.applied, { n: count }) });
          }}
        />
      )}
    </>
  );
}

function Working({ label, stop, onStop }: { label: string; stop: string; onStop: () => void }) {
  return (
    <div className="assistant-working" role="status">
      <span className="assistant-pulse" aria-hidden="true" />
      <span>{label}</span>
      <button type="button" onClick={onStop}>
        {stop}
      </button>
    </div>
  );
}

const FIELDS = ["board", "power_kw", "power_factor", "phases", "length_m", "circuits"] as const;

function Review({
  proposal,
  names,
  locale,
  text,
  onChange,
  onApply,
  onDiscard,
}: {
  proposal: Proposal;
  names: string[];
  locale: Locale;
  text: AssistantText;
  onChange: (draft: Draft) => void;
  onApply: (takeSupply: boolean, replace: boolean) => void;
  onDiscard: () => void;
}) {
  const { draft } = proposal;
  const [open, setOpen] = useState<number | null>(null);
  const [takeSupply, setTakeSupply] = useState(false);
  const [replace, setReplace] = useState(false);
  const boardNames = [...new Set([...names, ...draft.boards.map((b) => b.name), ...draft.loads.flatMap((l) => l.board.value ?? [])])];
  const kept = draft.loads.filter((l) => l.keep);
  const circuits = kept.flatMap(loadsOf).length;
  const created = [...new Set(kept.map((l) => l.board.value as string))].filter((b) => !names.includes(b));
  const supply = [
    draft.transformer_kva.value !== null ? `${fill("{n}", { n: draft.transformer_kva.value }, locale)} kVA` : null,
    draft.earthing.value,
  ].filter(Boolean);
  const list = (fields: RowField[]) => fields.map((f) => text.fields[f]).join(", ");

  const change = (id: number, patch: (row: LoadRow) => LoadRow) => onChange({ ...draft, loads: draft.loads.map((l) => (l.id === id ? patch(l) : l)) });
  const edit = (row: LoadRow, patch: Partial<LoadRow>): LoadRow => {
    const next = { ...row, ...patch };
    return { ...next, keep: gaps(next).length === 0 && doubts(next).length === 0 };
  };

  return (
    <section className="assistant-review">
      <p role="status">
        {fill(text.found, { n: draft.loads.length, ok: draft.loads.filter((l) => gaps(l).length === 0 && doubts(l).length === 0).length })}{" "}
        {draft.loads.some((l) => doubts(l).length) && <span className="muted">{text.legendDoubt} </span>}
        {draft.loads.some((l) => gaps(l).length) && <span className="muted">{text.legendGap}</span>}
      </p>
      {draft.loads.some((l) => gaps(l).length) && <FillGaps draft={draft} boardNames={boardNames} text={text} onChange={onChange} edit={edit} />}
      <div className="assistant-table">
        <table className="schedule">
          <thead>
            <tr>
              <th scope="col">{text.keep}</th>
              <th scope="col">{text.name}</th>
              {FIELDS.map((f) => (
                <th key={f} scope="col">
                  {text.fields[f]}
                </th>
              ))}
              <th scope="col">{text.source}</th>
            </tr>
          </thead>
          {draft.loads.map((row) => {
            const missing = gaps(row);
            const unsure = doubts(row);
            const label = (f: RowField) => `${row.name}, ${text.fields[f]}`;
            const number = (f: "power_kw" | "power_factor" | "length_m" | "circuits", valid: (n: number) => boolean) => (
              <NumberCell
                cell={row[f]}
                label={label(f)}
                locale={locale}
                placeholder={f === "circuits" && !row.circuits.quote ? "1" : ""}
                valid={valid}
                onChange={(value) => change(row.id, (r) => edit(r, { [f]: { value, status: value === null ? "missing" : "edited", quote: r[f].quote }, ...(f === "power_kw" ? { detail: "" } : {}) }))}
              />
            );
            return (
              <tbody key={row.id} className={row.keep ? "" : "row-waiting"}>
                <tr>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`${text.keep} ${row.name}`}
                      checked={row.keep}
                      disabled={missing.length > 0}
                      onChange={(e) => change(row.id, (r) => ({ ...r, keep: e.target.checked }))}
                    />
                  </td>
                  <td>
                    <input aria-label={`${text.name} ${row.name}`} value={row.name} maxLength={80} onChange={(e) => change(row.id, (r) => ({ ...r, name: e.target.value }))} />
                  </td>
                  <td data-status={row.board.status}>
                    <input
                      aria-label={label("board")}
                      list="assistant-boards"
                      value={row.board.value ?? ""}
                      maxLength={80}
                      onChange={(e) => {
                        const value = e.target.value || null;
                        change(row.id, (r) => edit(r, { board: { value, status: value ? "edited" : "missing", quote: r.board.quote } }));
                      }}
                    />
                  </td>
                  <td data-status={row.power_kw.status}>
                    {number("power_kw", (n) => n > 0)}
                    {row.detail && <small>{row.detail}</small>}
                  </td>
                  <td data-status={row.power_factor.status}>{number("power_factor", (n) => n > 0 && n <= 1)}</td>
                  <td data-status={row.phases.status}>
                    <select
                      aria-label={label("phases")}
                      value={row.phases.value ?? ""}
                      onChange={(e) => {
                        const value = e.target.value ? (Number(e.target.value) as 1 | 3) : null;
                        change(row.id, (r) => edit(r, { phases: { value, status: value ? "edited" : "missing", quote: r.phases.quote } }));
                      }}
                    >
                      <option value="">–</option>
                      <option value="1">1</option>
                      <option value="3">3</option>
                    </select>
                  </td>
                  <td data-status={row.length_m.status}>{number("length_m", (n) => n > 0)}</td>
                  <td data-status={row.circuits.status === "missing" && !row.circuits.quote ? undefined : row.circuits.status}>
                    {number("circuits", (n) => Number.isInteger(n) && n >= 1 && n <= 500)}
                  </td>
                  <td>
                    <button type="button" className="link" aria-expanded={open === row.id} onClick={() => setOpen(open === row.id ? null : row.id)}>
                      {text.source}
                    </button>
                  </td>
                </tr>
                {(missing.length > 0 || unsure.length > 0 || open === row.id) && (
                  <tr className="assistant-detail">
                    <td />
                    <td colSpan={FIELDS.length + 2}>
                      {missing.length > 0 && <p>{fill(text.gapHint, { fields: list(missing) })}</p>}
                      {unsure.length > 0 && <p>{fill(text.doubtHint, { fields: list(unsure) })}</p>}
                      {open === row.id && <Quotes row={row} text={text} />}
                    </td>
                  </tr>
                )}
              </tbody>
            );
          })}
        </table>
      </div>
      <datalist id="assistant-boards">
        {boardNames.map((b) => (
          <option key={b} value={b} />
        ))}
      </datalist>
      <Notes title={text.leftOut} items={proposal.leftOut} />
      <Notes title={text.unread} items={proposal.unread} />
      <Notes title={text.questions} items={draft.questions} />
      {created.length > 0 && <p className="hint">{fill(text.newBoards, { names: created.join(", ") })}</p>}
      {supply.length > 0 && (
        <label className="check">
          <input type="checkbox" checked={takeSupply} onChange={(e) => setTakeSupply(e.target.checked)} />
          <span data-status={draft.transformer_kva.status === "doubtful" || draft.earthing.status === "doubtful" ? "doubtful" : undefined}>
            {fill(text.supply, { values: supply.join(", ") })}
          </span>
        </label>
      )}
      {takeSupply && draft.transformer_kva.value !== null && <p className="hint">{text.supplyHint}</p>}
      <label className="check">
        <input type="checkbox" checked={replace} onChange={(e) => setReplace(e.target.checked)} />
        {text.replace}
      </label>
      <div className="row">
        <button type="button" className="primary" disabled={circuits === 0} onClick={() => onApply(takeSupply, replace)}>
          {fill(text.apply, { n: circuits })}
        </button>
        <button type="button" onClick={onDiscard}>
          {text.discard}
        </button>
        {proposal.origin && <span className="muted">{proposal.origin}</span>}
      </div>
    </section>
  );
}

function Notes({ title, items }: { title: string; items: string[] }) {
  if (items.length === 0) return null;
  return (
    <div className="assistant-notes">
      <h4>{title}</h4>
      <ul>
        {items.map((item, i) => (
          <li key={i}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

/** The passages a row was read from, each once. */
function Quotes({ row, text }: { row: LoadRow; text: AssistantText }) {
  const quotes = new Map<string, string>();
  for (const quote of [row.quote, ...FIELDS.map((f) => row[f].quote)]) if (quote) quotes.set(plain(quote), quote);
  if (quotes.size === 0) return <p>{text.noQuote}</p>;
  return (
    <>
      {[...quotes.values()].map((q) => (
        <blockquote key={q}>{q}</blockquote>
      ))}
    </>
  );
}

/** Keeps what is typed; a value outside its range counts as missing. */
function NumberCell({
  cell,
  label,
  locale,
  placeholder,
  valid,
  onChange,
}: {
  cell: Cell<number>;
  label: string;
  locale: Locale;
  placeholder: string;
  valid: (n: number) => boolean;
  onChange: (value: number | null) => void;
}) {
  const written = (v: number | null) => (v === null ? "" : String(v).replace(".", locale === "en" ? "." : ","));
  const [draft, setDraft] = useState<string | null>(null);
  return (
    <input
      inputMode="decimal"
      aria-label={label}
      placeholder={placeholder}
      value={draft ?? written(cell.value)}
      aria-invalid={draft !== null && draft !== "" && cell.value === null}
      onChange={(e) => {
        const raw = e.target.value;
        setDraft(raw);
        const n = Number(raw.trim().replace(",", "."));
        onChange(raw.trim() && Number.isFinite(n) && valid(n) ? n : null);
      }}
      onBlur={() => cell.value !== null && setDraft(null)}
    />
  );
}

/** One value for every empty cell of a column: the engineer decides, not the assistant. */
function FillGaps({
  draft,
  boardNames,
  text,
  onChange,
  edit,
}: {
  draft: Draft;
  boardNames: string[];
  text: AssistantText;
  onChange: (draft: Draft) => void;
  edit: (row: LoadRow, patch: Partial<LoadRow>) => LoadRow;
}) {
  const [board, setBoard] = useState("");
  const [pf, setPf] = useState("");
  const [phases, setPhases] = useState("");
  const factor = Number(pf.replace(",", "."));
  const pfValid = pf !== "" && factor > 0 && factor <= 1;
  function apply() {
    onChange({
      ...draft,
      loads: draft.loads.map((row) => {
        const patch: Partial<LoadRow> = {};
        if (board && row.board.value === null) patch.board = { value: board, status: "edited", quote: "" };
        if (pfValid && row.power_factor.value === null) patch.power_factor = { value: factor, status: "edited", quote: "" };
        if (phases && row.phases.value === null) patch.phases = { value: Number(phases) as 1 | 3, status: "edited", quote: "" };
        return Object.keys(patch).length ? edit(row, patch) : row;
      }),
    });
  }
  return (
    <fieldset className="assistant-fill">
      <legend>{text.fillGaps}</legend>
      <label className="field">
        <span>{text.fields.board}</span>
        <select value={board} onChange={(e) => setBoard(e.target.value)}>
          <option value="">–</option>
          {boardNames.map((b) => (
            <option key={b}>{b}</option>
          ))}
        </select>
      </label>
      <label className="field">
        <span>{text.fields.power_factor}</span>
        <input inputMode="decimal" value={pf} aria-invalid={pf !== "" && !pfValid} onChange={(e) => setPf(e.target.value)} />
      </label>
      <label className="field">
        <span>{text.fields.phases}</span>
        <select value={phases} onChange={(e) => setPhases(e.target.value)}>
          <option value="">–</option>
          <option value="1">1</option>
          <option value="3">3</option>
        </select>
      </label>
      <button type="button" disabled={!board && !pfValid && !phases} onClick={apply}>
        {text.fillApply}
      </button>
    </fieldset>
  );
}

// ------------------------------------------------------ questions about the project

type Answer = { question: string; parts: ReturnType<typeof markFigures>; origin: string };

function Questions({ state, result, locale, text, settings }: Props & { text: AssistantText; settings: Settings }) {
  const [question, setQuestion] = useState("");
  const [answers, setAnswers] = useState<Answer[]>([]);
  const [failure, setFailure] = useState<string | null>(null);
  const { busy, run, stop } = useAi();
  const connected = settings.connection !== null;

  function send() {
    if (!result) return;
    const project = projectForAsk(state, result);
    const asked = question.trim();
    setFailure(null);
    void run(
      async (signal) => {
        const reply = await askAi(settings, { task: "ask", language: locale, model: settings.model, question: asked, project }, signal);
        setAnswers((all) => [{ question: asked, parts: markFigures(reply.text, [project, asked]), origin: origin(reply, text, locale) }, ...all]);
        setQuestion("");
      },
      (error) => setFailure(errorText(error, text)),
    );
  }

  return (
    <>
      <label className="field">
        <span>{text.question}</span>
        <textarea rows={2} maxLength={MAX_QUESTION} value={question} disabled={busy} onChange={(e) => setQuestion(e.target.value)} />
      </label>
      <div className="assistant-suggestions">
        {text.questionExamples.map((q) => (
          <button key={q} type="button" className="link" disabled={busy} onClick={() => setQuestion(q)}>
            {q}
          </button>
        ))}
      </div>
      <div className="row">
        <button type="button" className="primary" disabled={!connected || !result || busy || !question.trim()} onClick={send}>
          {text.ask}
        </button>
      </div>
      <Privacy settings={settings} text={text} />
      {!connected && <p className="hint">{text.askNeedsAi}</p>}
      {connected && !result && <p className="hint">{text.askStale}</p>}
      {busy && <Working label={text.asking} stop={text.stop} onStop={stop} />}
      {failure && (
        <p className="error" role="alert">
          {failure}
        </p>
      )}
      <div aria-live="polite">
        {answers.map((a, i) => (
          <article key={answers.length - i} className="assistant-answer">
            <h4>{a.question}</h4>
            <p>
              {a.parts.map((part, j) => (part.known ? part.text : <mark key={j}>{part.text}</mark>))}
            </p>
            {a.parts.some((part) => !part.known) && <p className="error">{text.markWarning}</p>}
            <p className="hint">
              {text.disclaimer} {a.origin}
            </p>
          </article>
        ))}
      </div>
    </>
  );
}

// ------------------------------------------------------------------ connection

const KEY_PAGES: Record<Provider, string> = {
  google: "https://aistudio.google.com/apikey",
  anthropic: "https://platform.claude.com/settings/keys",
};

function ConnectionForm({ text, settings, onChange }: { text: AssistantText; settings: Settings; onChange: (settings: Settings) => void }) {
  const c = settings.connection;
  const [kind, setKind] = useState<Provider | "relay">(c?.kind === "key" ? c.provider : (c?.kind ?? "google"));
  const [key, setKey] = useState("");
  const [url, setUrl] = useState(c?.kind === "relay" ? c.url : "");
  const [code, setCode] = useState("");
  const [model, setModel] = useState<ModelId>(settings.model);
  const [remember, setRemember] = useState(isRemembered);
  const badUrl = url !== "" && !isRelayAddress(url);
  const ready = kind !== "relay" ? key.trim() !== "" : isRelayAddress(url) && code.trim() !== "";

  function save(next: Settings) {
    saveSettings(next, remember);
    onChange(next);
  }

  return (
    <details className="assistant-connection">
      <summary>
        {text.connection} : {c ? text.connected : text.notConnected}
      </summary>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          save({ model, connection: kind !== "relay" ? { kind: "key", provider: kind, key: key.trim() } : { kind, url: url.trim(), code: code.trim() } });
          setKey("");
          setCode("");
        }}
      >
        {c ? (
          <button type="button" className="danger" onClick={() => save({ model, connection: null })}>
            {text.disconnect}
          </button>
        ) : (
          <>
            <div className="assistant-modes" role="group" aria-label={text.connection}>
              {(["google", "anthropic", "relay"] as const).map((k) => (
                <button key={k} type="button" aria-pressed={kind === k} onClick={() => setKind(k)}>
                  {text.accesses[k]}
                </button>
              ))}
            </div>
            {kind === "google" && (
              <p className="assistant-warning" role="note">
                <strong>{text.googleWarning}</strong> {text.googleHint}
              </p>
            )}
            {kind !== "relay" ? (
              <>
                <label className="field">
                  <span>{text.keys[kind].label}</span>
                  <input type="password" autoComplete="off" value={key} onChange={(e) => setKey(e.target.value)} />
                </label>
                <p className="hint">
                  {text.keys[kind].hint}{" "}
                  <a href={KEY_PAGES[kind]} target="_blank" rel="noreferrer">
                    {text.keyLink}
                  </a>
                </p>
              </>
            ) : (
              <>
                <label className="field">
                  <span>{text.relayUrl}</span>
                  <input type="url" value={url} aria-invalid={badUrl} onChange={(e) => setUrl(e.target.value)} />
                </label>
                {badUrl && <p className="error">{text.relayBad}</p>}
                <label className="field">
                  <span>{text.relayCode}</span>
                  <input type="password" autoComplete="off" value={code} onChange={(e) => setCode(e.target.value)} />
                </label>
              </>
            )}
          </>
        )}
        {kind !== "google" && (
          <label className="field">
            <span>{text.model}</span>
            <select
              value={model}
              onChange={(e) => {
                const next = e.target.value as ModelId;
                setModel(next);
                if (c) save({ ...settings, model: next });
              }}
            >
              {(Object.keys(MODELS) as ModelId[]).map((id) => (
                <option key={id} value={id}>
                  {text.models[id]}
                </option>
              ))}
            </select>
          </label>
        )}
        {!c && (
          <>
            <label className="check">
              <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
              {text.remember}
            </label>
            <button type="submit" className="primary" disabled={!ready}>
              {text.connect}
            </button>
          </>
        )}
      </form>
    </details>
  );
}
