"use client"

import Image from "next/image"
import { useMemo, useState } from "react"

import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"
import type {
  CableSizingFormData,
  CableSizingResult,
  FunctionalAssessment,
  Language,
  ProtectionEngineeringQualification,
  ProtectionQualificationCategory,
  SetCableSizingFormData,
} from "@/types/cable-sizing-ui"

type Props = {
  formData: CableSizingFormData
  setFormData: SetCableSizingFormData
  language: Language
  results: CableSizingResult | null
}

type InputIssue = {
  code: string
  severity: "CRITICAL" | "WARNING"
  label: string
}

const STATUS_LABELS: Record<string, string> = {
  VERIFIED: "Qualification dÃ©montrÃ©e",
  NON_COMPLIANT: "Non-conformitÃ© dÃ©tectÃ©e",
  INSUFFICIENT_DATA: "ComplÃ©ments Ã  renseigner",
  MANUFACTURER_DATA_REQUIRED: "Preuves constructeur requises",
  ENGINEERING_REVIEW_REQUIRED: "Revue dâ€™ingÃ©nierie requise",
  NOT_VERIFIED: "Qualification non dÃ©montrÃ©e",
  OUT_OF_SCOPE: "Hors domaine de validation",
  NOT_APPLICABLE: "Non applicable",
  NOT_ASSESSED: "Non Ã©valuÃ©",
  REFERENCE_FAULT_PROOF_AVAILABLE: "Preuve de coupure disponible",
  MANUFACTURER_TABLE_REQUIRED: "Table constructeur requise",
  MANUFACTURER_TABLE_AND_TCC_REQUIRED: "Tables et courbes constructeur requises",
  RCD_REQUIRED_OR_EQUIVALENT_FAULT_PROTECTION: "Protection diffÃ©rentielle requise",
  INSULATION_MONITORING_AND_SECOND_FAULT_STUDY_REQUIRED:
    "Surveillance dâ€™isolement et Ã©tude du second dÃ©faut requises",
  DC_GROUND_FAULT_STUDY_REQUIRED: "Ã‰tude du dÃ©faut Ã  la terre DC requise",
  DEDICATED_DC_EARTH_FAULT_PROTECTION_REQUIRED: "Protection de terre DC dÃ©diÃ©e requise",
  APPLICATION_GUIDANCE_ONLY: "Orientation selon lâ€™application",
  HIGH_TRIPLEN_HARMONIC_REVIEW_REQUIRED: "Ã‰tude renforcÃ©e du neutre requise",
  HARMONIC_NEUTRAL_REVIEW_REQUIRED: "Ã‰tude harmonique du neutre requise",
  NO_SPECIAL_NEUTRAL_ALERT_FROM_THDI: "Alerte neutre non dÃ©tectÃ©e",
  NO_NEUTRAL_DECLARED: "Neutre dÃ©clarÃ© absent",
  SOURCE_ENVELOPE_REQUIRED: "Enveloppe de dÃ©faut de la source requise",
  MULTIPLE_SOURCE_CONTRIBUTION_STUDY_REQUIRED: "Ã‰tude des contributions multiples requise",
  STANDARD_SOURCE_MODEL: "ModÃ¨le de source standard",
  DC_APPLICATION_DATA_AVAILABLE: "DonnÃ©es DC disponibles",
  MANUFACTURER_COORDINATION_TABLE_REQUIRED: "Table de coordination moteur requise",
  PRELIMINARY_CONSTRAINTS_ONLY: "Contraintes prÃ©liminaires uniquement",
  VERIFIED_FROM_DECLARED_MANUFACTURER_EVIDENCE:
    "VÃ©rifiÃ© Ã  partir des preuves constructeur dÃ©clarÃ©es",
}

const FIELD_LABELS: Record<string, string> = {
  fault_current_min_ka: "Icc min calculÃ©e en bout de circuit",
  fault_current_max_ka: "Icc maximal au point dâ€™installation",
  design_fault_duration_s: "durÃ©e de dÃ©faut de calcul",
  selected_protection_rated_current_a: "calibre de la protection",
  manufacturer_product_reference: "rÃ©fÃ©rence exacte de lâ€™appareil aval",
  trip_unit_settings_complete: "rÃ©glages complets du dÃ©clencheur",
  trip_curve_evidence_reference: "courbe temps-courant constructeur",
  upstream_protection_reference: "rÃ©fÃ©rence exacte de la protection amont",
  upstream_protection_settings_complete: "rÃ©glages complets de la protection amont",
  motor_coordination_evidence_reference: "table de coordination moteur",
  earth_electrode_resistance_ohm: "rÃ©sistance de prise de terre RA",
}

const QUALIFICATION_TONES: Record<string, string> = {
  VERIFIED: "border-emerald-200 bg-emerald-50 text-emerald-950",
  NON_COMPLIANT: "border-red-200 bg-red-50 text-red-950",
  INSUFFICIENT_DATA: "border-orange-200 bg-orange-50 text-orange-950",
  MANUFACTURER_DATA_REQUIRED: "border-amber-200 bg-amber-50 text-amber-950",
  ENGINEERING_REVIEW_REQUIRED: "border-violet-200 bg-violet-50 text-violet-950",
  NOT_VERIFIED: "border-slate-300 bg-slate-100 text-slate-950",
  OUT_OF_SCOPE: "border-orange-300 bg-orange-50 text-orange-950",
}

const BADGE_TONES: Record<string, string> = {
  VERIFIED: "bg-emerald-700 text-white",
  NON_COMPLIANT: "bg-red-700 text-white",
  INSUFFICIENT_DATA: "bg-orange-700 text-white",
  MANUFACTURER_DATA_REQUIRED: "bg-amber-700 text-white",
  ENGINEERING_REVIEW_REQUIRED: "bg-violet-700 text-white",
  NOT_VERIFIED: "bg-slate-700 text-white",
  OUT_OF_SCOPE: "bg-orange-800 text-white",
}

function humanStatus(value: unknown) {
  const code = String(value || "NOT_ASSESSED").toUpperCase()
  return STATUS_LABELS[code] || code.replaceAll("_", " ")
}

function fieldLabel(value: string) {
  return FIELD_LABELS[value] || value.replaceAll("_", " ")
}

function boolLabel(value: unknown) {
  if (value === true) return "OK"
  if (value === false) return "NON"
  return "Ã€ confirmer"
}

function AssessmentCard({
  title,
  assessment,
}: {
  title: string
  assessment?: FunctionalAssessment
}) {
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-4">
      <div className="text-[11px] font-black uppercase tracking-[0.14em] text-slate-500">
        {title}
      </div>
      <div className="mt-2 text-sm font-black text-slate-950">
        {humanStatus(assessment?.status)}
      </div>
      {assessment?.strategy && (
        <p className="mt-2 text-xs leading-5 text-slate-600">
          {assessment.strategy}
        </p>
      )}
      {assessment?.missing_data && assessment.missing_data.length > 0 && (
        <p className="mt-2 text-xs leading-5 text-amber-800">
          Ã€ complÃ©ter : {assessment.missing_data.map(fieldLabel).join(", ")}
        </p>
      )}
    </article>
  )
}

