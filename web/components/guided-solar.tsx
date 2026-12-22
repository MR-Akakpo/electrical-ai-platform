"use client";

import { useState } from "react";

import {
  Choice,
  Details,
  Fact,
  List,
  NumberField,
  PrintButton,
  Question,
  Status,
  num,
  parse,
  useAnswer,
  type Source,
  type Traced,
} from "@/components/guided-ui";
import { SunPicker, siteHours, siteName, type Site } from "@/components/sun-picker";
import { APPLIANCES, C, S, SOLAR_ADVICE, SOLAR_ASSUMPTIONS, say } from "@/i18n/guided";
import type { Locale } from "@/i18n/messages";

type Row = { id: number; name: string; w: string; n: string; h: string; motor: boolean };
type Cable = { current_a: number; fuse_a: number | null; section_mm2: number; drop_percent: number };
type Result = {
  daily_energy_wh: Traced;
  battery_energy_wh: Traced;
  system_voltage_v: number;
  battery_ah: Traced;
  battery_kwh: number;
  depth_of_discharge: number;
  array_w: Traced;
  panels: number;
  installed_w: number;
  inverter_va: Traced;
  surge_va: number;
  controller_a: Traced;
  battery_cable: Cable | null;
  layout: { in_series: number; in_parallel: number; max_voltage_v: number; cable: Cable | null; voltage_ok: boolean } | null;
  sources: Source[];
};

const INITIAL = { psh: "", battery: "lithium", autonomy: "3", panel: "400", ambient: "35", voc: "", vmp: "", isc: "", beta: "", tmin: "", vmax: "", pvLength: "" };
type Form = typeof INITIAL;
const SHEET = ["voc", "vmp", "isc", "beta", "tmin", "vmax", "pvLength"] as const;
const BATTERY_CABLE_M = 2;

function request(rows: Row[], f: Form): object | null {
  const appliances = rows.map((r) => ({ name: r.name.slice(0, 80), power_w: parse(r.w), quantity: parse(r.n), hours_per_day: parse(r.h), motor: r.motor }));
  const complete = appliances.every(
    (a) => a.power_w !== null && a.power_w > 0 && a.quantity !== null && Number.isInteger(a.quantity) && a.quantity >= 1 && a.hours_per_day !== null && a.hours_per_day > 0 && a.hours_per_day <= 24,
  );
  const [psh, autonomy, panel, ambient] = [parse(f.psh), parse(f.autonomy), parse(f.panel), parse(f.ambient)];
  if (!rows.length || !complete || !psh || !autonomy || !panel || ambient === null) return null;
  if (!(psh >= 0.5 && psh <= 9 && autonomy >= 0.5 && autonomy <= 20 && panel > 0 && ambient >= 10 && ambient <= 60)) return null;
  const [voc, vmp, isc, beta, tmin, vmax, pvLength] = SHEET.map((k) => parse(f[k]));
  const full = [voc, vmp, isc, beta, tmin, vmax, pvLength].every((v) => v !== null && Number.isFinite(v));
  return {
    appliances,
    peak_sun_hours: psh,
    autonomy_days: autonomy,
    battery: f.battery,
    panel_w: panel,
    // The cable tables go by steps of 5 °C: the next one up is used.
    ambient_temperature_c: Math.ceil(ambient / 5) * 5,
    battery_cable_length_m: BATTERY_CABLE_M,
    sheet: full
      ? {
          voc_v: voc,
          vmp_v: vmp,
          isc_a: isc,
          voc_coefficient_per_k: -Math.abs(beta ?? 0) / 100,
          minimum_cell_temperature_c: tmin,
          controller_max_voltage_v: vmax,
          cable_length_m: pvLength,
        }
      : null,
  };
}

