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
  SelectField,
  Status,
  localised,
  num,
  parse,
  useAnswer,
  type Source,
  type Traced,
} from "@/components/guided-ui";
import { ADVICE, ASSUMPTIONS, C, FAILED_CHECKS, KNOWN, NEEDS, PLACES, REASONS, RECEIVERS, UNCHECKED, UNITS, say } from "@/i18n/guided";
import type { Locale } from "@/i18n/messages";

type Message = { key: string; params: Record<string, string>; sources: Source[] };
type Option = { section_mm2: number; capacity_a: number; drop_percent: number; losses_w: number; max_length_m: number; compliant: boolean };
type Result = {
  compliant: boolean;
  current: Traced;
  device_kind: "mcb" | "adjustable";
  rating_a: number;
  curve: string | null;
  section_mm2: number;
  pe_mm2: number;
  method: string;
  capacity: Traced;
  drop: Traced;
  drop_total_percent: number;
  drop_limit: Traced;
  max_length_m: number;
  options: Option[];
  checks: { key: string; value: number; limit: number; compliant: boolean }[];
  assumptions: Message[];
  reasons: Message[];
  advice: Message[];
  unchecked: string[];
  sources: Source[];
};
type Reply = { needs: Message | null; result: Result | null };

const INITIAL = {
  receiver: "other",
  known: "active",
  value: "",
  unit: "kW",
  phases: "1",
  voltage: "230",
  length: "",
  place: "unknown",
  pf: "",
  eta: "",
  ambient: "30",
  together: "1",
  material: "copper",
  insulation: "PVC",
  supply: "public",
  earthing: "unknown",
  upstream: "",
  dwelling: false,
};
type Form = typeof INITIAL;

function request(f: Form): object | null {
  const value = parse(f.value);
  const length = parse(f.length);
  const voltage = parse(f.voltage);
  const pf = parse(f.pf);
  const eta = parse(f.eta);
  const upstream = parse(f.upstream) ?? 0;
  if (!value || !length || !voltage || !(value > 0 && length > 0 && voltage > 0)) return null;
  if ((pf !== null && !(pf > 0 && pf <= 1)) || (eta !== null && !(eta > 0 && eta <= 100)) || !(upstream >= 0 && upstream < 100)) return null;
  return {
    known: f.known,
    value: value * UNITS[f.unit].factor,
    phases: Number(f.phases),
    voltage_v: voltage,
    length_m: length,
    receiver: f.receiver,
    power_factor: pf,
    efficiency: eta === null ? null : eta / 100,
    place: f.place,
    circuits_together: Number(f.together),
    ambient_temperature_c: Number(f.ambient),
    conductor_material: f.material,
    insulation: f.insulation,
    supply: f.supply,
    earthing: f.earthing,
    upstream_drop_percent: upstream,
    dwelling: f.dwelling,
  };
}

/** "3G2,5", or "3 × 50 + PE 25" when the protective conductor is smaller. */
function cableName(live: number, section: number, pe: number, locale: Locale): string {
  const s = num(section, locale);
  return pe === section ? `${live + 1}G${s}` : `${live} × ${s} + PE ${num(pe, locale)}`;
}