function QualificationCategoryCard({
  category,
}: {
  category: ProtectionQualificationCategory
}) {
  const tone =
    category.status === "VERIFIED"
      ? "border-emerald-200 bg-emerald-50"
      : category.status === "NON_COMPLIANT"
        ? "border-red-200 bg-red-50"
        : category.status === "NOT_APPLICABLE"
          ? "border-slate-200 bg-slate-50"
          : "border-amber-200 bg-amber-50"

  return (
    <article className={`rounded-2xl border p-4 ${tone}`}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-[11px] font-black uppercase tracking-[0.14em] text-slate-500">
            {category.group}
          </div>
          <h4 className="mt-1 text-sm font-black text-slate-950">
            {category.title}
          </h4>
        </div>
        <span className="rounded-full bg-white/80 px-2.5 py-1 text-[10px] font-black text-slate-700">
          {humanStatus(category.status)}
        </span>
      </div>
      <p className="mt-3 text-xs leading-5 text-slate-700">
        {category.message}
      </p>
      {category.missing_data.length > 0 && (
        <p className="mt-2 text-xs leading-5 text-amber-900">
          DonnÃ©es : {category.missing_data.map(fieldLabel).join(", ")}
        </p>
      )}
      {category.failed_checks.length > 0 && (
        <p className="mt-2 text-xs leading-5 text-red-900">
          ContrÃ´les en Ã©chec : {category.failed_checks.join(", ")}
        </p>
      )}
    </article>
  )
}

function buildPreflightIssues(
  formData: CableSizingFormData,
  isMotor: boolean,
  isDC: boolean,
  isTT: boolean,
): InputIssue[] {
  const issues: InputIssue[] = []
  const isAutomaticIcc = formData.icc_source_mode === "auto"
  const iccMax = Number(formData.fault_current_ka || 0)
  const iccMin =
    formData.fault_current_min_ka == null
      ? null
      : Number(formData.fault_current_min_ka)

  if (isAutomaticIcc) {
    if (isDC) {
      issues.push({
        code: "AUTOMATIC_ICC_DC_NOT_AVAILABLE",
        severity: "CRITICAL",
        label: "Le calcul automatique nâ€™est pas disponible en courant continu pour cette configuration.",
      })
    }

    if (formData.source_type !== "transformer") {
      issues.push({
        code: "AUTOMATIC_ICC_TRANSFORMER_SOURCE_REQUIRED",
        severity: "CRITICAL",
        label: "Source Ã©lectrique Ã  renseigner pour estimer automatiquement lâ€™Icc minimale.",
      })
    }

    if (!(Number(formData.transformer_kva || 0) > 0)) {
      issues.push({
        code: "TRANSFORMER_KVA_REQUIRED",
        severity: "CRITICAL",
        label: "Puissance de source utile Ã  lâ€™estimation automatique de lâ€™Icc minimale.",
      })
    }

    if (!(Number(formData.transformer_uk_percent || 0) > 0)) {
      issues.push({
        code: "TRANSFORMER_UK_REQUIRED",
        severity: "CRITICAL",
        label: "uk % utile Ã  lâ€™estimation automatique de lâ€™Icc minimale.",
      })
    }

    if (iccMin == null || !(iccMin > 0)) {
      issues.push({
        code: "FAULT_CURRENT_MIN_INDEPENDENT_REQUIRED",
        severity: "WARNING",
        label:
          "Icc minimale Ã  calculer ou Ã  justifier pour finaliser le dÃ©clenchement.",
      })
    }
  } else {
    if (!(iccMax > 0)) {
      issues.push({
        code: "FAULT_CURRENT_MAX_REQUIRED",
        severity: "CRITICAL",
        label: "Renseigner un Icc maximal strictement positif.",
      })
    }

    if (iccMin == null || !(iccMin > 0)) {
      issues.push({
        code: "FAULT_CURRENT_MIN_REQUIRED",
        severity: "WARNING",
        label: "Renseigner Icc minimal pour dÃ©montrer la coupure en bout de circuit.",
      })
    } else if (iccMin > iccMax) {
      issues.push({
        code: "FAULT_CURRENT_ENVELOPE_INVALID",
        severity: "CRITICAL",
        label: "Le courant minimal doit rester infÃ©rieur ou Ã©gal au courant maximal.",
      })
    }
  }

  if (!(Number(formData.fault_duration_s || 0) > 0)) {
    issues.push({
      code: "FAULT_DURATION_REQUIRED",
      severity: "CRITICAL",
      label: "DurÃ©e de coupure Ã  dÃ©duire des rÃ©glages/profil ou Ã  dÃ©clarer pour la tenue thermique.",
    })
  }

  const inrush = formData.inrush_current_multiplier
  const inrushDuration = formData.inrush_duration_ms

  if ((inrush == null) !== (inrushDuration == null)) {
    issues.push({
      code: "INRUSH_PAIR_INCOMPLETE",
      severity: "CRITICAL",
      label: "Le courant dâ€™appel et sa durÃ©e doivent Ãªtre renseignÃ©s ensemble.",
    })
  }

  if (isMotor && !formData.motor_starting_method) {
    issues.push({
      code: "MOTOR_STARTING_METHOD_REQUIRED",
      severity: "WARNING",
      label: "PrÃ©ciser le mode de dÃ©marrage du moteur.",
    })
  }

  if (isMotor && formData.external_overload_protection == null) {
    issues.push({
      code: "MOTOR_OVERLOAD_PROTECTION_REQUIRED",
      severity: "WARNING",
      label: "Protection contre les surcharges Ã  confirmer pour finaliser Ib/In/Iz.",
    })
  }

  if (isTT && formData.earth_electrode_resistance_ohm == null) {
    issues.push({
      code: "TT_EARTH_RESISTANCE_REQUIRED",
      severity: "WARNING",
      label: "Renseigner RA pour vÃ©rifier la protection contre les contacts indirects.",
    })
  }

  if (
    isDC &&
    (
      formData.dc_time_constant_ms == null ||
      formData.dc_poles_in_series == null ||
      formData.dc_grounding === "not_specified"
    )
  ) {
    issues.push({
      code: "DC_PROTECTION_DATA_REQUIRED",
      severity: "WARNING",
      label: "ComplÃ©ter L/R, les pÃ´les en sÃ©rie et la mise Ã  la terre du rÃ©seau DC.",
    })
  }

  if (
    formData.trip_unit_settings_complete === true &&
    !formData.manufacturer_product_reference.trim()
  ) {
    issues.push({
      code: "DOWNSTREAM_REFERENCE_REQUIRED",
      severity: "CRITICAL",
      label: "Une dÃ©claration de rÃ©glages complets exige la rÃ©fÃ©rence exacte de lâ€™appareil aval.",
    })
  }

  if (
    formData.upstream_protection_settings_complete === true &&
    !formData.upstream_protection_reference.trim()
  ) {
    issues.push({
      code: "UPSTREAM_REFERENCE_REQUIRED",
      severity: "CRITICAL",
      label: "Une dÃ©claration de rÃ©glages amont complets exige la rÃ©fÃ©rence exacte de lâ€™appareil amont.",
    })
  }

  return issues
}

function preflightQualification(
  issues: InputIssue[],
): Pick<
  ProtectionEngineeringQualification,
  | "status"
  | "title"
  | "summary"
  | "calculation_allowed"
  | "report_allowed"
  | "final_validation_allowed"
  | "evidence_completeness_percent"
  | "pending_function_count"
  | "critical_issue_count"
  | "blocking_action_count"
