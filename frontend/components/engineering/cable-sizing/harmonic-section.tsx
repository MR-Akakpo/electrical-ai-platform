"use client";

// H1.10ZY_V1_VISIBLE_RESULT_SEMANTIC_CONTRACT_LOCK
// Harmonic input section only. Thermal cable results are displayed by the canonical ResultSummary component.

type UnknownRecord = Record<string, unknown>;

type HarmonicSectionProps = {
  formData?: unknown;
  updateFormData?: (field: string, value: unknown) => void;
  onFieldChange?: (field: string, value: unknown) => void;
  onUpdate?: (field: string, value: unknown) => void;
  className?: string;
  [key: string]: unknown;
};

function isRecord(value: unknown): value is UnknownRecord {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function asRecord(value: unknown): UnknownRecord {
  return isRecord(value) ? value : {};
}

function asString(value: unknown): string | null {
  if (typeof value === "string" && value.trim() !== "") {
    return value.trim();
  }
  return null;
}

function getMode(formData: UnknownRecord): string {
  return asString(formData.harmonic_data_mode) ?? asString(formData.harmonicDataMode) ?? "unavailable";
}

export function HarmonicSection(props: HarmonicSectionProps) {
  const formData = asRecord(props.formData);
  const mode = getMode(formData);
  const className = asString(props.className) ?? "";

  const updateValue = (value: string) => {
    const handler = props.updateFormData ?? props.onFieldChange ?? props.onUpdate;
    if (typeof handler === "function") {
      handler("harmonic_data_mode", value);
      handler("harmonicDataMode", value);
    }
  };

  return (
    <section className={`rounded-3xl border border-slate-200 bg-white p-6 shadow-sm ${className}`} data-h110zy-harmonic-section="input-only">
      <div className="text-xs font-bold uppercase tracking-[0.18em] text-fuchsia-700">Power Quality Engineering</div>
      <h2 className="mt-3 text-2xl font-bold text-slate-950">Analyse harmonique</h2>
      <p className="mt-2 text-sm leading-6 text-slate-700">
        Analyse THDi, THDv, surcharge du neutre et déclassement thermique lié aux harmoniques.
        Les résultats thermiques du câble sont affichés uniquement dans la synthèse canonique.
      </p>

      <div className="mt-6">
        <label className="text-sm font-bold text-slate-900" htmlFor="harmonic-data-mode">Données harmoniques</label>
        <select
          id="harmonic-data-mode"
          value={mode}
          onChange={(event) => updateValue(event.target.value)}
          className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-950 shadow-sm outline-none focus:border-blue-500"
        >
          <option value="unavailable">Non disponibles</option>
          <option value="estimated">Estimation prudente</option>
          <option value="measured">Mesures disponibles</option>
        </select>
      </div>

      {mode === "estimated" ? (
        <div className="mt-5 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-950">
          Estimation prudente : le contexte renseigné sert à qualifier le risque sans inventer de THDi/THDv exact.
        </div>
      ) : null}

      {mode === "unavailable" ? (
        <div className="mt-5 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm font-medium text-slate-700">
          Aucune conclusion harmonique détaillée n’est affichée sans mesure fiable.
        </div>
      ) : null}
    </section>
  );
}

export default HarmonicSection;