export function GuidedSolar({ apiUrl, locale }: { apiUrl: string; locale: Locale }) {
  const [rows, setRows] = useState<Row[]>([]);
  const [form, setForm] = useState<Form>(INITIAL);
  const [sample, setSample] = useState(false);
  const [site, setSite] = useState<Site | null>(null);
  const body = request(rows, form);
  const { answer, stale, retry } = useAnswer<Result>(`${apiUrl}/guided/off-grid`, body);
  const t = (text: Parameters<typeof say>[0], params?: Record<string, string>) => say(text, locale, params);
  const field = (key: keyof Form) => ({
    value: form[key],
    onChange: (v: string) => {
      if (key === "psh") {
        setSample(false); // the one figure that depends on the place
        setSite(null);
      }
      setForm((f) => ({ ...f, [key]: v }));
    },
  });
  const pick = (chosen: Site | null) => {
    setSite(chosen);
    setForm((f) => ({ ...f, psh: chosen && siteHours(chosen) >= 0.5 ? String(siteHours(chosen)) : "" }));
  };
  const change = (id: number, patch: Partial<Row>) => setRows((all) => all.map((r) => (r.id === id ? { ...r, ...patch } : r)));
  const add = (row: Omit<Row, "id">) => setRows((all) => [...all, { ...row, id: Math.max(0, ...all.map((r) => r.id)) + 1 }]);
  const example = () => {
    setRows(
      APPLIANCES.slice(0, 4).map((a, i) => ({ id: i + 1, name: t(a.name), w: String(a.w), n: i === 0 ? "4" : "1", h: String(a.h), motor: a.motor ?? false })),
    );
    setForm((f) => ({ ...f, psh: f.psh || "4" }));
    setSample(true);
  };
  const usesSheet = body !== null && "sheet" in body && body.sheet !== null;

  return (
    <section className="guided" data-view="solar" aria-labelledby="solar-title">
      <h2 id="solar-title">{t(S.title)}</h2>
      <p className="g-lead">{t(S.lead)}</p>
      {sample && (
        <p className="g-sample">
          {t(C.sample)}
          <button
            type="button"
            onClick={() => {
              setRows([]);
              setForm(INITIAL);
              setSite(null);
              setSample(false);
            }}
          >
            {t(C.clear)}
          </button>
        </p>
      )}
      <div className="g-layout">
        <form className="g-form" onSubmit={(e) => e.preventDefault()}>
          <Question n={1} title={t(S.q1)} help={t(S.q1help)}>
            <div className="g-chips">
              {APPLIANCES.map((a) => (
                <button key={a.name[1]} type="button" onClick={() => add({ name: t(a.name), w: String(a.w), n: "1", h: String(a.h), motor: a.motor ?? false })}>
                  + {t(a.name)}
                </button>
              ))}
              <button type="button" onClick={() => add({ name: "", w: "", n: "1", h: "", motor: false })}>
                + {t(S.custom)}
              </button>
            </div>
            {rows.map((r) => (
              <div key={r.id} className="g-appliance" role="group" aria-label={r.name || t(S.custom)}>
                <div className="g-field name">
                  <label htmlFor={`appliance-${r.id}`}>{t(S.name)}</label>
                  <input id={`appliance-${r.id}`} value={r.name} placeholder={t(S.custom)} onChange={(e) => change(r.id, { name: e.target.value })} />
                </div>
                <NumberField label={t(S.quantity)} min={1} value={r.n} onChange={(n) => change(r.id, { n })} />
                <NumberField label={t(S.power)} strict value={r.w} onChange={(w) => change(r.id, { w })} />
                <NumberField label={t(S.hours)} strict max={24} value={r.h} onChange={(h) => change(r.id, { h })} />
                <label className="g-check">
                  <input type="checkbox" checked={r.motor} onChange={(e) => change(r.id, { motor: e.target.checked })} />
                  {t(S.motor)}
                </label>
                <button type="button" className="g-remove" aria-label={t(S.remove, { x: r.name || t(S.custom) })} onClick={() => setRows((all) => all.filter((x) => x.id !== r.id))}>
                  ×
                </button>
              </div>
            ))}
            {rows.length > 0 && <p className="g-help">{t(S.motorHelp)}</p>}
          </Question>

          <Question n={2} title={t(S.q2)}>
            <SunPicker apiUrl={apiUrl} locale={locale} site={site} onPick={pick} />
            <div className="g-fields">
              <NumberField label={t(S.psh)} min={0.5} max={9} {...field("psh")} />
            </div>
            <p className="g-help">
              {t(S.pshHelp)}{" "}
              <a href="https://re.jrc.ec.europa.eu/pvg_tools/" target="_blank" rel="noreferrer">
                PVGIS
              </a>{" "}
              {t(S.or)}{" "}
              <a href="https://globalsolaratlas.info/" target="_blank" rel="noreferrer">
                Global Solar Atlas
              </a>
              .
            </p>
          </Question>

          <Question n={3} title={t(S.q3)}>
            <Choice
              compact
              legend={t(S.battery)}
              value={form.battery}
              onChange={field("battery").onChange}
              options={[
                { value: "lithium", label: t(S.lithium) },
                { value: "lead_acid", label: t(S.lead_acid) },
              ]}
            />
            <div className="g-fields">
              <NumberField label={t(S.autonomy)} help={t(S.autonomyHelp)} min={0.5} max={20} {...field("autonomy")} />
              <NumberField label={t(S.panel)} strict max={2000} {...field("panel")} />
              <NumberField label={t(S.ambient)} min={10} max={60} {...field("ambient")} />
            </div>
          </Question>

          <details className="g-question g-more">
            <summary>{t(S.more)}</summary>
            <p className="g-help">{t(S.moreHelp)}</p>
            <div className="g-fields">
              {SHEET.map((key) => (
                <NumberField key={key} label={t(S[key])} min={key === "beta" ? -1 : key === "tmin" ? -60 : 0} max={key === "tmin" ? 25 : key === "beta" ? 1 : Infinity} {...field(key)} />
              ))}
            </div>
          </details>
        </form>

        <div className={stale ? "g-result stale" : "g-result"} aria-live="polite" aria-busy={stale}>
          {answer.state !== "done" ? (
            <>
              <Status state={answer.state} locale={locale} waiting={t(S.waiting)} invalid={usesSheet ? t(S.badPanel) : undefined} retry={retry} />
              {answer.state === "waiting" && rows.length === 0 && (
                <button type="button" className="g-example" onClick={example}>
                  {t(S.example)}
                </button>
              )}
            </>
          ) : (
            <SolarResult r={answer.data} form={form} rows={rows} site={site} locale={locale} />
          )}
        </div>
      </div>
    </section>
  );
}