> {
  const criticalCount = issues.filter(
    (issue) => issue.severity === "CRITICAL",
  ).length
  const warningCount = issues.length - criticalCount

  if (criticalCount > 0) {
    return {
      status: "INSUFFICIENT_DATA",
      title: "VÃ©rification Ã  complÃ©ter",
      summary: `${criticalCount} point(s) Ã  complÃ©ter avant validation finale.`,
      calculation_allowed: false,
      report_allowed: false,
      final_validation_allowed: false,
      evidence_completeness_percent: 0,
      pending_function_count: warningCount,
      critical_issue_count: criticalCount,
      blocking_action_count: issues.length,
    }
  }

  if (warningCount > 0) {
    return {
      status: "ENGINEERING_REVIEW_REQUIRED",
      title: "Calcul prÃ©liminaire possible",
      summary: `${warningCount} donnÃ©e(s) ou preuve(s) restent Ã  complÃ©ter pour une dÃ©cision finale.`,
      calculation_allowed: true,
      report_allowed: false,
      final_validation_allowed: false,
      evidence_completeness_percent: Math.max(10, 100 - warningCount * 15),
      pending_function_count: warningCount,
      critical_issue_count: 0,
      blocking_action_count: warningCount,
    }
  }

  return {
    status: "NOT_VERIFIED",
    title: "EntrÃ©es prÃªtes pour lâ€™analyse",
    summary: "Le moteur peut analyser la protection. La validation finale dÃ©pendra des rÃ©sultats et des preuves constructeur.",
    calculation_allowed: true,
    report_allowed: false,
    final_validation_allowed: false,
    evidence_completeness_percent: 100,
    pending_function_count: 0,
    critical_issue_count: 0,
    blocking_action_count: 0,
  }
}

