"use client";

import { useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";

import type { Locale, Messages } from "@/i18n/messages";
import { Icon } from "@/components/icons";
import { Report } from "@/components/report";
import { CATEGORIES, FIELDS, RESULTS, TOOLS, VALUES, pick, type Tool } from "@/i18n/tools";

// --- OpenAPI (only what the forms need) -------------------------------------

type JsonSchema = {
  $ref?: string;
  type?: string;
  enum?: (string | number)[];
  anyOf?: JsonSchema[];
  default?: unknown;
  minimum?: number;
  maximum?: number;
  exclusiveMinimum?: number;
  exclusiveMaximum?: number;
  properties?: Record<string, JsonSchema>;
  required?: string[];
};

type OpenApi = {
  paths: Record<string, { post?: { requestBody?: { content?: Record<string, { schema?: JsonSchema }> } } }>;
  components?: { schemas?: Record<string, JsonSchema> };
};

type Field =
  | { name: string; kind: "number"; integer: boolean; required: boolean; initial: string; min?: number; max?: number; step: string }
  | { name: string; kind: "select"; required: boolean; initial: string; options: string[]; numeric: boolean }
  | { name: string; kind: "boolean"; required: boolean; initial: boolean };

function resolve(schema: JsonSchema, api: OpenApi): JsonSchema {
  if (!schema.$ref) return schema;
  const name = schema.$ref.split("/").pop() ?? "";
  return api.components?.schemas?.[name] ?? {};
}

/** Builds the form of a flat endpoint; returns null if a field is nested. */
function fieldsOf(tool: Tool, api: OpenApi): Field[] | null {
  const body = api.paths[tool.path]?.post?.requestBody?.content?.["application/json"]?.schema;
  if (!body) return null;
  const schema = resolve(body, api);
  const required = new Set(schema.required ?? []);
  const fields: Field[] = [];
  for (const [name, raw] of Object.entries(schema.properties ?? {})) {
    const variants = (raw.anyOf ?? [raw]).map((v) => resolve(v, api)).filter((v) => v.type !== "null");
    if (variants.length !== 1) return null;
    const v: JsonSchema = { ...variants[0], enum: raw.enum ?? variants[0].enum, default: raw.default };
    const isRequired = required.has(name);
    if (v.enum) {
      fields.push({
        name,
        kind: "select",
        required: isRequired,
        initial: v.default == null ? (isRequired ? String(v.enum[0]) : "") : String(v.default),
        options: v.enum.map(String),
        numeric: typeof v.enum[0] === "number",
      });
    } else if (v.type === "boolean") {
      fields.push({ name, kind: "boolean", required: isRequired, initial: v.default === true });
    } else if (v.type === "number" || v.type === "integer") {
      const min = v.minimum ?? v.exclusiveMinimum;
      const max = v.maximum ?? v.exclusiveMaximum;
      fields.push({
        name,
        kind: "number",
        integer: v.type === "integer",
        required: isRequired,
        initial: v.default == null ? "" : String(v.default),
        min,
        max,
        step: v.type === "integer" ? "1" : "any",
      });
    } else {
      return null;
    }
  }
  return fields;
}

// --- Results -------------------------------------------------------------------

type Source = { document: string; edition: string; locator: string; note?: string | null };
type Traced = { value: number; unit: string; formula: string; inputs: Record<string, string>; sources: Source[] };

function isTraced(value: unknown): value is Traced {
  return (
    typeof value === "object" &&
    value !== null &&
    "value" in value &&
    "unit" in value &&
    "formula" in value &&
    "sources" in value
  );
}

function formatNumber(value: number, locale: Locale): string {
  const digits = Math.abs(value) >= 100 ? 1 : Math.abs(value) >= 1 ? 3 : 4;
  return new Intl.NumberFormat(locale, { maximumSignificantDigits: Math.max(digits, 4) }).format(value);
}

function humanize(key: string): string {
  return key.replace(/_/g, " ");
}

function resultLabel(key: string, locale: Locale): string {
  return pick(RESULTS[key], locale) ?? pick(FIELDS[key], locale) ?? humanize(key);
}

function TracedCard({ label, traced, locale, t }: { label: string; traced: Traced; locale: Locale; t: Messages }) {
  return (
    <div className="traced">
      <div className="traced-head">
        <span className="traced-label">{label}</span>
        <span className="traced-value">
          {formatNumber(traced.value, locale)} {traced.unit !== "1" && <small>{traced.unit}</small>}
        </span>
      </div>
      <details>
        <summary>{t.calculators.details}</summary>
        <p>
          <strong>{t.calculators.formula}</strong> <code>{traced.formula}</code>
        </p>
        {Object.keys(traced.inputs).length > 0 && (
          <ul className="inputs">
            {Object.entries(traced.inputs).map(([k, v]) => (
              <li key={k}>
                {k} = {v}
              </li>
            ))}
          </ul>
        )}
        <p>
          <strong>{t.calculators.sources}</strong>
        </p>
        <ul className="sources">
          {traced.sources.map((s, i) => (
            <li key={i}>
              {s.document} ({s.edition}){s.locator ? `, ${s.locator}` : ""}
              {s.note ? <em> — {s.note}</em> : null}
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
}

function Result({
  data,
  locale,
  t,
  label = "",
  rawKey = "",
}: {
  data: unknown;
  locale: Locale;
  t: Messages;
  label?: string;
  rawKey?: string;
}): ReactNode {
  if (isTraced(data)) return <TracedCard label={label} traced={data} locale={locale} t={t} />;
  if (typeof data === "boolean") {
    const positive = data;
    const text = positive ? t.calculators.yes : t.calculators.no;
    return (
      <div className="result-row">
        <span>{label}</span>
        <span className={/compliant/.test(rawKey) ? (positive ? "status-ok" : "status-fail") : ""}>{text}</span>
      </div>
    );
  }
  if (typeof data === "number" || typeof data === "string") {
    return (
      <div className="result-row">
        <span>{label}</span>
        <strong>{typeof data === "number" ? formatNumber(data, locale) : (pick(VALUES[data], locale) ?? data)}</strong>
      </div>
    );
  }
  if (Array.isArray(data)) {
    if (data.length === 0) return null;
    if (data.every((item) => typeof item === "string")) {
      return (
        <div className="result-group">
          {label && <h4>{label}</h4>}
          <ul className="notes">
            {data.map((item, i) => (
              <li key={i}>{item}</li>
            ))}
          </ul>
        </div>
      );
    }
    if (data.every((item) => Array.isArray(item) && item.length === 2 && typeof item[1] === "boolean")) {
      return (
        <div className="result-group">
          {label && <h4>{label}</h4>}
          {data.map((item, i) => (
            <div key={i} className="result-row">
              <span>{String(item[0])}</span>
              <span className={item[1] ? "status-ok" : "status-fail"}>
                {item[1] ? t.calculators.yes : t.calculators.no}
              </span>
            </div>
          ))}
        </div>
      );
    }
    return (
      <div className="result-group">
        {label && <h4>{label}</h4>}
        {data.map((item, i) => (
          <Result key={i} data={item} locale={locale} t={t} label={isTraced(item) ? item.formula : ""} />
        ))}
      </div>
    );
  }
  if (data && typeof data === "object") {
    return (
      <div className="result-group">
        {label && <h4>{label}</h4>}
        {Object.entries(data).map(([k, v]) => (
          <Result key={k} data={v} locale={locale} t={t} label={resultLabel(k, locale)} rawKey={k} />
        ))}
      </div>
    );
  }
  return null;
}

/** Lower case without accents, so that "energie" finds "énergie". */
function plain(text: string): string {
  return text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
}

type Failure = { status: number; message: string };

function errorMessage(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d: { loc?: (string | number)[]; msg?: string }) => `${(d.loc ?? []).slice(1).join(".")}: ${d.msg ?? ""}`)
      .join(" ; ");
  }
  return JSON.stringify(detail);
}

// --- Component -------------------------------------------------------------------

export function Calculators({ apiUrl, locale, t }: { apiUrl: string; locale: Locale; t: Messages }) {
  const [api, setApi] = useState<OpenApi | null>(null);
  const [unavailable, setUnavailable] = useState(false);
  const [path, setPath] = useState(TOOLS[0].path);
  const [values, setValues] = useState<Record<string, string | boolean>>({});
  const [result, setResult] = useState<unknown>(null);
  const [sent, setSent] = useState<Record<string, unknown>>({});
  const [failure, setFailure] = useState<Failure | null>(null);
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState("");
  const main = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch(`${apiUrl}/openapi.json`)
      .then((r) => {
        if (!r.ok) throw new Error(String(r.status));
        return r.json() as Promise<OpenApi>;
      })
      .then(setApi)
      .catch(() => setUnavailable(true));
  }, [apiUrl]);

  const available = useMemo(
    () => (api ? TOOLS.filter((tool) => fieldsOf(tool, api) !== null) : []),
    [api],
  );
  const tool = available.find((x) => x.path === path) ?? available[0];
  const fields = useMemo(() => (api && tool ? (fieldsOf(tool, api) ?? []) : []), [api, tool]);

  const wanted = plain(query.trim());
  const groups = (Object.keys(CATEGORIES) as (keyof typeof CATEGORIES)[])
    .map((category) => ({
      category,
      items: available.filter((x) => x.category === category && plain(`${pick(x.name, locale)} ${pick(CATEGORIES[category], locale)}`).includes(wanted)),
    }))
    .filter((group) => group.items.length > 0);

  function choose(next: string) {
    // On a narrow screen the form is below the list: bring it into view.
    if (window.matchMedia("(max-width: 1000px)").matches) main.current?.scrollIntoView({ behavior: "smooth" });
    setPath(next);
    setValues({});
    setResult(null);
    setFailure(null);
  }

  function valueOf(field: Field): string | boolean {
    return values[field.name] ?? field.initial;
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!tool) return;
    const body: Record<string, unknown> = {};
    for (const field of fields) {
      const value = valueOf(field);
      if (field.kind === "boolean") body[field.name] = value === true;
      else if (value === "") continue;
      else if (field.kind === "number") body[field.name] = Number(value);
      else body[field.name] = field.numeric ? Number(value) : value;
    }
    setBusy(true);
    setFailure(null);
    setResult(null);
    try {
      const response = await fetch(`${apiUrl}${tool.path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data: unknown = await response.json();
      if (!response.ok) {
        const detail = (data as { detail?: unknown }).detail;
        setFailure({ status: response.status, message: errorMessage(detail) });
      } else {
        setSent(body);
        setResult(data);
      }
    } catch {
      setFailure({ status: 0, message: t.apiUnavailable });
    } finally {
      setBusy(false);
    }
  }

  const statusText: Record<number, string> = {
    422: t.calculators.invalid,
    409: t.calculators.refused,
    503: t.calculators.missing,
  };

  return (
    <section className="calculators">
      <header className="calculators-head">
        <h1>{t.calculators.title}</h1>
        <p className="g-lead">{t.calculators.intro}</p>
      </header>
      {unavailable && <p className="error">{t.apiUnavailable}</p>}
      {!api && !unavailable && <p>{t.loading}</p>}
      {tool && (
        <nav className="tool-list no-print" aria-label={t.calculators.choose}>
          <label className="tool-search">
            <Icon name="search" size={18} />
            <input type="search" value={query} placeholder={t.calculators.search} aria-label={t.calculators.search} onChange={(e) => setQuery(e.target.value)} />
          </label>
          <div className="tool-groups">
            {groups.map(({ category, items }) => (
              <section key={category}>
                <h2>{pick(CATEGORIES[category], locale)}</h2>
                {items.map((x) => (
                  <button key={x.path} type="button" aria-pressed={x.path === tool.path} onClick={() => choose(x.path)}>
                    {pick(x.name, locale)}
                  </button>
                ))}
              </section>
            ))}
            {groups.length === 0 && <p className="g-help">{t.calculators.none}</p>}
          </div>
        </nav>
      )}
      {tool && (
        <div className="tool-main" ref={main}>
          <h2>{pick(tool.name, locale)}</h2>
          <p className="g-help">{pick(CATEGORIES[tool.category], locale)}</p>
          <form className="tool-form" onSubmit={submit}>
            {fields.map((field) => {
              const label = pick(FIELDS[field.name], locale) ?? humanize(field.name);
              const id = `field-${field.name}`;
              // Optional in the API because direct current has none; needed otherwise.
              const required =
                field.required ||
                (tool.path === "/calculations/design-current" && field.name === "power_factor" && fields.some((f) => f.name === "system" && valueOf(f) !== "dc"));
              if (field.kind === "boolean") {
                return (
                  <label key={field.name} className="check" htmlFor={id}>
                    <input
                      id={id}
                      type="checkbox"
                      checked={valueOf(field) === true}
                      onChange={(e) => setValues({ ...values, [field.name]: e.target.checked })}
                    />
                    {label}
                  </label>
                );
              }
              return (
                <label key={field.name} htmlFor={id}>
                  <span>
                    {label}
                    {!required && <small> ({t.calculators.optional})</small>}
                  </span>
                  {field.kind === "select" ? (
                    <select
                      id={id}
                      value={String(valueOf(field))}
                      required={field.required}
                      onChange={(e) => setValues({ ...values, [field.name]: e.target.value })}
                    >
                      {!field.required && <option value="">—</option>}
                      {field.options.map((option) => (
                        <option key={option} value={option}>
                          {pick(VALUES[option], locale) ?? option}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      id={id}
                      type="number"
                      inputMode="decimal"
                      step={field.step}
                      min={field.min}
                      max={field.max}
                      required={required}
                      value={String(valueOf(field))}
                      onChange={(e) => setValues({ ...values, [field.name]: e.target.value })}
                    />
                  )}
                </label>
              );
            })}
            <button type="submit" disabled={busy}>
              {busy ? t.calculators.running : t.calculators.run}
            </button>
          </form>
          {failure && (
            <div className="error" role="alert">
              <strong>{statusText[failure.status] ?? t.calculators.failed}</strong> {failure.message}
            </div>
          )}
          {result != null && (
            <div className="result" aria-live="polite">
              <h3>{t.calculators.result}</h3>
              <Result data={result} locale={locale} t={t} label={isTraced(result) ? pick(tool.name, locale) : ""} />
            </div>
          )}
          {result != null && (
            <Report
              title={pick(tool.name, locale) ?? tool.path}
              inputs={sent}
              result={result}
              locale={locale}
              t={t}
            />
          )}
        </div>
      )}
    </section>
  );
}
