"use client"

import { useMemo, useState } from "react"
import {
  AlertTriangle,
  Calculator,
  CheckCircle2,
  CircuitBoard,
  FileCheck2,
  Gauge,
  Loader2,
  Network,
  RefreshCw,
  ShieldAlert,
  Zap,
} from "lucide-react"

import {
  runShortCircuitEngineeringStudy,
} from "@/services/api/short-circuit-engineering"
import type {
  ShortCircuitEngineeringRequest,
  ShortCircuitEngineeringResponse,
  ShortCircuitSourceType,
  ShortCircuitStudyMode,
} from "@/types/short-circuit-engineering"

type FormState = {
  studyMode: ShortCircuitStudyMode
  sourceType: ShortCircuitSourceType
  voltageV: number
  frequencyHz: number
  transformerPowerKva: number
  transformerImpedancePercent: number
  xrRatio: number
  breakerCapacityKa: number
  faultDurationS: number
  declaredIkMaxKa: number
  declaredIkMinKa: number
  evidenceReference: string
  calculationReference: string
  assumptionsAcknowledged: boolean
}

const initialForm: FormState = {
  studyMode: "transformer_screening",
  sourceType: "transformer",
  voltageV: 400,
  frequencyHz: 50,
  transformerPowerKva: 1000,
  transformerImpedancePercent: 6,
  xrRatio: 10,
  breakerCapacityKa: 36,
  faultDurationS: 0.2,
  declaredIkMaxKa: 25,
  declaredIkMinKa: 3,
  evidenceReference: "NETWORK_STUDY_REV_A_PAGE_18",
  calculationReference: "SHORT_CIRCUIT_WORKSPACE_CASE_001",
  assumptionsAcknowledged: false,
}

const modeOptions: Array<{
  value: ShortCircuitStudyMode
  title: string
  description: string
}> = [
  {
    value: "transformer_screening",
    title: "Screening transformateur",
    description:
      "Réutilise le moteur historique pour établir un Ik max préliminaire.",
  },
  {
    value: "declared_fault_levels",
    title: "Niveaux Ik déclarés",
    description:
      "Accepte Ik max et Ik min uniquement avec une référence de preuve.",
  },
  {
    value: "iec60909",
    title: "Étude IEC 60909",
    description:
      "Mode réservé tant que la méthode complète n’est pas activée.",
  },
]

const statusLabels: Record<string, string> = {
  INPUT_DATA_REQUIRED: "Données d’entrée requises",
  UNSUPPORTED_SOURCE_CONFIGURATION:
    "Configuration de source non supportée",
  MINIMUM_FAULT_CURRENT_REQUIRED:
    "Courant de défaut minimal requis",
  SCREENING_COMPLETE_NON_NORMATIVE:
    "Screening terminé — non normatif",
  DECLARED_EVIDENCE_REQUIRED:
    "Preuve déclarée requise",
  DECLARED_FAULT_LEVELS_ACCEPTED:
    "Niveaux de défaut acceptés",
  IEC60909_METHOD_REQUIRED:
    "Méthode IEC 60909 requise",
}

function statusLabel(status: string) {
  return (
    statusLabels[status] ||
    status.replaceAll("_", " ")
  )
}

function decisionClass(
  result: ShortCircuitEngineeringResponse,
) {
  if (result.decision.is_final) {
    return "border-emerald-200 bg-emerald-50 text-emerald-950"
  }

  if (
    result.decision.status ===
    "IEC60909_METHOD_REQUIRED"
  ) {
    return "border-violet-200 bg-violet-50 text-violet-950"
  }

  return "border-amber-200 bg-amber-50 text-amber-950"
}

function numberOrZero(value: string) {
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : 0
}

function NumericField({
  label,
  value,
  unit,
  min,
  step,
  onChange,
}: {
  label: string
  value: number
  unit: string
  min?: number
  step?: number
  onChange: (value: number) => void
}) {
  return (
    <label className="space-y-2">
      <span className="text-sm font-bold text-slate-700">
        {label}
      </span>
      <div className="relative">
        <input
          type="number"
          value={value}
          min={min}
          step={step}
          onChange={(event) =>
            onChange(numberOrZero(event.target.value))
          }
          className="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 pr-16 text-sm font-semibold text-slate-950 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
        />
        <span className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-xs font-black text-slate-400">
          {unit}
        </span>
      </div>
    </label>
  )
}

