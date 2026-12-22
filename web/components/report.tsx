"use client";

import { useState } from "react";

import type { Locale, Messages } from "@/i18n/messages";
import { FIELDS, RESULTS, VALUES, pick } from "@/i18n/tools";

type Source = { document: string; edition: string; locator: string; note?: string | null };
type Traced = { value: number; unit: string; formula: string; inputs: Record<string, string>; sources: Source[] };

type Row = { label: string; value: string; formula?: string; refs: number[] };

const HEADER_KEY = "report-header";
type Header = { project: string; reference: string; author: string };

function isTraced(value: unknown): value is Traced {
  return typeof value === "object" && value !== null && "value" in value && "formula" in value && "sources" in value;
}

function label(key: string, locale: Locale): string {
  return pick(RESULTS[key], locale) ?? pick(FIELDS[key], locale) ?? key.replace(/_/g, " ");
}

function number(value: number, locale: Locale): string {
  return new Intl.NumberFormat(locale, { maximumSignificantDigits: 4 }).format(value);
}

/** Flattens a result into report rows, numbering each distinct source once. */
function collect(data: unknown, locale: Locale, t: Messages) {
  const sources: Source[] = [];
  const rows: Row[] = [];
  const ref = (s: Source) => {
    const key = `${s.document}|${s.edition}|${s.locator}`;
    let i = sources.findIndex((x) => `${x.document}|${x.edition}|${x.locator}` === key);
    if (i < 0) i = sources.push(s) - 1;
    return i + 1;
  };
  const walk = (value: unknown, name: string) => {
    if (isTraced(value)) {
      const unit = value.unit === "1" ? "" : ` ${value.unit}`;
      rows.push({
        label: name || value.formula,
        value: `${number(value.value, locale)}${unit}`,
        formula: value.formula,
        refs: [...new Set(value.sources.map(ref))],
      });
    } else if (typeof value === "boolean") {
      rows.push({ label: name, value: value ? t.calculators.yes : t.calculators.no, refs: [] });
    } else if (typeof value === "number") {
      rows.push({ label: name, value: number(value, locale), refs: [] });
    } else if (typeof value === "string") {
      if (name !== "markdown" && name !== "csv") rows.push({ label: name, value: pick(VALUES[value], locale) ?? value, refs: [] });
    } else if (Array.isArray(value)) {
      value.forEach((item) => {
        if (Array.isArray(item) && item.length === 2) {
          rows.push({ label: String(item[0]), value: item[1] ? t.calculators.yes : t.calculators.no, refs: [] });
        } else walk(item, typeof item === "string" ? name : "");
      });
    } else if (value && typeof value === "object") {
      for (const [k, v] of Object.entries(value)) walk(v, label(k, locale));
    }
  };
  walk(data, "");
  return { rows, sources };
}

function readHeader(): Header {
  try {
    const saved = JSON.parse(window.localStorage.getItem(HEADER_KEY) ?? "{}") as Partial<Header>;
    return { project: saved.project ?? "", reference: saved.reference ?? "", author: saved.author ?? "" };
  } catch {
    return { project: "", reference: "", author: "" };
  }
}

export function Report({
  title,
  inputs,
  result,
  locale,
  t,
}: {
  title: string;
  inputs: Record<string, unknown>;
  result: unknown;
  locale: Locale;
  t: Messages;
}) {
  const [header, setHeader] = useState<Header>(readHeader);
  const { rows, sources } = collect(result, locale, t);
  const date = new Intl.DateTimeFormat(locale, { dateStyle: "long" }).format(new Date());

  function update(key: keyof Header, value: string) {
    const next = { ...header, [key]: value };
    setHeader(next);
    window.localStorage.setItem(HEADER_KEY, JSON.stringify(next));
  }

  return (
    <article className="report" aria-label={t.report.title}>
      <div className="report-tools no-print">
        <h3>{t.report.title}</h3>
        <div className="report-header-form">
          {(["project", "reference", "author"] as const).map((key) => (
            <label key={key}>
              {t.report[key]}
              <input value={header[key]} onChange={(e) => update(key, e.target.value)} />
            </label>
          ))}
        </div>
        <button type="button" onClick={() => window.print()}>
          {t.report.print}
        </button>
      </div>

      <div className="report-sheet">
        <header className="report-head">
          <div>
            <p className="report-kicker">{t.report.kicker}</p>
            <h2>{title}</h2>
          </div>
          <dl>
            {header.project && (
              <>
                <dt>{t.report.project}</dt>
                <dd>{header.project}</dd>
              </>
            )}
            {header.reference && (
              <>
                <dt>{t.report.reference}</dt>
                <dd>{header.reference}</dd>
              </>
            )}
            {header.author && (
              <>
                <dt>{t.report.author}</dt>
                <dd>{header.author}</dd>
              </>
            )}
            <dt>{t.report.date}</dt>
            <dd>{date}</dd>
          </dl>
        </header>

        <h4>{t.report.inputs}</h4>
        <table>
          <tbody>
            {Object.entries(inputs).map(([key, value]) => (
              <tr key={key}>
                <th scope="row">{pick(FIELDS[key], locale) ?? key.replace(/_/g, " ")}</th>
                <td>
                  {typeof value === "boolean"
                    ? value
                      ? t.calculators.yes
                      : t.calculators.no
                    : typeof value === "number"
                      ? number(value, locale)
                      : (pick(VALUES[String(value)], locale) ?? String(value))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        <h4>{t.report.results}</h4>
        <table>
          <thead>
            <tr>
              <th scope="col">{t.report.quantity}</th>
              <th scope="col">{t.report.value}</th>
              <th scope="col">{t.calculators.formula.replace(/\s*:$/, "")}</th>
              <th scope="col">{t.report.refs}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i}>
                <th scope="row">{row.label}</th>
                <td className="num">{row.value}</td>
                <td>{row.formula && <code>{row.formula}</code>}</td>
                <td>{row.refs.map((r) => `[${r}]`).join(" ")}</td>
              </tr>
            ))}
          </tbody>
        </table>

        {sources.length > 0 && (
          <>
            <h4>{t.report.sources}</h4>
            <ol className="report-sources">
              {sources.map((s, i) => (
                <li key={i}>
                  {s.document} ({s.edition}){s.locator ? `, ${s.locator}` : ""}
                  {s.note ? `. ${s.note}` : ""}
                </li>
              ))}
            </ol>
          </>
        )}

        <footer className="report-foot">{t.report.disclaimer}</footer>
      </div>
    </article>
  );
}
