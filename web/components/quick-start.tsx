"use client";

import { CircuitScene } from "@/components/circuit-scene";
import { circuitScene, verdictOf, type CircuitProps } from "@/components/guided-circuit";
import { localised, parse, Status } from "@/components/guided-ui";
import { Icon } from "@/components/icons";
import { C, HOME, KNOWN, NEEDS, UNITS, say, type Text } from "@/i18n/guided";

const QUICK_UNITS: [unit: string, known: string][] = [
  ["kW", "active"],
  ["W", "active"],
  ["A", "current"],
  ["kVA", "apparent"],
];

/** The home page's sentence: three figures, and the circuit drawn below. It shares
 * its answers with the guided screen, where every other question can be refined. */
export function QuickStart({ form, set, reply, locale }: CircuitProps) {
  const t = (text: Text, params?: Record<string, string>) => say(text, locale, params);
  const { answer, stale, retry } = reply;
  const data = answer.state === "done" ? answer.data : null;
  const result = data?.result ?? null;
  const verdict = result && verdictOf(result);
  const bad = (value: string) => {
    const n = parse(value);
    return n !== null && !(n > 0);
  };
  const listed = QUICK_UNITS.some(([unit, known]) => unit === form.unit && known === form.known);
  return (
    <section className="hero" data-view="home" aria-labelledby="hero-title">
      <h1 id="hero-title">{t(HOME.question)}</h1>
      <form className="hero-form" onSubmit={(e) => e.preventDefault()}>
        <span>{t(HOME.draws)}</span>
        <span className="hero-pair">
          <input
            aria-label={t(C.value)}
            inputMode="decimal"
            autoComplete="off"
            value={form.value}
            aria-invalid={bad(form.value)}
            onChange={(e) => set({ value: e.target.value })}
          />
          <select
            aria-label={t(C.unit)}
            value={listed ? form.unit : ""}
            onChange={(e) => set({ unit: e.target.value, known: QUICK_UNITS.find(([u]) => u === e.target.value)?.[1] ?? "active" })}
          >
            {!listed && (
              <option value="">
                {UNITS[form.unit].label ? t(UNITS[form.unit].label as Text) : form.unit} ({t(KNOWN[form.known].name).toLowerCase()})
              </option>
            )}
            {QUICK_UNITS.map(([unit]) => (
              <option key={unit}>{unit}</option>
            ))}
          </select>
        </span>
        <span className="hero-pair">
          <span>{t(HOME.on)}</span>
          <select aria-label={t(C.supply)} value={form.phases} onChange={(e) => set({ phases: e.target.value, voltage: e.target.value === "3" ? "400" : "230" })}>
            <option value="1">{t(C.single)} 230 V</option>
            <option value="3">{t(C.three)} 400 V</option>
          </select>
        </span>
        <span className="hero-pair">
          <span>{t(HOME.at)}</span>
          <input
            aria-label={t(C.length)}
            inputMode="decimal"
            autoComplete="off"
            value={form.length}
            aria-invalid={bad(form.length)}
            onChange={(e) => set({ length: e.target.value })}
          />
          <span>{t(HOME.metres)}</span>
        </span>
      </form>
      <div className="hero-result" aria-live="polite" aria-busy={stale}>
        {result ? (
          <>
            <CircuitScene scene={circuitScene(result, form, locale)} stale={stale} />
            <div className="hero-foot">
              <span className={`badge badge-${verdict}`}>{t({ ok: C.ok, warn: C.partial, ko: C.ko }[verdict ?? "warn"])}</span>
              <p>{form.sample ? t(HOME.sample) : t(verdict === "warn" ? HOME.partial : verdict === "ko" ? HOME.failed : HOME.assumed)}</p>
              <a className="cta" href="#circuit">
                {t(HOME.refine)} <Icon name="arrow" size={18} />
              </a>
            </div>
          </>
        ) : data?.needs ? (
          <div className="hero-foot">
            <p>{t(NEEDS[data.needs.key], localised(data.needs.params, locale))}</p>
            <a className="cta" href="#circuit">
              {t(HOME.refine)} <Icon name="arrow" size={18} />
            </a>
          </div>
        ) : answer.state === "busy" ? (
          <CircuitScene scene={null} />
        ) : (
          <Status state={answer.state} locale={locale} waiting={t(HOME.waiting)} retry={retry} />
        )}
      </div>
    </section>
  );
}