function TextField({
  label,
  value,
  placeholder,
  onChange,
}: {
  label: string
  value: string
  placeholder: string
  onChange: (value: string) => void
}) {
  return (
    <label className="space-y-2">
      <span className="text-sm font-bold text-slate-700">
        {label}
      </span>
      <input
        type="text"
        value={value}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
        className="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-950 outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
      />
    </label>
  )
}

function Metric({
  label,
  value,
  unit,
}: {
  label: string
  value: number | null | undefined
  unit: string
}) {
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <p className="text-xs font-black uppercase tracking-[0.18em] text-slate-500">
        {label}
      </p>
      <p className="mt-3 text-2xl font-black text-slate-950">
        {value === null || value === undefined
          ? "—"
          : value.toLocaleString("fr-FR")}
        {value === null || value === undefined
          ? ""
          : ` ${unit}`}
      </p>
    </article>
  )
}

export function ShortCircuitEngineeringWorkspace() {
  const [form, setForm] =
    useState<FormState>(initialForm)
  const [result, setResult] =
    useState<ShortCircuitEngineeringResponse | null>(
      null,
    )
  const [loading, setLoading] = useState(false)
  const [errorMessage, setErrorMessage] =
    useState<string | null>(null)

  const activeMode = useMemo(
    () =>
      modeOptions.find(
        (option) => option.value === form.studyMode,
      ) || modeOptions[0],
    [form.studyMode],
  )

  function update<K extends keyof FormState>(
    field: K,
    value: FormState[K],
  ) {
    setForm((current) => ({
      ...current,
      [field]: value,
    }))
  }

  function switchMode(
    studyMode: ShortCircuitStudyMode,
  ) {
    setForm((current) => ({
      ...current,
      studyMode,
      sourceType:
        studyMode === "transformer_screening"
          ? "transformer"
          : studyMode === "iec60909"
            ? "mixed"
            : "utility",
      assumptionsAcknowledged:
        studyMode !== "transformer_screening",
    }))
    setResult(null)
    setErrorMessage(null)
  }

  function buildPayload():
    ShortCircuitEngineeringRequest {
    const common = {
      study_mode: form.studyMode,
      source_type: form.sourceType,
      current_type: "AC" as const,
      phase_system: "three_phase" as const,
      voltage_v: form.voltageV,
      frequency_hz: form.frequencyHz,
      transformer_power_kva: null,
      transformer_impedance_percent: null,
      xr_ratio: null,
      breaker_capacity_ka: null,
      fault_duration_s: null,
      declared_ik_max_ka: null,
      declared_ik_min_ka: null,
      evidence_reference: null,
      calculation_reference:
        form.calculationReference.trim() || null,
      assumptions_acknowledged:
        form.assumptionsAcknowledged,
    }

    if (
      form.studyMode === "transformer_screening"
    ) {
      return {
        ...common,
        source_type: "transformer",
        transformer_power_kva:
          form.transformerPowerKva,
        transformer_impedance_percent:
          form.transformerImpedancePercent,
        xr_ratio: form.xrRatio,
        breaker_capacity_ka:
          form.breakerCapacityKa,
        fault_duration_s: form.faultDurationS,
      }
    }

    if (
      form.studyMode === "declared_fault_levels"
    ) {
      return {
        ...common,
        xr_ratio: form.xrRatio,
        breaker_capacity_ka:
          form.breakerCapacityKa,
        fault_duration_s: form.faultDurationS,
        declared_ik_max_ka:
          form.declaredIkMaxKa,
        declared_ik_min_ka:
          form.declaredIkMinKa,
        evidence_reference:
          form.evidenceReference.trim() || null,
      }
    }

    return common
  }

  async function runStudy() {
    setLoading(true)
    setErrorMessage(null)

    try {
      const response =
        await runShortCircuitEngineeringStudy(
          buildPayload(),
        )
      setResult(response)
    } catch (error) {
      setResult(null)
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Erreur Short-Circuit Engineering",
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-gradient-to-br from-slate-950 via-blue-950 to-slate-900 px-6 py-8 text-white lg:px-8">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <div className="flex items-center gap-2 text-xs font-black uppercase tracking-[0.22em] text-blue-200">
                <CircuitBoard className="h-4 w-4" />
                Bloc 5 · Short-Circuit Engineering
              </div>
              <h1 className="mt-3 text-3xl font-black tracking-tight lg:text-4xl">
                Étude des courants de court-circuit
              </h1>
              <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-300">
                Screening transformateur, niveaux Ik
                déclarés et préparation contrôlée du
                futur moteur IEC 60909.
              </p>
            </div>

            <div className="rounded-2xl border border-white/15 bg-white/10 px-4 py-3 text-sm backdrop-blur">
              <p className="font-black">
                BLOCK5_SHORT_CIRCUIT_CONTRACT_V1
              </p>
              <p className="mt-1 text-xs text-slate-300">
                Endpoint canonique :
                /engineering/short-circuit/study
              </p>
            </div>
          </div>
        </div>

        <div className="grid gap-3 p-5 md:grid-cols-3 lg:p-6">
          {modeOptions.map((option) => {
            const active =
              option.value === form.studyMode

            return (
              <button
                key={option.value}
                type="button"
                onClick={() => switchMode(option.value)}
                className={`rounded-2xl border p-4 text-left transition ${
                  active
                    ? "border-blue-500 bg-blue-50 shadow-sm"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <p className="text-sm font-black text-slate-950">
                  {option.title}
                </p>
                <p className="mt-2 text-xs leading-5 text-slate-600">
                  {option.description}
                </p>
              </button>
            )
          })}
        </div>
      </section>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.05fr)_minmax(380px,0.95fr)]">
        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-sm font-black text-slate-950">
                <Calculator className="h-5 w-5 text-blue-600" />
                Données de l’étude
              </div>
              <p className="mt-2 text-sm leading-6 text-slate-600">
                {activeMode.description}
              </p>
            </div>

            <button
              type="button"
              onClick={() => {
                setForm(initialForm)
                setResult(null)
                setErrorMessage(null)
              }}
              className="inline-flex h-10 items-center gap-2 rounded-xl border border-slate-200 px-3 text-xs font-black text-slate-700 transition hover:bg-slate-50"
            >
              <RefreshCw className="h-4 w-4" />
              Réinitialiser
            </button>
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <NumericField
              label="Tension composée"
              value={form.voltageV}
              unit="V"
              min={1}
              step={1}
              onChange={(value) =>
                update("voltageV", value)
              }
            />
            <NumericField
              label="Fréquence"
              value={form.frequencyHz}
              unit="Hz"
              min={1}
              step={1}
              onChange={(value) =>
                update("frequencyHz", value)
              }
            />

            {form.studyMode ===
              "transformer_screening" && (
              <>
                <NumericField
                  label="Puissance transformateur"
                  value={form.transformerPowerKva}
                  unit="kVA"
                  min={1}
                  step={1}
                  onChange={(value) =>
                    update(
                      "transformerPowerKva",
                      value,
                    )
                  }
                />
                <NumericField
                  label="Impédance transformateur"
                  value={
                    form.transformerImpedancePercent
                  }
                  unit="%"
                  min={0.1}
                  step={0.1}
                  onChange={(value) =>
                    update(
                      "transformerImpedancePercent",
                      value,
                    )
                  }
                />
                <NumericField
                  label="Rapport X/R"
                  value={form.xrRatio}
                  unit=""
                  min={0.1}
                  step={0.1}
                  onChange={(value) =>
                    update("xrRatio", value)
                  }
                />
                <NumericField
                  label="Pouvoir de coupure"
                  value={form.breakerCapacityKa}
                  unit="kA"
                  min={0.1}
                  step={0.1}
                  onChange={(value) =>
                    update(
                      "breakerCapacityKa",
                      value,
                    )
                  }
                />
                <NumericField
                  label="Durée du défaut"
                  value={form.faultDurationS}
                  unit="s"
                  min={0.01}
                  step={0.01}
                  onChange={(value) =>
                    update("faultDurationS", value)
                  }
                />
                <TextField
                  label="Référence de calcul"
                  value={form.calculationReference}
                  placeholder="Ex. CASE_TRANSFO_001"
                  onChange={(value) =>
                    update(
                      "calculationReference",
                      value,
                    )
                  }
                />
              </>
            )}

            {form.studyMode ===
              "declared_fault_levels" && (
              <>
                <NumericField
                  label="Ik max déclaré"
                  value={form.declaredIkMaxKa}
                  unit="kA"
                  min={0.01}
                  step={0.01}
                  onChange={(value) =>
                    update("declaredIkMaxKa", value)
                  }
                />
                <NumericField
                  label="Ik min déclaré"
                  value={form.declaredIkMinKa}
                  unit="kA"
                  min={0.01}
                  step={0.01}
                  onChange={(value) =>
                    update("declaredIkMinKa", value)
                  }
                />
                <NumericField
                  label="Rapport X/R"
                  value={form.xrRatio}
                  unit=""
                  min={0.1}
                  step={0.1}
                  onChange={(value) =>
                    update("xrRatio", value)
                  }
                />
                <NumericField
                  label="Pouvoir de coupure"
                  value={form.breakerCapacityKa}
                  unit="kA"
                  min={0.1}
                  step={0.1}
                  onChange={(value) =>
                    update(
                      "breakerCapacityKa",
                      value,
                    )
                  }
                />
                <NumericField
                  label="Durée du défaut"
                  value={form.faultDurationS}
                  unit="s"
                  min={0.01}
                  step={0.01}
                  onChange={(value) =>
                    update("faultDurationS", value)
                  }
                />
                <TextField
                  label="Référence de preuve"
                  value={form.evidenceReference}
                  placeholder="Ex. NETWORK_STUDY_REV_A_PAGE_18"
                  onChange={(value) =>
                    update(
                      "evidenceReference",
                      value,
                    )
                  }
                />
              </>
            )}
          </div>

          {form.studyMode === "iec60909" && (
            <div className="mt-6 rounded-2xl border border-violet-200 bg-violet-50 p-5">
              <div className="flex items-start gap-3">
                <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-violet-700" />
                <div>
                  <p className="font-black text-violet-950">
                    Moteur IEC 60909 réservé
                  </p>
                  <p className="mt-2 text-sm leading-6 text-violet-900">
                    Aucun résultat normatif n’est revendiqué.
                    L’analyse retourne explicitement les
                    catégories de données et la méthode à
                    implémenter avant activation.
                  </p>
                </div>
              </div>
            </div>
          )}

          <label className="mt-6 flex items-start gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4">
            <input
              type="checkbox"
              checked={form.assumptionsAcknowledged}
              onChange={(event) =>
                update(
                  "assumptionsAcknowledged",
                  event.target.checked,
                )
              }
              className="mt-0.5 h-5 w-5 rounded border-slate-300 text-blue-600"
            />
            <span>
              <span className="block text-sm font-black text-slate-900">
                Hypothèses et provenance vérifiées
              </span>
              <span className="mt-1 block text-xs leading-5 text-slate-600">
                Obligatoire pour les niveaux déclarés et
                les futures études normatives.
              </span>
            </span>
          </label>

          {errorMessage && (
            <div className="mt-5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm font-semibold text-rose-900">
              {errorMessage}
            </div>
          )}

          <button
            type="button"
            onClick={runStudy}
            disabled={loading}
            className="mt-6 inline-flex h-12 w-full items-center justify-center gap-2 rounded-2xl bg-slate-950 px-5 text-sm font-black text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <Loader2 className="h-5 w-5 animate-spin" />
            ) : (
              <Zap className="h-5 w-5" />
            )}
            {loading
              ? "Calcul en cours"
              : "Lancer l’étude"}
          </button>
        </section>

        <section className="space-y-6">
          {!result ? (
            <div className="rounded-3xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center">
              <Network className="mx-auto h-10 w-10 text-slate-400" />
              <p className="mt-4 text-base font-black text-slate-900">
                Aucun résultat disponible
              </p>
              <p className="mt-2 text-sm leading-6 text-slate-600">
                Sélectionne un mode, complète les données
                puis lance l’étude canonique.
              </p>
            </div>
          ) : (
            <>
              <article
                className={`rounded-3xl border p-6 shadow-sm ${decisionClass(
                  result,
                )}`}
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="text-xs font-black uppercase tracking-[0.18em] opacity-70">
                      Décision d’ingénierie
                    </p>
                    <h2 className="mt-3 text-xl font-black">
                      {statusLabel(
                        result.decision.status,
                      )}
                    </h2>
                    <p className="mt-3 text-sm leading-6">
                      {result.decision.reason}
                    </p>
                  </div>

                  {result.decision.is_final ? (
                    <CheckCircle2 className="h-7 w-7 shrink-0" />
                  ) : (
                    <AlertTriangle className="h-7 w-7 shrink-0" />
                  )}
                </div>

                <div className="mt-5 grid gap-3 sm:grid-cols-2">
                  <div className="rounded-2xl bg-white/70 p-4">
                    <p className="text-xs font-black uppercase tracking-wide opacity-60">
                      Niveau de preuve
                    </p>
                    <p className="mt-2 font-black">
                      {result.decision.claim_level}
                    </p>
                  </div>
                  <div className="rounded-2xl bg-white/70 p-4">
                    <p className="text-xs font-black uppercase tracking-wide opacity-60">
                      Revendication normative
                    </p>
                    <p className="mt-2 font-black">
                      {result.normative_claim
                        ? "Oui"
                        : "Non"}
                    </p>
                  </div>
                </div>
              </article>

              <div className="grid gap-4 sm:grid-cols-2">
                <Metric
                  label="Ik max"
                  value={result.results.ik_max_ka}
                  unit="kA"
                />
                <Metric
                  label="Ik min"
                  value={result.results.ik_min_ka}
                  unit="kA"
                />
                <Metric
                  label="Courant de crête"
                  value={
                    result.results.peak_current_ka
                  }
                  unit="kA"
                />
                <Metric
                  label="Contrainte thermique"
                  value={
                    result.results
                      .thermal_stress_ka2s
                  }
                  unit="kA²s"
                />
              </div>

              <article className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center gap-2">
                  <Gauge className="h-5 w-5 text-blue-600" />
                  <h3 className="font-black text-slate-950">
                    Méthode et traçabilité
                  </h3>
                </div>

                <dl className="mt-5 grid gap-4 text-sm sm:grid-cols-2">
                  <div>
                    <dt className="text-slate-500">
                      Code méthode
                    </dt>
                    <dd className="mt-1 font-black text-slate-950">
                      {String(
                        result.method.code || "—",
                      )}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">
                      Statut méthode
                    </dt>
                    <dd className="mt-1 font-black text-slate-950">
                      {String(
                        result.method.status || "—",
                      )}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">
                      Référence calcul
                    </dt>
                    <dd className="mt-1 break-words font-black text-slate-950">
                      {String(
                        result.traceability
                          .calculation_reference || "—",
                      )}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">
                      Référence preuve
                    </dt>
                    <dd className="mt-1 break-words font-black text-slate-950">
                      {String(
                        result.traceability
                          .evidence_reference || "—",
                      )}
                    </dd>
                  </div>
                </dl>
              </article>

              {(result.missing_fields.length > 0 ||
                result.warnings.length > 0) && (
                <article className="rounded-3xl border border-amber-200 bg-amber-50 p-6">
                  <div className="flex items-center gap-2 text-amber-950">
                    <FileCheck2 className="h-5 w-5" />
                    <h3 className="font-black">
                      Éléments à contrôler
                    </h3>
                  </div>

                  {result.missing_fields.length > 0 && (
                    <p className="mt-4 text-sm leading-6 text-amber-900">
                      Données manquantes :{" "}
                      {result.missing_fields.join(", ")}
                    </p>
                  )}

                  {result.warnings.length > 0 && (
                    <ul className="mt-4 space-y-2 text-sm leading-6 text-amber-900">
                      {result.warnings.map((warning) => (
                        <li key={warning}>
                          • {warning}
                        </li>
                      ))}
                    </ul>
                  )}
                </article>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  )
}
