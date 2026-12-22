"use client";

import type { Locale } from "@/i18n/messages";
import { fill, type ProjectText } from "@/i18n/project";

import type { Summary } from "./project-model";

function fmt(value: number | null | undefined, locale: Locale, digits = 1): string {
  if (value === null || value === undefined) return "–";
  return new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(value);
}

/** Power at the origin, transformer loading and power factor correction. */
export function OriginSummary({ summary, locale, text }: { summary: Summary; locale: Locale; text: ProjectText }) {
  const i = text.originItems;
  const tiles: [string, string, boolean?][] = [
    [i.p, `${fmt(summary.active_kw, locale)} kW`],
    [i.q, `${fmt(summary.reactive_kvar, locale)} kvar`],
    [i.s, `${fmt(summary.apparent_kva, locale)} kVA`],
    [i.pf, fmt(summary.power_factor, locale, 3)],
    [i.loading, `${fmt(summary.transformer_loading_percent, locale, 0)} %`, summary.transformer_loading_percent > 100],
  ];
  const units = summary.transformers ?? 1;
  if (units > 1) tiles.push([i.units, fill(i.unitsValue, { n: units, m: summary.transformers_in_service ?? units }, locale)]);
  if (summary.transformer_rating_needed_kva)
    tiles.push([(summary.transformers ?? 1) > 1 ? i.neededPer : i.needed, `${fmt(summary.transformer_rating_needed_kva, locale, 0)} kVA`]);
  if (summary.compensation_kvar !== null) tiles.push([i.bank, `${fmt(summary.compensation_kvar, locale)} kvar`]);
  if (summary.resonance_order !== null) tiles.push([i.h0, fmt(summary.resonance_order, locale, 1)]);
  return (
    <section className="origin-summary" aria-label={text.origin}>
      <h3>{text.origin}</h3>
      <dl>
        {tiles.map(([k, v, bad]) => (
          <div key={k} className={bad ? "tile tile-ko" : "tile"}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      {summary.transformer_loading_percent > 100 && summary.transformer_rating_needed_kva && (
        <p className="error">{fill(text.transformerOverload, { kva: summary.transformer_rating_needed_kva }, locale)}</p>
      )}
    </section>
  );
}
