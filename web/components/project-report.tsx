"use client";

import { messages, type Locale } from "@/i18n/messages";
import { fill, type ProjectText } from "@/i18n/project";

import { Diagram, deviceLabel } from "./project-diagram";
import { OriginSummary } from "./project-summary";
import type { Comparison } from "./project-compare";
import { ComparisonTable } from "./project-compare-view";
import { billOfQuantities, governingLength, times, type ElementResult, type ProjectResult, type ProjectState } from "./project-model";

export type Revision = { index: string; date: string; note: string };
export type Header = { project: string; reference: string; author: string; checker: string; approver: string; revisions: Revision[] };
export const HEADER_KEY = "report-header";
export const EMPTY_HEADER: Header = { project: "", reference: "", author: "", checker: "", approver: "", revisions: [] };

/** A header from a save (browser or project file), any missing field emptied. */
export function toHeader(value: unknown): Header {
  const v = (value && typeof value === "object" ? value : {}) as Partial<Record<keyof Header, unknown>>;
  const str = (x: unknown) => (typeof x === "string" ? x.slice(0, 200) : "");
  const revisions = Array.isArray(v.revisions)
    ? v.revisions
        .filter((r): r is Record<string, unknown> => !!r && typeof r === "object")
        .map((r) => ({ index: str(r.index), date: str(r.date), note: str(r.note) }))
    : [];
  return {
    project: str(v.project),
    reference: str(v.reference),
    author: str(v.author),
    checker: str(v.checker),
    approver: str(v.approver),
    revisions,
  };
}

export function readHeader(): Header {
  try {
    return toHeader(JSON.parse(window.localStorage.getItem(HEADER_KEY) ?? "{}"));
  } catch {
    return EMPTY_HEADER;
  }
}

/** Next revision index: A, B, … Z, then AA; the first one is A. */
export function nextRevisionIndex(revisions: Revision[]): string {
  const last = revisions.at(-1)?.index.trim().toUpperCase() ?? "";
  if (!/^[A-Z]+$/.test(last)) return "A";
  const chars = last.split("");
  let i = chars.length - 1;
  while (i >= 0 && chars[i] === "Z") chars[i--] = "A";
  if (i < 0) return "A" + chars.join("");
  chars[i] = String.fromCharCode(chars[i].charCodeAt(0) + 1);
  return chars.join("");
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
  comparison = null,
}: {
  header: Header;
  comparison?: { label: string; data: Comparison } | null;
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
  const current = header.revisions.at(-1);
  const arcs = result.elements.flatMap((e) => {
    const item = state.items.find((i) => i.kind === "board" && i.name.trim() === e.name);
    const electrodes = item?.kind === "board" ? (item.arc_flash?.electrodes ?? "") : "";
    return e.arc_flash ? [{ element: e, arc: e.arc_flash, electrodes }] : [];
  });
  notes.push(...result.elements.filter((e) => e.arc_flash_refused).map((e) => `${e.name} : ${text.arcRefused} : ${e.arc_flash_refused}`));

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
          {header.checker && (
            <>
              <dt>{text.checker}</dt>
              <dd>{header.checker}</dd>
            </>
          )}
          {header.approver && (
            <>
              <dt>{text.approver}</dt>
              <dd>{header.approver}</dd>
            </>
          )}
          {current && (
            <>
              <dt>{text.revisionIndex}</dt>
              <dd>{current.index}</dd>
            </>
          )}
          <dt>{text.standard}</dt>
          <dd>{s.standard === "nf_c_15_100" ? "NF C 15-100" : "IEC 60364"}</dd>
          <dt>{labels.date}</dt>
          <dd>{date}</dd>
        </dl>
      </header>

      {header.revisions.length > 0 && (
        <table className="schedule revisions">
          <thead>
            <tr>
              <th scope="col">{text.revisionIndex}</th>
              <th scope="col">{labels.date}</th>
              <th scope="col">{text.revisionNote}</th>
            </tr>
          </thead>
          <tbody>
            {header.revisions.map((r, i) => (
              <tr key={i}>
                <td>{r.index}</td>
                <td>{/^\d{4}-\d{2}-\d{2}$/.test(r.date) ? new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(new Date(`${r.date}T12:00:00`)) : r.date}</td>
                <td>{r.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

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
              <td>
                {deviceLabel(e, locale)}
                {e.reference ? ` · ${e.reference.manufacturer} ${e.reference.reference}` : ""}
              </td>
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

      {arcs.length > 0 && (
        <>
          <h3>{text.arcTitle}</h3>
          <table className="schedule">
            <thead>
              <tr>
                {[text.board, text.arcElectrodes, text.arcEnergy, text.arcBoundary, text.arcCurrents, text.arcDurations, text.arcIkCase].map((h) => (
                  <th key={h} scope="col">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {arcs.map(({ element: e, arc, electrodes }) => (
                <tr key={e.name}>
                  <td>{e.name}</td>
                  <td>{electrodes}</td>
                  <td className="num">{fmt(arc.incident_energy_cal_cm2, locale, 2)} cal/cm²</td>
                  <td className="num">{fmt(arc.flash_boundary_mm, locale, 0)} mm</td>
                  <td className="num">
                    {fmt(arc.arcing_current_ka, locale, 2)} / {fmt(arc.reduced_arcing_current_ka, locale, 2)} kA
                  </td>
                  <td className="num">
                    {fmt(arc.arc_duration_ms, locale, 0)} / {arc.reduced_arc_duration_ms === null ? "–" : fmt(arc.reduced_arc_duration_ms, locale, 0)} ms
                    {arc.durations_derived ? " *" : ""}
                  </td>
                  <td>{arc.ik_case === "min" ? text.arcIkMin : text.arcIkMax}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted">
            {text.arcProvenance}.{arcs.some((a) => a.arc.durations_derived) ? ` * ${text.arcDerived}.` : ""}
          </p>
        </>
      )}

      {comparison && (
        <>
          <h3>{fill(text.compareTitle, { label: comparison.label })}</h3>
          <ComparisonTable comparison={comparison.data} label={comparison.label} text={text} />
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
