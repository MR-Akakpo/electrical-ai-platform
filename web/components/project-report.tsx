"use client";

import { messages, type Locale } from "@/i18n/messages";
import { fill, type ProjectText } from "@/i18n/project";

import { Diagram, deviceLabel } from "./project-diagram";
import { OriginSummary } from "./project-summary";
import { billOfQuantities, governingLength, times, type ElementResult, type ProjectResult, type ProjectState } from "./project-model";

export type Header = { project: string; reference: string; author: string };
export const HEADER_KEY = "report-header";

export function readHeader(): Header {
  try {
    const saved = JSON.parse(window.localStorage.getItem(HEADER_KEY) ?? "{}") as Partial<Header>;
    return { project: saved.project ?? "", reference: saved.reference ?? "", author: saved.author ?? "" };
  } catch {
    return { project: "", reference: "", author: "" };
  }
}

function fmt(value: number | null | undefined, locale: Locale, digits = 1): string {
  if (value === null || value === undefined) return "–";
  return new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(value);
}

/** Printable note of the whole installation, shown only when printing. */
export function ProjectReport({
  state,
  result,
  results,
  locale,
  text,
  header,
}: {
  header: Header;
  state: ProjectState;
  result: ProjectResult;
  results: Map<string, ElementResult>;
  locale: Locale;
  text: ProjectText;
}) {
  const labels = messages[locale].report;
  const date = new Intl.DateTimeFormat(locale, { dateStyle: "long" }).format(new Date());
  const s = state.supply;
  const notes = result.elements.flatMap((e) => [
    ...(e.refused ? [`${e.name} : ${text.refused} : ${e.refused}`] : []),
    ...e.corrections.map((c) => `${e.name} : ${fill(text.correctionText[c.key] ?? c.key, c.params, locale)}`),
  ]);
  const unchecked = [...new Set(result.elements.flatMap((e) => e.unchecked))];
  const head = text.scheduleHeader;
  const quantities = billOfQuantities(state, result);

  return (
    <article className="project-report" aria-hidden="true">
      <header className="report-head">
        <div>
          <p className="report-kicker">{text.reportTitle}</p>
          {header.project && <h2>{header.project}</h2>}
        </div>
        <dl>
          {header.reference && (
            <>
              <dt>{labels.reference}</dt>
              <dd>{header.reference}</dd>
            </>
          )}
          {header.author && (
            <>
              <dt>{labels.author}</dt>
              <dd>{header.author}</dd>
            </>
          )}
          <dt>{labels.date}</dt>
          <dd>{date}</dd>
        </dl>
      </header>

      <p>
        {text.transformer} {fmt(s.kva, locale, 0)} kVA, ucc {fmt(s.ukr, locale)} %, {fmt(s.mv_kv, locale)} kV /{" "}
        {fmt(s.lv_v, locale, 0)} V · {text.earthing} {s.earthing} ·{" "}
        <strong className={result.compliant ? "status-ok" : "status-fail"}>
          {result.compliant ? text.allCompliant : `${result.elements.filter((e) => !e.compliant).length} × ${text.ko}`}
        </strong>
      </p>

      {result.summary && <OriginSummary summary={result.summary} locale={locale} text={text} />}

      <h3>{text.reportDiagram}</h3>
      <Diagram state={state} results={results} selected={null} locale={locale} text={text} printable />

      <h3>{text.reportSchedule}</h3>
      <table className="schedule">
        <thead>
          <tr>
            {[0, 1, 2, 16, 3, 4, 8, 9, 10, 11, 12, 13, 14, 15].map((i) => (
              <th key={i} scope="col">
                {head[i]}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {result.elements.map((e) => (
            <tr key={e.name}>
              <th scope="row">{e.name}</th>
              <td>{e.parent ?? text.fromTransformer}</td>
              <td className="num">{fmt(e.ib_a, locale)}</td>
              <td>{e.phase ?? ""}</td>
              <td>{deviceLabel(e, locale)}</td>
              <td className="num">{fmt(e.device?.breaking_capacity_needed_a ? e.device.breaking_capacity_needed_a / 1000 : null, locale)}</td>
              <td className="num">{times(e.parallel, fmt(e.section_mm2, locale))}</td>
              <td className="num">{times(e.parallel, fmt(e.pe_mm2, locale))}</td>
              <td className="num">{fmt(e.iz_a, locale)}</td>
              <td className="num">{fmt(e.length_m, locale, 0)}</td>
              <td className="num">{fmt(e.drop_percent, locale, 2)}</td>
              <td className="num">{fmt(e.drop_from_origin_percent, locale, 2)}</td>
              <td className="num">{fmt(governingLength(e), locale, 0)}</td>
              <td className={e.compliant ? "status-ok" : "status-fail"}>{e.refused ? text.refused : e.compliant ? text.ok : text.ko}</td>
            </tr>
          ))}
        </tbody>
      </table>

      {quantities.length > 0 && (
        <>
          <h3>{text.reportQuantities}</h3>
          <table className="schedule">
            <thead>
              <tr>
                {text.quantitiesHeader.map((h) => (
                  <th key={h} scope="col">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {quantities.map((q) => (
                <tr key={[q.material, q.insulation, q.phases, q.section_mm2, q.pe_mm2].join("|")}>
                  <td>{q.material === "copper" ? "Cu" : "Al"}</td>
                  <td>{q.insulation}</td>
                  <td>{q.phases === 1 ? text.single : text.three}</td>
                  <td className="num">{fmt(q.section_mm2, locale)}</td>
                  <td className="num">{fmt(q.pe_mm2, locale)}</td>
                  <td className="num">{q.circuits}</td>
                  <td className="num">{q.cables}</td>
                  <td className="num">{fmt(q.length_m, locale, 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted">{text.quantitiesNote}</p>
        </>
      )}

      {(notes.length > 0 || unchecked.length > 0) && (
        <>
          <h3>{text.reportNotes}</h3>
          <ul>
            {notes.map((n, i) => (
              <li key={i}>{n}</li>
            ))}
            {unchecked.map((u) => (
              <li key={u}>
                {text.unchecked} : {text.uncheckedText[u] ?? u}
              </li>
            ))}
          </ul>
        </>
      )}

      <h3>{text.reportSources}</h3>
      <ol className="report-sources">
        {result.sources.map((src, i) => (
          <li key={i}>
            {src.document} ({src.edition}){src.locator ? `, ${src.locator}` : ""}
            {src.note ? `. ${src.note}` : ""}
          </li>
        ))}
      </ol>
      <footer className="report-foot">{text.reportDisclaimer}</footer>
    </article>
  );
}