export function GuidedCircuit({ apiUrl, locale }: { apiUrl: string; locale: Locale }) {
  const [form, setForm] = useState<Form>(INITIAL);
  const { answer, stale, retry } = useAnswer<Reply>(`${apiUrl}/guided/circuit`, request(form));
  const t = (text: Parameters<typeof say>[0], params?: Record<string, string>) => say(text, locale, params);
  const set = (change: Partial<Form>) => setForm((f) => ({ ...f, ...change }));
  const text = (key: "value" | "length" | "voltage" | "pf" | "eta" | "upstream") => ({
    value: form[key],
    onChange: (v: string) => set({ [key]: v }),
  });
  const select = (key: "ambient" | "together" | "material" | "insulation" | "supply" | "earthing") => ({
    value: form[key],
    onChange: (v: string) => set({ [key]: v }),
  });
  const known = KNOWN[form.known];
  const askEfficiency = form.known === "useful" && (form.receiver !== "motor" || form.phases === "1");
  const efficiency = <NumberField label={t(C.eta)} help={t(C.etaHelp)} max={100} strict {...text("eta")} />;

  return (
    <section className="guided" data-view="circuit" aria-labelledby="circuit-title">
      <h2 id="circuit-title">{t(C.title)}</h2>
      <p className="g-lead">{t(C.lead)}</p>
      <div className="g-layout">
        <form className="g-form" onSubmit={(e) => e.preventDefault()}>
          <Question n={1} title={t(C.q1)}>
            <Choice
              legend={t(C.q1)}
              value={form.receiver}
              onChange={(receiver) => set({ receiver })}
              options={Object.entries(RECEIVERS).map(([value, label]) => ({ value, label: t(label) }))}
            />
          </Question>

          <Question n={2} title={t(C.q2)} help={t(C.q2help)}>
            <Choice
              legend={t(C.q2)}
              value={form.known}
              onChange={(k) => set({ known: k, unit: KNOWN[k].units[0] })}
              options={Object.entries(KNOWN).map(([value, k]) => ({ value, label: t(k.name) }))}
            />
            <p className="g-help">{t(known.help)}</p>
            <div className="g-fields">
              <NumberField label={t(C.value)} strict {...text("value")} />
              <SelectField
                label={t(C.unit)}
                value={form.unit}
                onChange={(unit) => set({ unit })}
                options={known.units.map((u) => [u, UNITS[u].label ? t(UNITS[u].label) : u])}
              />
              {askEfficiency && efficiency}
            </div>
            <Choice
              compact
              legend={t(C.supply)}
              value={form.phases}
              onChange={(phases) => set({ phases, voltage: phases === "3" ? "400" : "230" })}
              options={[
                { value: "1", label: `${t(C.single)} (230 V)` },
                { value: "3", label: `${t(C.three)} (400 V)` },
              ]}
            />
            <p className="g-help">{t(C.supplyHelp)}</p>
          </Question>

          <Question n={3} title={t(C.q3)}>
            <div className="g-fields">
              <NumberField label={t(C.length)} max={10000} strict {...text("length")} />
            </div>
            <Choice
              legend={t(C.place)}
              value={form.place}
              onChange={(place) => set({ place })}
              options={Object.entries(PLACES).map(([value, p]) => ({ value, label: t(p.name), help: t(p.help) }))}
            />
          </Question>

          <details className="g-question g-more">
            <summary>{t(C.more)}</summary>
            <div className="g-fields">
              <NumberField label={t(C.pf)} help={t(C.pfHelp)} max={1} strict {...text("pf")} />
              {!askEfficiency && form.known === "useful" && efficiency}
              <NumberField label={t(C.voltage)} max={1000} strict {...text("voltage")} />
              <SelectField
                label={t(C.ambient)}
                {...select("ambient")}
                options={[20, 25, 30, 35, 40, 45, 50, 55, 60].map((d) => [String(d), `${d} °C`])}
              />
              <SelectField label={t(C.together)} {...select("together")} options={[1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => [String(n), String(n)])} />
              <SelectField label={t(C.material)} {...select("material")} options={[["copper", t(C.copper)], ["aluminium", t(C.aluminium)]]} />
              <SelectField label={t(C.insulation)} {...select("insulation")} options={[["PVC", t(C.pvc)], ["XLPE", t(C.xlpe)]]} />
              <SelectField label={t(C.origin)} {...select("supply")} options={[["public", t(C.public)], ["private", t(C.private)]]} />
              <SelectField label={t(C.earthing)} {...select("earthing")} options={[["unknown", t(C.unknown)], ["TT", t(C.tt)], ["TN", t(C.tn)]]} />
              <NumberField label={t(C.upstream)} max={99} placeholder="0" {...text("upstream")} />
            </div>
            <label className="g-check">
              <input type="checkbox" checked={form.dwelling} onChange={(e) => set({ dwelling: e.target.checked })} />
              {t(C.dwelling)}
            </label>
          </details>
        </form>

        <div className={stale ? "g-result stale" : "g-result"} aria-live="polite" aria-busy={stale}>
          {answer.state !== "done" ? (
            <Status state={answer.state} locale={locale} waiting={t(C.waiting)} retry={retry} />
          ) : answer.data.needs ? (
            <p className="g-problem">{t(NEEDS[answer.data.needs.key], localised(answer.data.needs.params, locale))}</p>
          ) : (
            answer.data.result && <CircuitResult r={answer.data.result} form={form} locale={locale} />
          )}
        </div>
      </div>
    </section>
  );
}

