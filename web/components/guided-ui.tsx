"use client";

import { useEffect, useId, useState, type ReactNode } from "react";

import { Icon } from "@/components/icons";
import { C, say } from "@/i18n/guided";
import type { Locale } from "@/i18n/messages";

export type Source = { document: string; edition: string; locator: string; note: string };
export type Traced = { value: number; unit: string; formula: string; inputs: Record<string, string>; sources: Source[] };

export function num(value: number, locale: Locale, digits = 3): string {
  return new Intl.NumberFormat(locale, { maximumSignificantDigits: Math.max(digits, String(Math.trunc(Math.abs(value))).length) }).format(value);
}

/** Numbers sent by the engine as text ("15.5"), in the user's notation. */
export function localised(params: Record<string, string>, locale: Locale): Record<string, string> {
  return Object.fromEntries(
    Object.entries(params).map(([k, v]) => [k, Number.isFinite(Number(v)) ? num(Number(v), locale) : v]),
  );
}

/** "7,5" and "7.5" are both accepted; anything else is NaN, empty is null. */
export function parse(text: string): number | null {
  const clean = text.trim().replace(/[\s\u00a0\u202f]/g, "").replace(",", ".");
  return clean === "" ? null : Number(clean);
}

export function NumberField({
  label,
  help,
  value,
  onChange,
  min = 0,
  max = Infinity,
  strict = false,
  placeholder,
}: {
  label: string;
  help?: string;
  value: string;
  onChange: (value: string) => void;
  min?: number;
  max?: number;
  strict?: boolean; // the minimum itself is refused
  placeholder?: string;
}) {
  const id = useId();
  const n = parse(value);
  const invalid = n !== null && !(strict ? n > min && n <= max : n >= min && n <= max);
  return (
    <div className="g-field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        inputMode="decimal"
        autoComplete="off"
        value={value}
        placeholder={placeholder}
        aria-invalid={invalid}
        aria-describedby={help ? `${id}-help` : undefined}
        onChange={(e) => onChange(e.target.value)}
      />
      {help && (
        <small id={`${id}-help`} className="g-help">
          {help}
        </small>
      )}
    </div>
  );
}

export function SelectField({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: [value: string, label: string][];
}) {
  const id = useId();
  return (
    <div className="g-field">
      <label htmlFor={id}>{label}</label>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map(([v, text]) => (
          <option key={v} value={v}>
            {text}
          </option>
        ))}
      </select>
    </div>
  );
}