function SolarResult({ r, form, rows, site, locale }: { r: Result; form: Form; rows: Row[]; site: Site | null; locale: Locale }) {
  const t = (text: Parameters<typeof say>[0], params?: Record<string, string>) => say(text, locale, params);
  const n = (value: number, digits?: number) => num(value, locale, digits);
  const v = n(r.system_voltage_v);
  return (
    <>
      <p className="g-given">
        <strong>{t(C.given)}</strong> :{" "}
        {[...rows.map((a) => `${a.n} × ${a.name || t(S.custom)} ${a.w} W, ${a.h} h`), ...(site ? [siteName(site, locale)] : []), `${t(S.psh)} : ${form.psh}`, `${form.ambient} °C`].join(" · ")}
      </p>
      <header className="g-result-head">
        <h3>{t(S.use)}</h3>
      </header>
      <p>{t(S.need, { x: n(r.daily_energy_wh.value / 1000) })}</p>
      <dl className="g-facts">
        <Fact
          label={t(S.panels)}
          value={t(S.panelsValue, { n: n(r.panels), w: n(r.installed_w / r.panels) })}
          note={t(S.panelsNote, { x: n(r.installed_w / 1000), y: n(r.array_w.value / 1000) })}
        />
        <Fact
          label={t(S.battery)}
          value={`${n(r.battery_kwh)} kWh`}
          note={t(S.batteryNote, { ah: n(Math.ceil(r.battery_ah.value)), v, d: n(parse(form.autonomy) ?? 0) })}
        />
        <Fact
          label={t(S.inverter)}
          value={`≥ ${n(Math.ceil(r.inverter_va.value))} VA`}
          note={t(S.inverterNote, { v, s: n(Math.ceil(r.surge_va)) })}
        />
        <Fact label={t(S.controller)} value={`≥ ${n(Math.ceil(r.controller_a.value))} A`} note={t(S.controllerNote, { v })} />
        <Fact
          label={t(S.batteryCable)}
          value={r.battery_cable ? `${n(r.battery_cable.section_mm2)} mm²` : "–"}
          note={
            r.battery_cable
              ? t(S.batteryCableNote, { f: n(r.battery_cable.fuse_a ?? 0), l: n(BATTERY_CABLE_M) })
              : t(S.batteryCableNone)
          }
        />
        {r.layout && (
          <>
            <Fact
              label={t(S.layout)}
              value={t(S.layoutValue, { s: n(r.layout.in_series), p: n(r.layout.in_parallel) })}
              note={t(S.layoutNote, { v: n(Math.ceil(r.layout.max_voltage_v)) })}
            />
            <Fact
              label={t(S.pvCable)}
              value={r.layout.cable ? `${n(r.layout.cable.section_mm2)} mm²` : "–"}
              note={r.layout.cable ? t(S.pvCableNote, { d: n(r.layout.cable.drop_percent) }) : t(S.pvCableNone)}
            />
          </>
        )}
      </dl>
      {r.layout && !r.layout.voltage_ok && <p className="g-problem">{t(S.layoutLow)}</p>}
      <List
        title={t(S.advice)}
        items={[...(form.battery === "lead_acid" ? [t(SOLAR_ADVICE.lead, { d: n(r.depth_of_discharge * 100) })] : []), ...SOLAR_ADVICE.both.map((a) => t(a))]}
      />
      <List title={t(S.tips)} items={SOLAR_ASSUMPTIONS.map((a) => t(a))} />
      <Details
        locale={locale}
        sources={site ? [...r.sources, ...site.sources] : r.sources}
        rows={[
          [t(S.panels), r.array_w],
          [t(S.battery), r.battery_ah],
          [t(S.inverter), r.inverter_va],
          [t(S.controller), r.controller_a],
        ]}
      />
      <p className="g-notice">{t(S.notice)}</p>
      <PrintButton locale={locale} />
    </>
  );
}