function CircuitResult({ r, form, locale }: { r: Result; form: Form; locale: Locale }) {
  const t = (text: Parameters<typeof say>[0], params?: Record<string, string>) => say(text, locale, params);
  const n = (value: number, digits?: number) => num(value, locale, digits);
  const messages = (list: Message[], texts: typeof ADVICE) => list.map((m) => t(texts[m.key], localised(m.params, locale)));
  const three = form.phases === "3";
  const metal = t(form.material === "copper" ? C.copper : C.aluminium).toLowerCase();
  const main = cableName(three ? 4 : 2, r.section_mm2, r.pe_mm2, locale);
  const failed = r.checks.filter((c) => !c.compliant);
  const advice = messages(r.advice, ADVICE);
  const unit = UNITS[form.unit].label;
  const given = [
    t(RECEIVERS[form.receiver]),
    `${t(KNOWN[form.known].name)} : ${form.value} ${unit ? t(unit) : form.unit}`,
    `${t(three ? C.three : C.single)}, ${form.voltage} V`,
    `${form.length} m, ${t(PLACES[form.place].name).toLowerCase()}`,
    `${form.ambient} °C`,
    `${t(C.together)} : ${form.together}`,
    form.insulation,
    ...(form.pf ? [`cos φ ${form.pf}`] : []),
    ...(form.eta ? [`η ${form.eta} %`] : []),
    ...(form.dwelling ? ["NF C 15-100"] : []),
  ];

  return (
    <>
      <p className="g-given">
        <strong>{t(C.given)}</strong> : {given.join(" · ")}
      </p>
      <header className="g-result-head">
        <h3>{t(C.use)}</h3>
        <span className={r.compliant ? "badge badge-ok" : "badge badge-ko"}>{t(r.compliant ? C.ok : C.ko)}</span>
      </header>
      {failed.map((c) => (
        <p key={c.key} className="g-problem">
          {t(FAILED_CHECKS[c.key], { value: n(c.value), limit: n(c.limit) })}
        </p>
      ))}
      <dl className="g-facts">
        <Fact
          label={t(C.cable)}
          value={`${main} mm²`}
          note={three ? `${metal} ; ${t(C.noNeutral, { x: cableName(3, r.section_mm2, r.pe_mm2, locale) })}` : metal}
        />
        <Fact
          label={t(C.breaker)}
          value={`${n(r.rating_a)} A`}
          note={r.curve ? t(C.curve, { c: r.curve }) : t(C.adjustable, { a: n(r.rating_a) })}
        />
        <Fact label={t(C.drop)} value={`${n(r.drop_total_percent)} %`} note={t(C.dropLimit, { x: n(r.drop_limit.value) })} />
        <Fact label={t(C.maxLength)} value={`${n(Math.floor(r.max_length_m))} m`} note={t(C.yours, { x: n(parse(form.length) ?? 0) })} />
      </dl>
      <p>{t(C.sentence, { i: n(r.current.value), iz: n(r.capacity.value), in: n(r.rating_a) })}</p>

      <List title={t(C.advice)} items={advice} />
      <List title={t(C.why)} items={r.reasons.length ? messages(r.reasons, REASONS) : [t(REASONS.smallest)]} />

      <section className="g-compare">
        <h4>{t(C.compare)}</h4>
        <table>
          <thead>
            <tr>
              <th scope="col">mm²</th>
              <th scope="col">{t(C.carries)}</th>
              <th scope="col">{t(C.drop)}</th>
              <th scope="col">{t(C.losses)}</th>
            </tr>
          </thead>
          <tbody>
            {r.options.map((o) => (
              <tr key={o.section_mm2} className={o.section_mm2 === r.section_mm2 ? "on" : ""}>
                <th scope="row">
                  {n(o.section_mm2)}
                  <small>{t(o.section_mm2 === r.section_mm2 ? C.chosen : o.section_mm2 < r.section_mm2 ? C.smaller : C.larger)}</small>
                </th>
                <td>{n(o.capacity_a)} A</td>
                <td>{n(o.drop_percent)} %</td>
                <td>{n(o.losses_w)} W</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <List title={t(C.assumptions)} items={messages(r.assumptions, ASSUMPTIONS)} />
      <List tone="quiet" title={t(C.unchecked)} items={r.unchecked.map((key) => t(UNCHECKED[key]))} />
      <Details
        locale={locale}
        sources={r.sources}
        rows={[
          [t(C.current), r.current],
          [`${t(C.capacity)} (${t(C.method).toLowerCase()} ${r.method})`, r.capacity],
          [t(C.drop), r.drop],
        ]}
      />
      <p className="g-notice">{t(C.notice)}</p>
      <PrintButton locale={locale} />
    </>
  );
}