/** One choice among a few, all visible: radio buttons drawn as tiles. */
export function Choice({
  legend,
  value,
  onChange,
  options,
  compact = false,
}: {
  legend: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string; help?: string; icon?: string }[];
  compact?: boolean;
}) {
  const name = useId();
  return (
    <fieldset className={compact ? "g-choice compact" : "g-choice"}>
      <legend>{legend}</legend>
      <div className="g-tiles">
        {options.map((o) => (
          <label key={o.value} className={o.value === value ? "g-tile on" : "g-tile"}>
            <input type="radio" name={name} value={o.value} checked={o.value === value} onChange={() => onChange(o.value)} />
            {o.icon && <Icon name={o.icon} />}
            <span className="g-tile-text">
              <span>{o.label}</span>
              {o.help && <small>{o.help}</small>}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export function Question({ n, title, help, children }: { n: number; title: string; help?: string; children: ReactNode }) {
  const id = useId();
  return (
    <section className="g-question" aria-labelledby={id}>
      <h3 id={id}>
        <span aria-hidden="true">{n}</span>
        {title}
      </h3>
      {help && <p className="g-help">{help}</p>}
      {children}
    </section>
  );
}

export type Answer<T> = { state: "waiting" | "busy" | "offline" | "invalid" | "refused" } | { state: "done"; data: T };

export type Reply<T> = { answer: Answer<T>; stale: boolean; retry: () => void };

/** Posts the form each time it changes and settles; null: not enough answers yet.
 * The last result stays on screen (stale) while the next one is computed. */
export function useAnswer<T>(url: string, body: object | null): Reply<T> {
  const key = body ? JSON.stringify(body) : null;
  const [last, setLast] = useState<{ key: string; answer: Answer<T> } | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (key === null) return;
    const abort = new AbortController();
    const timer = setTimeout(async () => {
      let answer: Answer<T>;
      try {
        const response = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: key,
          signal: abort.signal,
        });
        if (response.ok) answer = { state: "done", data: (await response.json()) as T };
        else if (response.status === 422) answer = { state: "invalid" };
        else if (response.status === 409 || response.status === 503) answer = { state: "refused" };
        else answer = { state: "offline" };
      } catch {
        if (abort.signal.aborted) return;
        answer = { state: "offline" };
      }
      if (!abort.signal.aborted) setLast({ key, answer });
    }, 250);
    return () => {
      clearTimeout(timer);
      abort.abort();
    };
  }, [url, key, attempt]);
  const retry = () => setAttempt((n) => n + 1);
  if (key === null) return { answer: { state: "waiting" }, stale: false, retry };
  if (last === null) return { answer: { state: "busy" }, stale: false, retry };
  return { answer: last.answer, stale: last.key !== key, retry };
}

export function Status({ state, locale, waiting, invalid, retry }: { state: string; locale: Locale; waiting: string; invalid?: string; retry: () => void }) {
  if (state === "waiting") return <p className="g-empty">{waiting}</p>;
  if (state === "busy") return <p className="g-empty">{say(C.computing, locale)}</p>;
  if (state === "offline")
    return (
      <div className="g-problem">
        <p>{say(C.offline, locale)}</p>
        <button type="button" onClick={retry}>
          {say(C.retry, locale)}
        </button>
      </div>
    );
  return <p className="g-problem">{state === "refused" ? say(C.refused, locale) : (invalid ?? say(C.invalid, locale))}</p>;
}

export function Fact({ label, value, note }: { label: string; value: ReactNode; note?: ReactNode }) {
  return (
    <div className="g-fact">
      <dt>{label}</dt>
      <dd>
        <strong>{value}</strong>
        {note && <small>{note}</small>}
      </dd>
    </div>
  );
}

export function List({ title, items, tone }: { title: string; items: string[]; tone?: "quiet" }) {
  if (items.length === 0) return null;
  return (
    <section className={tone === "quiet" ? "g-list quiet" : "g-list"}>
      <h4>{title}</h4>
      <ul>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}

export function Details({ rows, sources, locale }: { rows: [string, Traced][]; sources: Source[]; locale: Locale }) {
  return (
    <details className="g-details">
      <summary>{say(C.details, locale)}</summary>
      <ul>
        {rows.map(([label, t]) => (
          <li key={label}>
            <strong>
              {label} : {num(t.value, locale)} {t.unit}
            </strong>
            <code>{t.formula}</code>
            <small>
              {Object.entries(t.inputs)
                .map(([k, v]) => `${k} = ${v}`)
                .join(" · ")}
            </small>
          </li>
        ))}
      </ul>
      <ul className="g-sources">
        {sources.map((s) => (
          <li key={`${s.document}${s.locator}`}>
            {s.document}, {s.edition}, {s.locator}
          </li>
        ))}
      </ul>
    </details>
  );
}

export function PrintButton({ locale }: { locale: Locale }) {
  return (
    <button
      type="button"
      className="g-print no-print"
      onClick={() => {
        document.body.dataset.print = "guided";
        // Folded details are printed too: the sheet must show its sources.
        const folded = [...document.querySelectorAll<HTMLDetailsElement>(".g-result details:not([open])")];
        folded.forEach((d) => (d.open = true));
        window.print();
        folded.forEach((d) => (d.open = false));
        delete document.body.dataset.print;
      }}
    >
      {say(C.print, locale)}
    </button>
  );
}
