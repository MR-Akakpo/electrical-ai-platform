"use client";

import { useState, type FormEvent } from "react";

import { refusal } from "@/i18n/errors";
import type { Locale, Messages } from "@/i18n/messages";
import { fieldLabel } from "@/i18n/tools";

type Check = { key: string; value: string; requirement: string; compliant: boolean };
type Note = { cross_section_mm2: number; compliant: boolean; checks: Check[]; markdown: string };

const METHODS = ["A1", "A2", "B1", "B2", "C", "D1", "D2", "E"];
const SUPPLY = {
  A: "A: supplied directly from a public LV distribution system",
  B: "B: supplied from a private LV supply",
} as const;

type Form = {
  name: string;
  design: string;
  rated: string;
  device: "circuit_breaker" | "fuse";
  method: string;
  material: "copper" | "aluminium";
  insulation: "PVC" | "XLPE";
  loaded: "2" | "3";
  length: string;
  voltage: string;
  system: "three_phase" | "single_phase";
  pf: string;
  supply: keyof typeof SUPPLY;
  use: "lighting" | "other uses";
  upstream: string;
  trip: string;
  pe: string;
  energy: string;
};

const INITIAL: Form = {
  name: "",
  design: "39",
  rated: "40",
  device: "circuit_breaker",
  method: "C",
  material: "copper",
  insulation: "PVC",
  loaded: "3",
  length: "50",
  voltage: "400",
  system: "three_phase",
  pf: "0.85",
  supply: "B",
  use: "other uses",
  upstream: "1",
  trip: "400",
  pe: "6",
  energy: "",
};

function optional(value: string): number | undefined {
  return value.trim() === "" ? undefined : Number(value);
}

export function CircuitNote({ apiUrl, locale, t }: { apiUrl: string; locale: Locale; t: Messages }) {
  const [form, setForm] = useState<Form>(INITIAL);
  const [note, setNote] = useState<Note | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const c = t.circuit;

  function field<K extends keyof Form>(key: K) {
    return {
      value: form[key],
      onChange: (event: { target: { value: string } }) =>
        setForm((previous) => ({ ...previous, [key]: event.target.value as Form[K] })),
    };
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNote(null);
    const body = {
      name: form.name || c.defaultName,
      design_current_a: Number(form.design),
      installation: {
        rated_current_a: Number(form.rated),
        device: form.device,
        method: form.method,
        conductor_material: form.material,
        insulation: form.insulation,
        loaded_conductors: Number(form.loaded),
      },
      length_m: Number(form.length),
      nominal_voltage_v: Number(form.voltage),
      system: form.system,
      power_factor: Number(form.pf),
      installation_type: SUPPLY[form.supply],
      use: form.use,
      upstream_drop_percent: optional(form.upstream) ?? 0,
      trip_current_a: optional(form.trip),
      pe_section_mm2: optional(form.pe),
      let_through_energy_a2s: optional(form.energy),
      language: locale,
    };
    try {
      const response = await fetch(`${apiUrl}/calculations/circuit-note`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const payload = await response.json();
      if (!response.ok) {
        setError(`${c.refused} ${refusal(payload, locale, (path) => fieldLabel(path, locale)) ?? c.invalid}`);
      } else {
        setNote(payload as Note);
      }
    } catch {
      setError(t.apiUnavailable);
    } finally {
      setBusy(false);
    }
  }

  function download() {
    if (!note) return;
    const blob = new Blob([note.markdown], { type: "text/markdown;charset=utf-8" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `${(form.name || c.defaultName).replace(/[^\p{L}\p{N}_-]+/gu, "_")}.md`;
    link.click();
    URL.revokeObjectURL(link.href);
  }

  return (
    <section>
      <h2>{c.title}</h2>
      <p>{c.intro}</p>
      <form className="circuit-form" onSubmit={submit}>
        <label>
          {c.name}
          <input {...field("name")} placeholder={c.defaultName} />
        </label>
        <label>
          {c.design} (A)
          <input type="number" step="any" min="0" required {...field("design")} />
        </label>
        <label>
          {c.rated} (A)
          <input type="number" step="any" min="0" required {...field("rated")} />
        </label>
        <label>
          {c.device}
          <select {...field("device")}>
            <option value="circuit_breaker">{c.breaker}</option>
            <option value="fuse">{c.fuse}</option>
          </select>
        </label>
        <label>
          {c.method}
          <select {...field("method")}>
            {METHODS.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </label>
        <label>
          {c.material}
          <select {...field("material")}>
            <option value="copper">{c.copper}</option>
            <option value="aluminium">{c.aluminium}</option>
          </select>
        </label>
        <label>
          {c.insulation}
          <select {...field("insulation")}>
            <option value="PVC">PVC</option>
            <option value="XLPE">XLPE / EPR</option>
          </select>
        </label>
        <label>
          {c.loaded}
          <select {...field("loaded")}>
            <option value="2">2</option>
            <option value="3">3</option>
          </select>
        </label>
        <label>
          {c.length} (m)
          <input type="number" step="any" min="0" required {...field("length")} />
        </label>
        <label>
          {c.voltage} (V)
          <input type="number" step="any" min="0" required {...field("voltage")} />
        </label>
        <label>
          {c.system}
          <select {...field("system")}>
            <option value="three_phase">{c.threePhase}</option>
            <option value="single_phase">{c.singlePhase}</option>
          </select>
        </label>
        <label>
          cos φ
          <input type="number" step="any" min="0" max="1" required {...field("pf")} />
        </label>
        <label>
          {c.supply}
          <select {...field("supply")}>
            <option value="A">{c.supplyPublic}</option>
            <option value="B">{c.supplyPrivate}</option>
          </select>
        </label>
        <label>
          {c.use}
          <select {...field("use")}>
            <option value="lighting">{c.lighting}</option>
            <option value="other uses">{c.otherUses}</option>
          </select>
        </label>
        <label>
          {c.upstream} (%)
          <input type="number" step="any" min="0" {...field("upstream")} />
        </label>
        <label>
          {c.trip} (A)
          <input type="number" step="any" min="0" {...field("trip")} />
        </label>
        <label>
          {c.pe} (mm²)
          <input type="number" step="any" min="0" {...field("pe")} />
        </label>
        <label>
          {c.energy} (A²s)
          <input type="number" step="any" min="0" {...field("energy")} />
        </label>
        <button type="submit" disabled={busy}>
          {busy ? t.loading : c.compute}
        </button>
      </form>
      {error && <p className="error">{error}</p>}
      {note && (
        <div className="note">
          <p className={note.compliant ? "status status-verified" : "status status-refused"}>
            {note.compliant ? c.compliant : c.notCompliant} · S = {note.cross_section_mm2} mm²
          </p>
          <table>
            <thead>
              <tr>
                <th>{c.check}</th>
                <th>{c.value}</th>
                <th>{c.requirement}</th>
                <th>{c.result}</th>
              </tr>
            </thead>
            <tbody>
              {note.checks.map((check) => (
                <tr key={check.key} className={check.compliant ? "" : "failed"}>
                  <td>{c.checks[check.key] ?? check.key}</td>
                  <td>{check.value}</td>
                  <td>{check.requirement}</td>
                  <td>{check.compliant ? c.ok : c.ko}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <button type="button" onClick={download}>
            {c.download}
          </button>
        </div>
      )}
    </section>
  );
}