export function ProtectionSection({
  formData,
  setFormData,
  language,
  results,
}: Props) {
  const [showCurve, setShowCurve] = useState(false)
  const [showInrush, setShowInrush] = useState(false)

  const selectedCable =
    results?.selected_cable ??
    results?.optimized_cable?.selected ??
    null
  const protection = selectedCable?.protection ?? null
  const engineering =
    results?.protection_engineering ??
    protection?.protection_engineering ??
    null
  const qualification = engineering?.engineering_qualification
  const selection = engineering?.selection ?? null
  const curveAnalysis = engineering?.curve_analysis ?? null
  const overload = engineering?.overload_check ?? null
  const breaking = engineering?.breaking_capacity_check ?? null
  const device = engineering?.selected_device ?? protection ?? null
  const application = engineering?.application_profile ?? null
  const assessments = engineering?.functional_assessments ?? {}
  const traceability = engineering?.traceability ?? null
  const settings =
    engineering?.adjustable_trip_constraints ??
    selection?.setting_constraints ??
    null
  const selectionReasons = engineering?.selection_reasons ?? []
  const architectures = application?.architectures ?? []

  const equipmentType = String(
    formData.equipment_type ||
      formData.load_type ||
      formData.load_behavior ||
      "standard",
  )
  const currentType = String(
    formData.current_type || "AC",
  ).toUpperCase()
  const earthingSystem = String(
    formData.earthing_system || "not_specified",
  ).toUpperCase()

  const isMotor =
    /motor|moteur|pump|pompe|fan|ventil|compress|fire_pump/i.test(
      equipmentType,
    )
  const isDC = currentType === "DC"
  const isTT = earthingSystem.startsWith("TT")
  const isAutomaticIcc = formData.icc_source_mode === "auto"
  const iccCalculation = results?.icc_amont_calculation
  const effectiveIcc = results?.effective_icc_amont_ka

  const inputIssues = useMemo(
    () =>
      buildPreflightIssues(
        formData,
        isMotor,
        isDC,
        isTT,
      ),
    [formData, isMotor, isDC, isTT],
  )

  const preflight = useMemo(
    () => preflightQualification(inputIssues),
    [inputIssues],
  )

  const activeQualification = qualification ?? preflight
  const activeStatus = activeQualification.status
  const statusTone =
    QUALIFICATION_TONES[activeStatus] ||
    QUALIFICATION_TONES.NOT_VERIFIED
  const badgeTone =
    BADGE_TONES[activeStatus] ||
    BADGE_TONES.NOT_VERIFIED

  const updateField = <K extends keyof CableSizingFormData>(
    field: K,
    value: CableSizingFormData[K],
  ) => {
    setFormData({
      ...formData,
      [field]: value,
    })
  }

  const selectIccMode = (mode: "manual" | "auto") => {
    setFormData({
      ...formData,
      icc_source_mode: mode,
      source_type: mode === "auto" ? "transformer" : formData.source_type,
    })
  }

    const [upstreamSccMode, setUpstreamSccMode] = useState<"not_available" | "known">(
    formData.upstream_network_scc_mva == null ? "not_available" : "known",
  )

return (
    <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      {/* PROTECTION_ENGINEERING_FINALIZATION_V1 */}
      <header className="flex flex-col gap-4 border-b border-slate-200 pb-5 lg:flex-row lg:items-start lg:justify-between">
        <div className="max-w-4xl">
          <div className="text-xs font-black uppercase tracking-[0.18em] text-red-600">
            VÃ‰RIFICATION PROTECTION CÃ‚BLE
          </div>
          <h2 className="mt-2 text-2xl font-black tracking-tight text-slate-950">
            CompatibilitÃ© protection du cÃ¢ble
          </h2>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            La vÃ©rification contrÃ´le lâ€™enveloppe de dÃ©faut, Ib/In/Iz, le pouvoir de coupure,
            la coupure sur Icc minimal, les rÃ©glages, la source et les preuves de
            coordination. Les complÃ©ments manquants sont signalÃ©s sans masquer les contrÃ´les dÃ©jÃ  exploitables.
          </p>
        </div>
        <span className="inline-flex w-fit rounded-full bg-slate-950 px-4 py-2 text-[11px] font-black uppercase tracking-[0.12em] text-white">
          DÃ©cision traÃ§able
        </span>
      </header>

      <section className={`mt-5 rounded-2xl border p-4 sm:p-5 ${statusTone}`}>
        <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_220px] xl:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className={`rounded-full px-3 py-1.5 text-[11px] font-black ${badgeTone}`}>
                {humanStatus(activeStatus)}
              </span>
              <span className="text-xs font-bold">
                {qualification
                  ? qualification.contract_version
                  : "VALIDATION DES DONNÃ‰ES"}
              </span>
            </div>
            <h3 className="mt-3 text-lg font-black">
              {activeQualification.title}
            </h3>
            <p className="mt-2 max-w-4xl text-sm leading-6">
              {activeQualification.summary}
            </p>
            <div className="mt-3 flex flex-wrap gap-2 text-xs font-bold">
              <span className="rounded-full bg-white/70 px-3 py-1.5">
                Calcul : {activeQualification.calculation_allowed ? "autorisÃ©" : "bloquÃ©"}
              </span>
              <span className="rounded-full bg-white/70 px-3 py-1.5">
                Validation finale : {activeQualification.final_validation_allowed ? "autorisÃ©e" : "bloquÃ©e"}
              </span>
              <span className="rounded-full bg-white/70 px-3 py-1.5">
                Points : {activeQualification.blocking_action_count}
              </span>
            </div>
          </div>

          <div className="rounded-2xl border border-white/70 bg-white/80 p-4">
            <div className="flex items-end justify-between">
              <span className="text-xs font-black uppercase tracking-[0.12em] text-slate-500">
                DonnÃ©es vÃ©rifiÃ©es
              </span>
              <span className="text-2xl font-black text-slate-950">
                {activeQualification.evidence_completeness_percent}%
              </span>
            </div>
            <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full rounded-full bg-slate-950 transition-all"
                style={{
                  width: `${Math.min(
                    100,
                    Math.max(
                      0,
                      activeQualification.evidence_completeness_percent,
                    ),
                  )}%`,
                }}
              />
            </div>
            <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
              <div className="rounded-xl bg-slate-100 p-2">
                <div className="font-black text-slate-950">
                  {activeQualification.critical_issue_count}
                </div>
                <div className="text-slate-500">critique(s)</div>
              </div>
              <div className="rounded-xl bg-slate-100 p-2">
                <div className="font-black text-slate-950">
                  {activeQualification.pending_function_count}
                </div>
                <div className="text-slate-500">en attente</div>
              </div>
            </div>
          </div>
        </div>

        {!qualification && inputIssues.length > 0 && (
          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            {inputIssues.map((issue) => (
              <div
                key={issue.code}
                className={`rounded-xl border px-3 py-2 text-xs font-semibold ${
                  issue.severity === "CRITICAL"
                    ? "border-red-200 bg-red-50 text-red-900"
                    : "border-amber-200 bg-amber-50 text-amber-900"
                }`}
              >
                {issue.label}
              </div>
            ))}
          </div>
        )}

        {qualification && qualification.required_actions.length > 0 && (
          <details className="mt-4 rounded-xl border border-white/70 bg-white/70 p-3">
            <summary className="cursor-pointer text-sm font-black">
              Voir les actions de clÃ´ture ({qualification.required_actions.length})
            </summary>
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {qualification.required_actions.map((action) => (
                <div
                  key={`${action.category}-${action.code}`}
                  className="rounded-xl border border-slate-200 bg-white p-3 text-xs leading-5 text-slate-700"
                >
                  <div className="font-black text-slate-950">
                    {action.priority}
                  </div>
                  {action.label}
                </div>
              ))}
            </div>
          </details>
        )}
      </section>

      <div className="mt-5 space-y-4">
        <section className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4 sm:p-5">
          {/* ICC_SOURCE_MODE_CONTROL_H1_3 */}
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs font-black uppercase tracking-[0.16em] text-red-600">
                Enveloppe de dÃ©faut et source
              </div>
              <p className="mt-1 text-xs leading-5 text-slate-500">
                Choisir lâ€™origine du courant de court-circuit utilisÃ© dans lâ€™Ã©tude. Une valeur calculÃ©e
                nâ€™est jamais remplacÃ©e silencieusement par une valeur externe.
              </p>
            </div>
            <span className="rounded-full border border-blue-200 bg-blue-50 px-3 py-1.5 text-[11px] font-black text-blue-800">
              Icc amont : {isAutomaticIcc ? "automatique" : "valeur externele"}
            </span>
          </div>

          <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-3 sm:grid-cols-2">
            <button
              type="button"
              onClick={() => selectIccMode("manual")}
              className={`rounded-xl border px-4 py-3 text-left transition ${
                !isAutomaticIcc
                  ? "border-slate-950 bg-slate-950 text-white"
                  : "border-slate-200 bg-white text-slate-700 hover:border-slate-400"
              }`}
            >
              <span className="block text-sm font-black">Valeur externe</span>
              <span className="mt-1 block text-xs opacity-80">
                Ã€ utiliser seulement avec une valeur validÃ©e.
              </span>
            </button>

            <button
              type="button"
              disabled={isDC}
              onClick={() => selectIccMode("auto")}
              className={`rounded-xl border px-4 py-3 text-left transition disabled:cursor-not-allowed disabled:opacity-50 ${
                isAutomaticIcc
                  ? "border-blue-700 bg-blue-700 text-white"
                  : "border-slate-200 bg-white text-slate-700 hover:border-blue-400"
              }`}
            >
              <span className="block text-sm font-black">Calcul plateforme</span>
              <span className="mt-1 block text-xs opacity-80">
                La plateforme calcule lâ€™Icc avec la source choisie et les donnÃ©es renseignÃ©es.
              </span>
            </button>
          </div>

          {!isAutomaticIcc ? (
            <div className="mt-4 grid gap-4 lg:grid-cols-3">
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">
                  Courant maximal externe au point dâ€™installation
                </label>
                <ValidatedNumberInput
                  label="Icc max dÃ©clarÃ©e"
                  unit="kA"
                  value={formData.fault_current_ka}
                  min={0.001}
                  max={200}
                  step={0.1}
                  field="fault_current_ka"
                  formData={formData}
                  setFormData={setFormData}
                  language={language}
                />
                <p className="text-xs leading-5 text-slate-500">
                  Valeur externe Ã  justifier dans le dossier dâ€™Ã©tude.
                </p>
              </div>

              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">
                  Type de source dâ€™alimentation *
                </label>
                <select
                  value={formData.source_type || ""}
                  onChange={(event) =>
                    updateField("source_type", event.target.value)
                  }
                  className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm font-semibold outline-none focus:border-red-500"
                >
                  <option value="">SÃ©lectionner la source rÃ©elle</option>
                  <option value="public_grid">RÃ©seau public / distributeur</option>
                  <option value="transformer">Poste Ã©lectrique / transformateur</option>
                  <option value="generator">Groupe Ã©lectrogÃ¨ne</option>
                  <option value="ups">UPS / onduleur</option>
                  <option value="upstream_panel">Tableau amont connu</option>
                  <option value="external_values">Valeurs externes validÃ©es</option>
                </select>
              </div>
            </div>
          ) : (
            <div className="mt-4 space-y-4">
              {/* AUTOMATIC_ICC_INPUTS_H1_3 */}

              <div className="grid gap-4 lg:grid-cols-3">
                <div className="space-y-2 lg:col-span-3">
                  <label className="text-sm font-bold text-slate-700">
                    Type de source dâ€™alimentation *
                  </label>
                  <select
                    value={formData.source_type || ""}
                    onChange={(event) =>
                      updateField("source_type", event.target.value)
                    }
                    className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm font-semibold outline-none focus:border-red-500"
                  >
                    <option value="">SÃ©lectionner la source rÃ©elle</option>
                    <option value="public_grid">RÃ©seau public / distributeur</option>
                    <option value="transformer">Poste Ã©lectrique / transformateur</option>
                    <option value="generator">Groupe Ã©lectrogÃ¨ne</option>
                    <option value="ups">UPS / onduleur</option>
                    <option value="upstream_panel">Tableau amont connu</option>
                    <option value="external_values">Valeurs externes validÃ©es</option>
                  </select>
                  <p className="text-xs leading-5 text-slate-500">
                    La source choisie pilote les champs Ã  renseigner et les contrÃ´les Icc associÃ©s.
                  </p>
                </div>

                {!formData.source_type && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 lg:col-span-3">
                    <div className="text-[11px] font-black uppercase tracking-[0.12em] text-amber-700">
                      Source Ã  sÃ©lectionner
                    </div>
                    <p className="mt-2 text-sm leading-6 text-amber-950">
                      SÃ©lectionnez dâ€™abord la source dâ€™alimentation rÃ©elle. La plateforme affichera ensuite uniquement les champs pertinents.
                    </p>
                  </div>
                )}

                {formData.source_type === "public_grid" && (
                  <>
                    <div className="rounded-xl border border-blue-200 bg-blue-50 p-3 lg:col-span-3">
                      <div className="text-[11px] font-black uppercase tracking-[0.12em] text-blue-700">
                        RÃ©seau public / distributeur
                      </div>
                      <p className="mt-2 text-sm leading-6 text-blue-950">
                        Utilisez les donnÃ©es disponibles au point de livraison. Si le distributeur fournit directement Icc max/min, choisissez plutÃ´t â€œValeurs externes validÃ©esâ€.
                      </p>
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-bold text-slate-700">
                        Puissance de court-circuit rÃ©seau
                      </label>
                      <ValidatedNumberInput
                        label="Scc rÃ©seau"
                        unit="MVA"
                        value={formData.upstream_network_scc_mva ?? ""}
                        min={0.001}
                        max={1000000}
                        step={0.1}
                        field="upstream_network_scc_mva"
                        formData={formData}
                        setFormData={setFormData}
                        language={language}
                      />
                      <p className="text-xs leading-5 text-slate-500">
                        DonnÃ©e optionnelle fournie par le distributeur ou lâ€™Ã©tude amont.
                      </p>
                    </div>
                  </>
                )}

                {formData.source_type === "transformer" && (
                  <>
                    <div className="rounded-xl border border-blue-200 bg-blue-50 p-3 lg:col-span-3">
                      <div className="text-[11px] font-black uppercase tracking-[0.12em] text-blue-700">
                        Poste Ã©lectrique / transformateur
                      </div>
                      <p className="mt-2 text-sm leading-6 text-blue-950">
                        Le courant de court-circuit est estimÃ© Ã  partir de la puissance, de la tension et de lâ€™impÃ©dance de la source.
                      </p>
                    </div>

                    <div className="space-y-2">
                      <label className="text-sm font-bold text-slate-700">
                        Puissance de la source *
                      </label>
                      <ValidatedNumberInput
                        label="Sn source"
                        unit="kVA"
                        value={formData.transformer_kva ?? ""}
                        min={1}
                        max={100000}
                        step={1}
                        field="transformer_kva"
                        formData={formData}
                        setFormData={setFormData}
                        language={language}
                      />
                    </div>

                    <div className="space-y-2">
                      <label className="text-sm font-bold text-slate-700">
                        Tension de court-circuit uk *
                      </label>
                      <ValidatedNumberInput
                        label="uk source"
                        unit="%"
                        value={formData.transformer_uk_percent ?? ""}
                        min={0.1}
                        max={30}
                        step={0.1}
                        field="transformer_uk_percent"
                        formData={formData}
                        setFormData={setFormData}
                        language={language}
                      />
                    </div>

                    <div className="space-y-2">
                      <label className="text-sm font-bold text-slate-700">
                        Tension secondaire
                      </label>
                      <ValidatedNumberInput
                        label="Tension source"
                        unit="V"
                        value={formData.transformer_voltage_v ?? ""}
                        min={1}
                        max={50000}
                        step={1}
                        field="transformer_voltage_v"
                        formData={formData}
                        setFormData={setFormData}
                        language={language}
                      />
                      <p className="text-xs leading-5 text-slate-500">
                        Si vide, la tension gÃ©nÃ©rale du circuit est utilisÃ©e.
                      </p>
                    </div>

                  </>
                )}

                {["generator", "ups"].includes(formData.source_type || "") && (
                  <>
                    <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 lg:col-span-3">
                      <div className="text-[11px] font-black uppercase tracking-[0.12em] text-amber-700">
                        {formData.source_type === "generator"
                          ? "Groupe Ã©lectrogÃ¨ne"
                          : "UPS / onduleur"}
                      </div>
                      <p className="mt-2 text-sm leading-6 text-amber-950">
                        Cette source ne doit pas Ãªtre assimilÃ©e Ã  un transformateur. Renseignez les valeurs constructeur ou une Ã©tude externe validÃ©e.
                      </p>
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-bold text-slate-700">
                        Courant maximal externe
                      </label>
                      <ValidatedNumberInput
                        label="Icc max externe"
                        unit="kA"
                        value={formData.fault_current_ka ?? ""}
                        min={0.001}
                        max={200}
                        step={0.1}
                        field="fault_current_ka"
                        formData={formData}
                        setFormData={setFormData}
                        language={language}
                      />
                    </div>

                  </>
                )}

                {formData.source_type === "upstream_panel" && (
                  <>
                    <div className="rounded-xl border border-blue-200 bg-blue-50 p-3 lg:col-span-3">
                      <div className="text-[11px] font-black uppercase tracking-[0.12em] text-blue-700">
                        Tableau amont connu
                      </div>
                      <p className="mt-2 text-sm leading-6 text-blue-950">
                        Utilisez les courants connus au tableau amont, puis renseignez la liaison aval pour propager lâ€™impÃ©dance.
                      </p>
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-bold text-slate-700">
                        Icc max au tableau amont
                      </label>
                      <ValidatedNumberInput
                        label="Icc max amont"
                        unit="kA"
                        value={formData.fault_current_ka ?? ""}
                        min={0.001}
                        max={200}
                        step={0.1}
                        field="fault_current_ka"
                        formData={formData}
                        setFormData={setFormData}
                        language={language}
                      />
                    </div>

                  </>
                )}

                {formData.source_type === "external_values" && (
                  <>
                    <div className="rounded-xl border border-purple-200 bg-purple-50 p-3 lg:col-span-3">
                      <div className="text-[11px] font-black uppercase tracking-[0.12em] text-purple-700">
                        Valeurs externes validÃ©es
                      </div>
                      <p className="mt-2 text-sm leading-6 text-purple-950">
                        Mode expert : les courants doivent provenir dâ€™une Ã©tude, dâ€™un document distributeur ou dâ€™une donnÃ©e constructeur traÃ§able.
                      </p>
                    </div>
                    <div className="space-y-2">
                      <label className="text-sm font-bold text-slate-700">
                        Courant maximal externe
                      </label>
                      <ValidatedNumberInput
                        label="Icc max externe"
                        unit="kA"
                        value={formData.fault_current_ka ?? ""}
                        min={0.001}
                        max={200}
                        step={0.1}
                        field="fault_current_ka"
                        formData={formData}
                        setFormData={setFormData}
                        language={language}
                      />
                    </div>

                  </>
                )}
              </div>

              <details className="rounded-2xl border border-slate-200 bg-white p-4">
                <summary className="cursor-pointer text-sm font-black text-slate-950">
                  Liaison rÃ©seau amont â€” paramÃ¨tres avancÃ©s
                </summary>
                <div className="mt-4 grid gap-4 lg:grid-cols-4">
                  <div className="space-y-2">
                    <label className="text-sm font-bold text-slate-700">
                      DonnÃ©e rÃ©seau amont
                    </label>
                    <select
                      value={upstreamSccMode}
                      onChange={(event) => {
                        const nextMode = event.target.value as "not_available" | "known"
                        setUpstreamSccMode(nextMode)
                        if (nextMode === "not_available") {
                          updateField("upstream_network_scc_mva", null)
                        }
                      }}
                      className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm font-semibold outline-none focus:border-red-500"
                    >
                      <option value="not_available">Non disponible</option>
                      <option value="known">Scc amont connue</option>
                    </select>
                  </div>

                  {upstreamSccMode === "known" && (
                    <div className="space-y-2">
                      <label className="text-sm font-bold text-slate-700">
                        Puissance de court-circuit rÃ©seau amont
                      </label>
                      <ValidatedNumberInput
                        label="Scc amont"
                        unit="MVA"
                        value={formData.upstream_network_scc_mva ?? ""}
                        min={0.001}
                        max={1000000}
                        step={0.1}
                        field="upstream_network_scc_mva"
                        formData={formData}
                        setFormData={setFormData}
                        language={language}
                      />
                      <p className="text-xs leading-5 text-slate-500">
                        Valeur issue du distributeur, dâ€™une Ã©tude ou dâ€™une note de calcul.
                      </p>
                    </div>
                  )}

                </div>
              </details>

              <div className="grid gap-4 lg:grid-cols-2">

              </div>
            </div>
          )}

          <div className="mt-4 grid gap-4 lg:grid-cols-3">

          </div>

          {results && (
            <div className="mt-4 grid gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 sm:grid-cols-3">
              <div>
                <div className="text-[11px] font-black uppercase tracking-[0.12em] text-emerald-700">
                  Icc effective utilisÃ©e
                </div>
                <div className="mt-1 text-lg font-black text-emerald-950">
                  {effectiveIcc == null ? "â€”" : `${effectiveIcc} kA`}
                </div>
              </div>
              <div>
                <div className="text-[11px] font-black uppercase tracking-[0.12em] text-emerald-700">
                  Origine
                </div>
                <div className="mt-1 text-sm font-black text-emerald-950">
                  {iccCalculation?.mode === "automatic_schneider_a48"
                    ? "Calcul plateforme"
                    : iccCalculation?.mode === "manual"
                      ? "Valeur externe"
                      : iccCalculation?.mode || "â€”"}
                </div>
              </div>
              <div>
                <div className="text-[11px] font-black uppercase tracking-[0.12em] text-emerald-700">
                  Secours valeur externe
                </div>
                <div className="mt-1 text-sm font-black text-emerald-950">
                  {iccCalculation?.fallback_used === false
                    ? "Aucun"
                    : iccCalculation?.fallback_used === true
                      ? "DÃ©tectÃ© â€” rÃ©sultat Ã  rejeter"
                      : "â€”"}
                </div>
              </div>
            </div>
          )}
        </section>

        <section className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4 sm:p-5">
          <div className="text-xs font-black uppercase tracking-[0.16em] text-red-600">
            Contexte Ã©lectrique consolidÃ©
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3 text-sm md:grid-cols-3 xl:grid-cols-6">
            {[
              ["Charge", equipmentType],
              ["RÃ©seau", `${currentType} Â· ${formData.system_type}`],
              ["Tension", `${formData.voltage_v} V Â· ${formData.frequency_hz} Hz`],
              ["SchÃ©ma de terre", formData.earthing_system || "â€”"],
              ["THDi", `${formData.thdi_percent ?? "â€”"} %`],
              ["Service", `${formData.criticality} Â· ${formData.duty_mode}`],
            ].map(([label, value]) => (
              <div
                key={label}
                className="rounded-xl border border-slate-200 bg-white p-3"
              >
                <div className="text-[11px] font-bold text-slate-500">
                  {label}
                </div>
                <div className="mt-1 text-xs font-black text-slate-950">
                  {value}
                </div>
              </div>
            ))}
          </div>

          {(isMotor || isDC || isTT) && (
            <details className="mt-4 rounded-xl border border-slate-200 bg-white p-4">
              <summary className="cursor-pointer text-sm font-black text-slate-950">
                DonnÃ©es spÃ©cifiques Ã  lâ€™application
              </summary>

              {isMotor && (
                <div className="mt-4 grid gap-4 lg:grid-cols-2">
                  <div className="space-y-2">
                    <label className="text-sm font-bold text-slate-700">
                      Mode de dÃ©marrage moteur
                    </label>
                    <select
                      value={formData.motor_starting_method || ""}
                      onChange={(event) =>
                        updateField(
                          "motor_starting_method",
                          event.target.value || null,
                        )
                      }
                      className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm font-semibold outline-none focus:border-red-500"
                    >
                      <option value="">Ã€ renseigner</option>
                      <option value="direct_on_line">DÃ©marrage direct</option>
                      <option value="star_delta">Ã‰toile-triangle</option>
                      <option value="soft_starter">DÃ©marreur progressif</option>
                      <option value="vfd">Variateur de frÃ©quence</option>
                      <option value="autotransformer">Autotransformateur</option>
                    </select>
                  </div>

                  <div className="space-y-2">
                    <label className="text-sm font-bold text-slate-700">
                      Protection thermique externe
                    </label>
                    <select
                      value={
                        formData.external_overload_protection === true
                          ? "yes"
                          : formData.external_overload_protection === false
                            ? "no"
                            : ""
                      }
                      onChange={(event) =>
                        updateField(
                          "external_overload_protection",
                          event.target.value === ""
                            ? null
                            : event.target.value === "yes",
                        )
                      }
                      className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm font-semibold outline-none focus:border-red-500"
                    >
                      <option value="">Ã€ confirmer</option>
                      <option value="yes">Oui â€” relais thermique sÃ©parÃ©</option>
                      <option value="no">Non</option>
                    </select>
                  </div>

                  <p className="lg:col-span-2 text-xs leading-5 text-slate-500">
                    Une coordination moteur de type 1 ou 2 ne sera validÃ©e quâ€™avec
                    les rÃ©fÃ©rences exactes du SCPD, du contacteur, du relais thermique
                    et la table constructeur correspondant au niveau de dÃ©faut.
                  </p>
                </div>
              )}

              {isDC && (
                <div className="mt-4 grid gap-4 lg:grid-cols-3">
                  <div className="space-y-2">
                    <label className="text-sm font-bold text-slate-700">
                      Constante de temps prÃ©sumÃ©e
                    </label>
                    <ValidatedNumberInput
                      label="L/R"
                      unit="ms"
                      value={formData.dc_time_constant_ms ?? ""}
                      min={0.01}
                      max={1000}
                      step={0.1}
                      field="dc_time_constant_ms"
                      formData={formData}
                      setFormData={setFormData}
                      language={language}
                    />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-bold text-slate-700">
                      PÃ´les en sÃ©rie
                    </label>
                    <ValidatedNumberInput
                      label="PÃ´les"
                      unit=""
                      value={formData.dc_poles_in_series ?? ""}
                      min={1}
                      max={12}
                      step={1}
                      field="dc_poles_in_series"
                      formData={formData}
                      setFormData={setFormData}
                      language={language}
                    />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-bold text-slate-700">
                      Mise Ã  la terre du rÃ©seau DC
                    </label>
                    <select
                      value={formData.dc_grounding || "not_specified"}
                      onChange={(event) =>
                        updateField("dc_grounding", event.target.value)
                      }
                      className="h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm font-semibold outline-none focus:border-red-500"
                    >
                      <option value="not_specified">Ã€ prÃ©ciser</option>
                      <option value="floating">Flottant / isolÃ©</option>
                      <option value="positive_grounded">PÃ´le positif Ã  la terre</option>
                      <option value="negative_grounded">PÃ´le nÃ©gatif Ã  la terre</option>
                      <option value="midpoint_grounded">Point milieu Ã  la terre</option>
                    </select>
                  </div>
                </div>
              )}

              {isTT && (
                <div className="mt-4 max-w-md space-y-2">
                  <label className="text-sm font-bold text-slate-700">
                    RÃ©sistance de la prise de terre RA
                  </label>
                  <ValidatedNumberInput
                    label="RA"
                    unit="Î©"
                    value={formData.earth_electrode_resistance_ohm ?? ""}
                    min={0.01}
                    max={10000}
                    step={0.1}
                    field="earth_electrode_resistance_ohm"
                    formData={formData}
                    setFormData={setFormData}
                    language={language}
                  />
                  <p className="text-xs leading-5 text-slate-500">
                    La condition RA Ã— IÎ”n â‰¤ UL doit Ãªtre dÃ©montrÃ©e avec le DDR rÃ©el
                    et sa courbe de fonctionnement.
                  </p>
                </div>
              )}
            </details>
          )}
        </section>

        <section className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4 sm:p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="text-xs font-black uppercase tracking-[0.16em] text-red-600">
                Preuves constructeur et coordination
              </div>
              <p className="mt-1 text-xs leading-5 text-slate-500">
                Une case cochÃ©e est une dÃ©claration de disponibilitÃ©, jamais une
                preuve suffisante sans rÃ©fÃ©rence exacte et document associÃ©.
              </p>
            </div>
            <span className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1.5 text-[11px] font-black text-amber-800">
              Validation sÃ©curisÃ©
            </span>
          </div>

          <div className="mt-4 grid gap-5 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-4">
              <label className="text-sm font-bold text-slate-700">
                RÃ©fÃ©rence exacte de lâ€™appareil aval
              </label>
              <input
                type="text"
                value={formData.manufacturer_product_reference || ""}
                onChange={(event) =>
                  updateField(
                    "manufacturer_product_reference",
                    event.target.value,
                  )
                }
                placeholder="RÃ©fÃ©rence constructeur complÃ¨te"
                className="mt-2 h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm outline-none focus:border-red-500"
              />
              <label className="mt-3 flex items-center gap-3 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={formData.trip_unit_settings_complete === true}
                  onChange={(event) =>
                    updateField(
                      "trip_unit_settings_complete",
                      event.target.checked,
                    )
                  }
                />
                Courbe ou rÃ©glages exacts disponibles
              </label>
              <p className="mt-2 text-xs leading-5 text-slate-500">
                Pour MCCB/ACB, la preuve finale exige notamment le dÃ©clencheur,
                Ir/Isd/Ii, les temporisations et la courbe TCC.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-4">
              <label className="text-sm font-bold text-slate-700">
                RÃ©fÃ©rence exacte de la protection amont
              </label>
              <input
                type="text"
                value={formData.upstream_protection_reference || ""}
                onChange={(event) =>
                  updateField(
                    "upstream_protection_reference",
                    event.target.value,
                  )
                }
                placeholder="RÃ©fÃ©rence amont pour sÃ©lectivitÃ© / filiation"
                className="mt-2 h-11 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm outline-none focus:border-red-500"
              />
              <label className="mt-3 flex items-center gap-3 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={
                    formData.upstream_protection_settings_complete === true
                  }
                  onChange={(event) =>
                    updateField(
                      "upstream_protection_settings_complete",
                      event.target.checked,
                    )
                  }
                />
                Courbe ou rÃ©glages amont exacts disponibles
              </label>
              <p className="mt-2 text-xs leading-5 text-slate-500">
                La sÃ©lectivitÃ© et la filiation ne sont jamais dÃ©duites des seuls
                calibres; la table du couple exact est obligatoire.
              </p>
            </div>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4 sm:p-5">
          <div className="text-xs font-black uppercase tracking-[0.16em] text-red-600">
            SynthÃ¨se de protection calculÃ©e
          </div>

          {!engineering ? (
            <div className="mt-4 rounded-xl border border-dashed border-slate-300 bg-white p-4 text-sm leading-6 text-slate-600">
              Lance le dimensionnement pour obtenir lâ€™appareil prÃ©sÃ©lectionnÃ©,
              les vÃ©rifications Ib/In/Iz, Icn/Icu, Icc minimal, les fonctions
              applicables et les actions de clÃ´ture.
            </div>
          ) : (
            <div className="mt-4 space-y-4">
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    Appareil prÃ©sÃ©lectionnÃ©
                  </div>
                  <div className="mt-2 text-lg font-black text-slate-950">
                    {device?.protection_type || "â€”"}{" "}
                    {device?.rated_current_a
                      ? `â€” ${device.rated_current_a} A`
                      : ""}
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                    Pouvoir de coupure :{" "}
                    {device?.breaking_capacity_ka ?? "Ã  confirmer"} kA
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    Surcharge
                  </div>
                  <div className="mt-2 text-sm font-black text-slate-950">
                    Ib â‰¤ In â‰¤ Iz : {boolLabel(overload?.ib_le_in_le_iz)}
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                    I2 â‰¤ 1,45 Iz : {boolLabel(overload?.i2_le_1_45_iz)}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    Pouvoir de coupure
                  </div>
                  <div className="mt-2 text-sm font-black text-slate-950">
                    {breaking?.designation || "Icn/Icu"} :{" "}
                    {boolLabel(breaking?.compliant)}
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                    {breaking?.available_ka ?? "â€”"} kA disponibles /{" "}
                    {breaking?.required_ka ?? "â€”"} kA requis
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                    Coupure sur Icc minimal
                  </div>
                  <div className="mt-2 text-sm font-black text-slate-950">
                    {!curveAnalysis
                      ? settings
                        ? "Contraintes de rÃ©glage calculÃ©es"
                        : "Non dÃ©montrÃ©e"
                      : curveAnalysis.magnetic_guaranteed
                        ? "Garantie"
                        : curveAnalysis.magnetic_possible
                          ? "Zone de tolÃ©rance"
                          : "Non garantie"}
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                  Icc min calculÃ©e en bout de circuit :{" "}
                  {engineering.fault_currents?.fault_current_min_ka ?? "Non disponible"}
                  {engineering.fault_currents?.fault_current_min_ka != null ? " kA" : ""}
                </div>
                <div className="mt-1 text-xs text-slate-600">
                  VÃ©rification dÃ©clenchement :{" "}
                  {engineering.fault_currents?.fault_current_min_ka != null
                    ? "Ã€ confirmer avec le rÃ©glage de protection"
                    : "Non disponible"}
                </div>
                <div className="mt-1 text-xs text-slate-600">
                  DurÃ©e de dÃ©faut retenue :{" "}
                  {engineering.fault_duration?.design_fault_duration_s != null
                    ? `${engineering.fault_duration.design_fault_duration_s} s`
                    : "Non disponible"}
                </div>
                <div className="mt-1 text-xs text-slate-600">
                  Courant dâ€™appel retenu :{" "}
                  {"Non disponible"}
                </div>
                <div className="mt-1 text-xs text-slate-600">
                  DurÃ©e dâ€™appel retenue :{" "}
                  {"Non disponible"}
                </div>
                </div>
              </div>

              {qualification && (
                <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                  {qualification.categories
                    .filter((category) => category.applicable)
                    .map((category) => (
                      <QualificationCategoryCard
                        key={category.code}
                        category={category}
                      />
                    ))}
                </div>
              )}

              <details className="rounded-2xl border border-slate-200 bg-white p-4">
                <summary className="cursor-pointer text-sm font-black text-slate-950">
                  Voir le dÃ©tail technique, les contraintes et la traÃ§abilitÃ©
                </summary>

                <div className="mt-4 space-y-4">
                  {settings && (
                    <div className="rounded-2xl border border-violet-200 bg-violet-50 p-4 text-sm text-violet-950">
                      <div className="text-xs font-black uppercase tracking-wide">
                        Contraintes de rÃ©glage du dÃ©clencheur
                      </div>
                      <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                        <div>
                          <b>Ir minimal :</b>{" "}
                          {settings.long_time_pickup_ir_min_a ?? "â€”"} A
                        </div>
                        <div>
                          <b>Ir maximal :</b>{" "}
                          {settings.long_time_pickup_ir_max_a ?? "â€”"} A
                        </div>
                        <div>
                          <b>Isd minimal :</b>{" "}
                          {settings.short_time_pickup_min_a ?? "â€”"} A
                        </div>
                        <div>
                          <b>Ii maximal :</b>{" "}
                          {settings.instantaneous_pickup_max_a_for_fault_proof ??
                            "â€”"}{" "}
                          A
                        </div>
                      </div>
                      <p className="mt-3 text-xs leading-5">
                        Ces bornes sont des contraintes, pas des rÃ©glages finaux.
                        Les temporisations et seuils doivent correspondre au
                        dÃ©clencheur rÃ©el et Ã  la coordination amont/aval.
                      </p>
                    </div>
                  )}

                  {architectures.length > 0 && (
                    <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                      <div className="text-xs font-black uppercase tracking-wide text-slate-500">
                        Architectures compatibles Ã  Ã©tudier
                      </div>
                      <div className="mt-3 flex flex-wrap gap-2">
                        {architectures.map((item) => (
                          <span
                            key={item}
                            className="rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700"
                          >
                            {humanStatus(item)}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                    <AssessmentCard
                      title="DÃ©faut Ã  la terre"
                      assessment={assessments.earth_fault}
                    />
                    <AssessmentCard
                      title="Protection diffÃ©rentielle"
                      assessment={assessments.residual_current}
                    />
                    <AssessmentCard
                      title="Neutre et harmoniques"
                      assessment={assessments.neutral_harmonics}
                    />
                    <AssessmentCard
                      title="Comportement de la source"
                      assessment={assessments.source_behaviour}
                    />
                    <AssessmentCard
                      title="Domaine tension / frÃ©quence"
                      assessment={assessments.voltage_frequency_scope}
                    />
                    <AssessmentCard
                      title="Contexte dâ€™exploitation"
                      assessment={assessments.service_context}
                    />
                    <AssessmentCard
                      title="Application DC"
                      assessment={assessments.dc_application}
                    />
                    <AssessmentCard
                      title="Coordination moteur"
                      assessment={assessments.motor_coordination}
                    />
                    <AssessmentCard
                      title="Protection source Ã©lectrique"
                      assessment={assessments.transformer_protection}
                    />
                    <AssessmentCard
                      title="Protection groupe"
                      assessment={assessments.generator_protection}
                    />
                    <AssessmentCard
                      title="Source Ã©lectronique"
                      assessment={assessments.power_electronic_source}
                    />
                    <AssessmentCard
                      title="RÃ©glages du dÃ©clencheur"
                      assessment={assessments.trip_unit_settings}
                    />
                  </div>

                  {assessments.selectivity_and_backup && (
                    <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950">
                      <div className="text-xs font-black uppercase tracking-wide">
                        SÃ©lectivitÃ© et filiation
                      </div>
                      <div className="mt-2">
                        SÃ©lectivitÃ© :{" "}
                        {humanStatus(
                          assessments.selectivity_and_backup
                            .selectivity_status,
                        )}
                      </div>
                      <div>
                        Filiation :{" "}
                        {humanStatus(
                          assessments.selectivity_and_backup
                            .backup_cascading_status,
                        )}
                      </div>
                    </div>
                  )}

                  {traceability && (
                    <div className="rounded-2xl border border-cyan-200 bg-cyan-50 p-4 text-sm text-cyan-950">
                      <div className="text-xs font-black uppercase tracking-wide">
                        TraÃ§abilitÃ© de la dÃ©cision
                      </div>
                      <div className="mt-3 grid gap-2 md:grid-cols-2">
                        <div>
                          <b>Contrat :</b>{" "}
                          {traceability.contract_version || "â€”"}
                        </div>
                        <div>
                          <b>Moteur :</b>{" "}
                          {traceability.engine_version || "â€”"}
                        </div>
                        <div>
                          <b>Source Icc max :</b>{" "}
                          {traceability.input_origins
                            ?.fault_current_max_ka || "â€”"}
                        </div>
                        <div>
                          <b>Source Icc min :</b>{" "}
                          {traceability.input_origins
                            ?.fault_current_min_ka || "â€”"}
                        </div>
                      </div>
                      <p className="mt-3 text-xs leading-5">
                        {qualification?.traceability.decision_policy ||
                          traceability.decision_policy}
                      </p>
                    </div>
                  )}

                  {selectionReasons.length > 0 && (
                    <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 text-slate-700">
                      {selectionReasons.map((reason, index) => (
                        <div key={`${index}-${reason}`}>â€¢ {reason}</div>
                      ))}
                    </div>
                  )}

                  <div className="flex flex-wrap gap-3">
                    {selection?.curve_image && (
                      <button
                        type="button"
                        onClick={() => setShowCurve(true)}
                        className="rounded-xl border border-red-200 bg-red-50 px-4 py-2 text-sm font-black text-red-700 hover:bg-red-100"
                      >
                        Voir la courbe {selection.curve}
                      </button>
                    )}

                    {selection?.curve && currentType === "AC" && (
                      <button
                        type="button"
                        onClick={() => setShowInrush(true)}
                        className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50"
                      >
                        Voir la rÃ©fÃ©rence courant dâ€™appel
                      </button>
                    )}
                  </div>
                </div>
              </details>
            </div>
          )}
        </section>
      </div>

      {showCurve && selection?.curve_image && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4"
          onClick={() => setShowCurve(false)}
        >
          <div
            className="max-h-[92vh] w-full max-w-5xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-black uppercase tracking-[0.2em] text-red-600">
                  {selection.standard}
                </div>
                <h3 className="mt-2 text-2xl font-black text-slate-950">
                  Courbe {selection.curve} retenue automatiquement
                </h3>
                <p className="mt-2 text-sm text-slate-600">
                  {selection.curve_application}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setShowCurve(false)}
                className="rounded-xl border border-slate-200 px-3 py-2 text-sm font-bold"
              >
                Fermer
              </button>
            </div>
            <Image
              src={selection.curve_image}
              alt={`Courbe ${selection.curve}`}
              width={1600}
              height={900}
              unoptimized
              className="mt-6 h-auto w-full rounded-2xl border border-slate-200 bg-white object-contain"
            />
            <div className="mt-5 grid gap-4 md:grid-cols-3">
              <div className="rounded-2xl bg-slate-50 p-4">
                <div className="text-xs font-bold text-slate-500">
                  Seuil magnÃ©tique
                </div>
                <div className="mt-1 font-black">
                  {selection.curve_limits?.min} Ã {" "}
                  {selection.curve_limits?.max} Ã— In
                </div>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <div className="text-xs font-bold text-slate-500">
                  TempÃ©rature de rÃ©fÃ©rence
                </div>
                <div className="mt-1 font-black">
                  {selection.reference_temperature_c ?? "Selon appareil"} Â°C
                </div>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <div className="text-xs font-bold text-slate-500">
                  Source de la courbe
                </div>
                <div className="mt-1 font-black">
                  Schneider Electric CA908024E
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {showInrush && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4"
          onClick={() => setShowInrush(false)}
        >
          <div
            className="max-h-[92vh] w-full max-w-5xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-black uppercase tracking-[0.2em] text-red-600">
                  Coordination avec la charge
                </div>
                <h3 className="mt-2 text-2xl font-black text-slate-950">
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setShowInrush(false)}
                className="rounded-xl border border-slate-200 px-3 py-2 text-sm font-bold"
              >
                Fermer
              </button>
            </div>
            <Image
              src="/engineering/tripping-curves/coordination-inrush-bcd.png"
              alt="Coordination avec courant dâ€™appel"
              width={1600}
              height={900}
              className="mt-6 h-auto w-full rounded-2xl border border-slate-200 object-contain"
            />
            <p className="mt-4 text-sm leading-6 text-slate-700">
              Cette rÃ©fÃ©rence permet uniquement un contrÃ´le prÃ©liminaire des
              dÃ©clenchements intempestifs. La dÃ©cision finale reste liÃ©e Ã  la
              courbe temps-courant exacte de la rÃ©fÃ©rence constructeur retenue.
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
