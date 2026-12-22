"use client";

import { useEffect, useRef, useState } from "react";

import type { Locale } from "@/i18n/messages";
import { fill, type ProjectText } from "@/i18n/project";
import { workspaceText } from "@/i18n/workspace";

import { deviceLabel } from "./project-diagram";
import { times, type ElementResult, type ProjectResult, type ProjectState } from "./project-model";
import { findFixes, type Fix } from "./project-solver";

/** What is left to do on the project: the faults, each with solutions the
 * engine has tried, then the points only the engineer can settle. */
export function ProjectReview({
  state,
  result,
  results,
  stale,
  locale,
  text,
  valueLabel,
  decimals,
  design,
  onShow,
  onApply,
}: {
  state: ProjectState;
  result: ProjectResult | null;
  results: Map<string, ElementResult>;
  stale: boolean;
  locale: Locale;
  text: ProjectText;
  valueLabel: (value: string) => string;
  decimals: (text: string) => string;
  design: (state: ProjectState) => Promise<ProjectResult | null>;
  onShow: (id: string) => void;
  onApply: (state: ProjectState) => void;
}) {
  const t = workspaceText[locale];
  if (!result || stale) return <p className="muted">{t.recalculating}</p>;

  const items = new Map(state.items.map((i) => [i.name.trim(), i]));
  /** Element whose refusal blocks this one, if any. */
  const blockedBy = (e: ElementResult): ElementResult | null => {
    for (let up = e.parent ? results.get(e.parent) : undefined; up; up = up.parent ? results.get(up.parent) : undefined)
      if (up.refused) return blockedBy(up) ?? up;
    return null;
  };
  const faults = result.elements.filter((e) => !e.compliant);
  const roots = faults.filter((e) => !e.refused || !blockedBy(e));
  const blocked = (root: ElementResult) => faults.filter((e) => e.refused && blockedBy(e) === root).length;

  const raised = result.elements.flatMap((e) => e.corrections.filter((c) => c.key.startsWith("section_raised")).map((c) => ({ name: e.name, c })));
  const open = new Map<string, string[]>();
  for (const e of result.elements) for (const u of e.unchecked) open.set(u, [...(open.get(u) ?? []), e.name]);
  const link = (name: string) => {
    const item = items.get(name);
    return (
      <button key={name} type="button" className="link" onClick={() => item && onShow(item.id)}>
        {name}
      </button>
    );
  };

  return (
    <div className="review">
      <h3>
        {t.faults} ({roots.length})
      </h3>
      {roots.length === 0 && <p className="status-ok">✓ {t.noFault}</p>}
      <ul className="review-faults">
        {roots.map((e) => {
          const item = items.get(e.name);
          return (
            item && (
              <li key={item.id}>
                <div className="panel-title">
                  <strong>{link(e.name)}</strong>
                  <span className={`badge ${e.refused ? "badge-warn" : "badge-ko"}`}>{e.refused ? text.refused : text.ko}</span>
                </div>
                {e.refused && <p>{decimals(e.refused)}</p>}
                {e.checks
                  .filter((c) => !c.compliant)
                  .map((c) => (
                    <p key={c.key}>
                      <strong>{text.checkNames[c.key] ?? c.key}</strong> : {decimals(`${c.value} ${c.requirement}`)}
                    </p>
                  ))}
                {blocked(e) > 0 && <p className="muted">{fill(t.downstream, { n: blocked(e) }, locale)}</p>}
                <Solutions
                  key={JSON.stringify(state)}
                  search={() => findFixes(state, item, results, design)}
                  locale={locale}
                  valueLabel={valueLabel}
                  onApply={onApply}
                />
              </li>
            )
          );
        })}
      </ul>

      {open.size > 0 && (
        <>
          <h3>
            {t.toCheck} ({open.size})
          </h3>
          <p className="muted">{t.toCheckIntro}</p>
          <ul className="review-points">
            {[...open].map(([point, names]) => (
              <li key={point}>
                <details>
                  <summary>
                    {text.uncheckedText[point] ?? point} <span className="muted">({names.length})</span>
                  </summary>
                  <p>{names.map(link)}</p>
                </details>
              </li>
            ))}
          </ul>
        </>
      )}

      {raised.length > 0 && (
        <>
          <h3>
            {t.corrections} ({raised.length})
          </h3>
          <ul className="review-points">
            {raised.map(({ name, c }, i) => (
              <li key={i}>
                {link(name)} {fill(text.correctionText[c.key] ?? c.key, c.params, locale)}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function Solutions({
  search,
  locale,
  valueLabel,
  onApply,
}: {
  search: () => Promise<Fix[]>;
  locale: Locale;
  valueLabel: (value: string) => string;
  onApply: (state: ProjectState) => void;
}) {
  const t = workspaceText[locale];
  const [fixes, setFixes] = useState<Fix[] | "searching" | null>(null);
  const shown = useRef(true);
  useEffect(() => {
    shown.current = true;
    return () => {
      shown.current = false;
    };
  }, []);
  const n = (value: number | null) => (value === null ? "–" : new Intl.NumberFormat(locale, { maximumFractionDigits: 2 }).format(value));
  const start = async () => {
    setFixes("searching");
    const found = await search().catch(() => []);
    if (shown.current) setFixes(found);
  };

  if (!Array.isArray(fixes))
    return (
      <button type="button" className="primary" disabled={fixes === "searching"} onClick={start}>
        {fixes === "searching" ? t.searching : t.findFixes}
      </button>
    );
  if (fixes.length === 0) return <p role="status">{t.noFix}</p>;
  return (
    <div role="status">
      <p className="muted">{t.fixesIntro}</p>
      <ul className="review-fixes">
        {fixes.map((fix) => {
          const params = { ...fix.params, n: fix.after.parallel, arrangement: valueLabel(String(fix.params.arrangement ?? "")) };
          return (
            <li key={fix.key}>
              <div>
                <strong>{fill(t.fix[fix.key], params, locale)}</strong>
                <span>
                  {fill(t.fixResult, {
                    device: deviceLabel(fix.after, locale),
                    section: times(fix.after.parallel, n(fix.after.section_mm2)),
                    drop: n(fix.after.drop_from_origin_percent),
                  })}
                </span>
                <span className="muted">{fill(t.fixNote[fix.key], params)}</span>
              </div>
              <button type="button" onClick={() => onApply(fix.state)}>
                {t.apply}
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
