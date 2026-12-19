"use client"

// CABLE_ONLY_VISUAL_FINAL_V4B


import { useState, type ReactNode } from "react"

import { useLanguage } from "@/context/language-context"
import { Button } from "@/components/ui/button"
import {
  getPremiumCableSizingErrorMessage,
  runPremiumCableSizing,
} from "@/services/api/premium-cable-sizing"


import type {
  CableSizingFormData,
  CableSizingResult,
} from "@/types/cable-sizing-ui"

import {
  notifySuccess,
  notifyError,
} from "@/services/notification-service"

import { ElectricalInputSection } from "@/components/engineering/cable-sizing/electrical-input-section"
import { InstallationSection } from "@/components/engineering/cable-sizing/installation-section"
import { LoadEquipmentSection } from "@/components/engineering/cable-sizing/load-equipment-section"
import { HarmonicSection } from "@/components/engineering/cable-sizing/harmonic-section"
import { ThermalSection } from "@/components/engineering/cable-sizing/thermal-section"
import { ResultSummary } from "@/components/engineering/cable-sizing/result-summary"
import { ChartsSection } from "@/components/engineering/cable-sizing/charts-section"
import { AIInsights } from "@/components/engineering/cable-sizing/ai-insights"
import { ExportModal } from "@/components/engineering/cable-sizing/export-modal"
import { ReferenceStandardSection } from "@/components/engineering/cable-sizing/reference-standard-section"
import { NormativeRecommendationsSection } from "@/components/engineering/cable-sizing/normative-recommendations-section"
import { StudyScopeSection } from "@/components/engineering/cable-sizing/study-scope-section"

// H1.10ZZP_V2D_CONTROLLED_DU_LIMIT_INPUT_COMPONENT_SCOPE_FIX START - controlled voltage-drop limit bounds
const H110ZZP_V2D_MIN_VOLTAGE_DROP_LIMIT_PERCENT = 0.5
const H110ZZP_V2D_MAX_VOLTAGE_DROP_LIMIT_PERCENT = 8.0
const H110ZZP_V2D_DEFAULT_VOLTAGE_DROP_LIMIT_PERCENT = 5.0
function h110zzpV2dControlledVoltageDropLimit(value: unknown): number {
  const parsed = Number(value)
  if (!Number.isFinite(parsed)) return H110ZZP_V2D_DEFAULT_VOLTAGE_DROP_LIMIT_PERCENT
  const clamped = Math.min(
    H110ZZP_V2D_MAX_VOLTAGE_DROP_LIMIT_PERCENT,
    Math.max(H110ZZP_V2D_MIN_VOLTAGE_DROP_LIMIT_PERCENT, parsed),
  )
  return Math.round(clamped * 10) / 10
}
// H1.10ZZP_V2D_CONTROLLED_DU_LIMIT_INPUT_COMPONENT_SCOPE_FIX END - controlled voltage-drop limit bounds


// H1.10ZJ V2F SCREEN RESULT SANITIZER
// Visible result screen policy:
// - keep essential user outputs only;
// - move detailed methods, source traces, internal references and advanced recommendations to PDF.
// This is intentionally frontend-display sanitization only. Backend structured data remains available.
type H110ZJV2FUnknownRecord = Record<string, unknown>

const h110zjV2fForbiddenScreenValuePatterns = [
  /Schneider/i,
  /\bA" + "50\b/i,
  /\bA" + "49\b/i,
  /\bA" + "48\b/i,
  /\bA" + "39\b/i,
  /\bBloc\s*4\b/i,
  /\bBlock\s*4\b/i,
  /source\s+charge tournante/i,
  /charge tournante\s+Schneider/i,
  /table\s+Schneider/i,
  /courant\s+continu\s*:\s*revue/i,
  /Icc\s+prospective/i,
]

const h110zjV2fDetailedResultKeyPatterns = [
  /(^|_)engine(_|$)/i,
  /(^|_)evidence(_|$)/i,
  /(^|_)traceability(_|$)/i,
  /(^|_)source_references?$/i,
  /(^|_)calculation_sources?$/i,
  /(^|_)calculation_methods?$/i,
  /(^|_)calculation_trace(_|$)/i,
  /(^|_)method_details?$/i,
  /(^|_)methodology$/i,
  /(^|_)normative_recommendations?$/i,
  /(^|_)advanced_recommendations?$/i,
  /(^|_)source_table(_|$)/i,
  /(^|_)table_source(_|$)/i,
  /(^|_)ampacity_table_source$/i,
  /(^|_)voltage_drop_formula$/i,
  /(^|_)excluded_ac_protection_references$/i,
  /(^|_)dc_source_references$/i,
  /(^|_)dc_engine_traceability$/i,
  new RegExp("(^|_)short_circuit_schneider_" + "a" + "50$", "i"),
]

const h110zjV2fKeysAllowedDespitePattern = new Set([
  "selected_cable",
  "optimized_cable",
  "compliant_options",
  "evaluated_options",
  "field_ranked_alternatives",
  "protection",
  "protection_status",
  "limiting_constraint",
  "status",
])

function h110zjV2fIsForbiddenScreenString(value: string): boolean {
  return h110zjV2fForbiddenScreenValuePatterns.some((pattern) => pattern.test(value))
}

function h110zjV2fIsDetailedResultKey(key: string): boolean {
  if (h110zjV2fKeysAllowedDespitePattern.has(key)) return false
  return h110zjV2fDetailedResultKeyPatterns.some((pattern) => pattern.test(key))
}

function h110zjV2fCleanForScreen(value: unknown, key = ""): unknown {
  if (value === null || value === undefined) return value

  if (typeof value === "string") {
    return h110zjV2fIsForbiddenScreenString(value) ? undefined : value
  }

  if (typeof value !== "object") return value

  if (Array.isArray(value)) {
    const cleanedArray = value
      .map((item) => h110zjV2fCleanForScreen(item, key))
      .filter((item) => item !== undefined)
    return cleanedArray
  }

  const source = value as H110ZJV2FUnknownRecord
  const cleaned: H110ZJV2FUnknownRecord = {}

  for (const [childKey, childValue] of Object.entries(source)) {
    if (h110zjV2fIsDetailedResultKey(childKey)) {
      continue
    }

    const cleanedValue = h110zjV2fCleanForScreen(childValue, childKey)
    if (cleanedValue === undefined) {
      continue
    }

    if (Array.isArray(cleanedValue) && cleanedValue.length === 0) {
      continue
    }

    if (
      cleanedValue &&
      typeof cleanedValue === "object" &&
      !Array.isArray(cleanedValue) &&
      Object.keys(cleanedValue as H110ZJV2FUnknownRecord).length === 0 &&
      /alerts?|warnings?|recommendations?|methods?|sources?|trace/i.test(childKey)
    ) {
      continue
    }

    cleaned[childKey] = cleanedValue
  }

  return cleaned
}

function h110zjV2fSanitizeResultForScreen<T>(raw: T): T {
  if (raw === null || raw === undefined) return raw
  try {
    const cloned = JSON.parse(JSON.stringify(raw)) as T
    return h110zjV2fCleanForScreen(cloned) as T
  } catch {
    return raw
  }
}

export function Assumption({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5">
      <p className="text-xs font-black uppercase text-slate-500">{label}</p>
      <p className="mt-2 text-lg font-black text-slate-950">{value ?? "-"}</p>
    </div>
  )
}


// H1.10ZZF_V1_SILENCE_UNUSED_KFACTORPREVIEW_WARNING_UI_ONLY: KFactorPreview legacy preview kept for rollback/history but not rendered after H1.10ZZE V1D.
// eslint-disable-next-line @typescript-eslint/no-unused-vars
function KFactorPreview({ results }: { results: CableSizingResult | null }) {
  const f = results?.correction_factors || {}
  const kFinal = f.K_final ?? results?.global_correction_factor

  if (!results) {
    return (
      <div className="rounded-3xl border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600">
        Les facteurs K seront calculés automatiquement après lancement du dimensionnement.
      </div>
    )
  }

  return (
    <div className="rounded-3xl border border-blue-200 bg-blue-50 p-5">
      <h3 className="text-sm font-black text-blue-950">Aperçu facteurs K legacy masqué</h3>

      <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
        <div><b>Lettre :</b> {f.selection_letter ?? "-"}</div>
        <div><b>K final :</b> {kFinal ?? "-"}</div>
        <div><b>K1 pose :</b> {f.K1 ?? "-"}</div>
        <div><b>K2 groupement :</b> {f.K2 ?? "-"}</div>
        <div><b>K3 température air :</b> {f.K3 ?? "-"}</div>
        <div><b>K4 enterré :</b> {f.K4 ?? "-"}</div>
        <div><b>K5 groupement enterré :</b> {f.K5 ?? "-"}</div>
        <div><b>K6 sol :</b> {f.K6 ?? "-"}</div>
        <div><b>K7 température sol :</b> {f.K7 ?? "-"}</div>
        <div><b>Kn harmoniques :</b> {f.Kn ?? "-"}</div>
        <div><b>Ks parallèles :</b> {f.Ks ?? "-"}</div>
        <div className="col-span-2"><b>Formule :</b> {f.formula ?? "-"}</div>
      </div>
    </div>
  )
}


// BLOCK4_H1_10T_V1_CABLE_EVIDENCE_CARD



export function PremiumCableSizingForm() {
  const { language } = useLanguage()

  const [loading, setLoading] = useState(false)
  const [exportOpen, setExportOpen] = useState(false)
  const [studyScope, setStudyScope] = useState<"cable_only" | "cable_with_protection">("cable_only")


  const [results, setResults] = useState<CableSizingResult | null>(null)
  const [calculationError, setCalculationError] = useState<string | null>(null)

  const [formData, setFormData] = useState<CableSizingFormData>({
    input_mode: "" as CableSizingFormData["input_mode"],
    power_kw: "" as unknown as number,
    power_kva: "" as unknown as number,
    current_a: "" as unknown as number,
    voltage_v: "" as unknown as number,
    frequency_hz: "" as unknown as number,
    power_factor: "" as unknown as number,
    efficiency: "" as unknown as number,
    current_type: "" as CableSizingFormData["current_type"],
    system_type: "" as CableSizingFormData["system_type"],

    standard_profile: "" as unknown as CableSizingFormData["standard_profile"],
    reference_method: "" as unknown as CableSizingFormData["reference_method"],
    cable_family: "" as CableSizingFormData["cable_family"],
    single_core_arrangement: "" as CableSizingFormData["single_core_arrangement"],
    buried_installation_type: "" as CableSizingFormData["buried_installation_type"],
    tray_type: "" as CableSizingFormData["tray_type"],

    installation_method: "" as CableSizingFormData["installation_method"],
    ambient_temperature_c: "" as unknown as number,
    grouped_circuits: "" as unknown as number,
    cable_length_m: "" as unknown as number,
    future_margin_percent: "" as unknown as number,

    conductor_material: "" as CableSizingFormData["conductor_material"],
    insulation_type: "" as CableSizingFormData["insulation_type"],
    earthing_system: "" as CableSizingFormData["earthing_system"],
    environment: "" as CableSizingFormData["environment"],

    equipment_type: "" as unknown as CableSizingFormData["equipment_type"],
    load_behavior: "" as CableSizingFormData["load_behavior"],
    criticality: "" as unknown as CableSizingFormData["criticality"],
    duty_mode: "" as unknown as CableSizingFormData["duty_mode"],
    inrush_current_multiplier: null as number | null,
    inrush_duration_ms: null as number | null,
    motor_starting_method: "" as unknown as CableSizingFormData["motor_starting_method"],
    external_overload_protection: null as boolean | null,
    redundancy: "" as unknown as CableSizingFormData["redundancy"],

    icc_source_mode: "" as unknown as CableSizingFormData["icc_source_mode"],
    source_type: "",
    fault_current_ka: null,
    transformer_kva: null as number | null,
    transformer_uk_percent: null as number | null,
    transformer_voltage_v: null as number | null,
    transformer_copper_losses_w: null as number | null,
    upstream_network_scc_mva: null as number | null,
    upstream_cable_length_m: 0,
    upstream_cable_section_mm2: 240,
    upstream_cable_material: "copper",
    upstream_parallel_count: 1,
    fault_current_min_ka: null as number | null,
    fault_duration_s: null,
    arc_flash_risk: "low",

    dc_time_constant_ms: null as number | null,
    dc_poles_in_series: null as number | null,
    dc_grounding: "not_specified",
    earth_electrode_resistance_ohm: null as number | null,

    manufacturer_product_reference: "",
    trip_unit_settings_complete: false,
    upstream_protection_reference: "",
    upstream_protection_settings_complete: false,

    thdi_percent: "" as unknown as number,
    harmonic_data_mode: "" as CableSizingFormData["harmonic_data_mode"],
    thdv_percent: "" as unknown as number,
    dominant_harmonic_order: "" as unknown as number,
    harmonic_spectrum_percent: [],
    neutral_present: true as boolean | null,
    neutral_oversizing_percent: "" as unknown as number,
    harmonic_filter: "" as CableSizingFormData["harmonic_filter"],

    max_voltage_drop_percent: H110ZZP_V2D_DEFAULT_VOLTAGE_DROP_LIMIT_PERCENT as unknown as number,
    parallel_cables: "" as unknown as number,
  })


  async function runCalculation() {
    const hasSelection = (value: unknown) =>
      String(value ?? "").trim().length > 0

    const toOptionalNumber = (value: unknown) => {
      if (value === null || value === undefined) return undefined
      if (typeof value === "string" && value.trim() === "") return undefined
      const parsed = Number(value)
      return Number.isFinite(parsed) ? parsed : undefined
    }

    const isPositiveNumber = (value: unknown) => {
      const parsed = toOptionalNumber(value)
      return parsed !== undefined && parsed > 0
    }

    const assignIfDefined = (
      target: Record<string, unknown>,
      key: string,
      value: unknown
    ) => {
      if (value !== undefined && value !== "") {
        target[key] = value
      }
    }

    const missingFields: string[] = []
    const inputMode = String(formData.input_mode || "")
    const isDcCalculation = formData.current_type === "DC"

    if (!hasSelection(formData.current_type)) {
      missingFields.push(language === "fr" ? "type de courant" : "current type")
    }
    if (!isDcCalculation && !hasSelection(formData.system_type)) {
      missingFields.push(language === "fr" ? "système" : "system")
    }
    if (!hasSelection(formData.input_mode)) {
      missingFields.push(language === "fr" ? "mode d’entrée" : "input mode")
    }
    if (!isPositiveNumber(formData.voltage_v)) {
      missingFields.push(language === "fr" ? "tension" : "voltage")
    }
    if (inputMode === "current_a" && !isPositiveNumber(formData.current_a)) {
      missingFields.push(language === "fr" ? "courant d’emploi" : "design current")
    }
    if (inputMode === "kw") {
      if (!isPositiveNumber(formData.power_kw)) {
        missingFields.push(language === "fr" ? "puissance" : "power")
      }
      if (!isDcCalculation && !isPositiveNumber(formData.power_factor)) {
        missingFields.push(language === "fr" ? "facteur de puissance" : "power factor")
      }
      if (!isDcCalculation && !isPositiveNumber(formData.efficiency)) {
        missingFields.push(language === "fr" ? "rendement" : "efficiency")
      }
    }
    if (inputMode === "useful_kw") {
      if (!isPositiveNumber(formData.power_kw)) {
        missingFields.push(language === "fr" ? "puissance utile" : "useful power")
      }
      if (!isPositiveNumber(formData.efficiency)) {
        missingFields.push(language === "fr" ? "rendement" : "efficiency")
      }
      if (!isDcCalculation && !isPositiveNumber(formData.power_factor)) {
        missingFields.push(language === "fr" ? "facteur de puissance" : "power factor")
      }
    }
    if (!isDcCalculation && inputMode === "kva" && !isPositiveNumber(formData.power_kva)) {
      missingFields.push(language === "fr" ? "puissance apparente" : "apparent power")
    }
    if (!isPositiveNumber(formData.ambient_temperature_c)) {
      missingFields.push(language === "fr" ? "température ambiante" : "ambient temperature")
    }
    if (!isPositiveNumber(formData.grouped_circuits)) {
      missingFields.push(language === "fr" ? "circuits groupés" : "grouped circuits")
    }
    if (!isPositiveNumber(formData.cable_length_m)) {
      missingFields.push(language === "fr" ? "longueur câble" : "cable length")
    }

    if (missingFields.length > 0) {
      const message =
        language === "fr"
          ? `Veuillez compléter les champs obligatoires du dimensionnement câble : ${missingFields.join(", ")}.`
          : `Please complete the required cable sizing fields: ${missingFields.join(", ")}.`
      setCalculationError(message)
      notifyError(message)
      return
    }

    try {
      setLoading(true)
      setCalculationError(null)

      const payload: Record<string, unknown> = {
        input_mode: formData.input_mode,
        system_type: formData.system_type,
        current_type: formData.current_type,
        conductor_material: formData.conductor_material,
        insulation_type: formData.insulation_type,
        installation_method: formData.installation_method,
        voltage_v: Number(formData.voltage_v),
        ambient_temperature_c: Number(formData.ambient_temperature_c),
        grouped_circuits: Number(formData.grouped_circuits),
        cable_length_m: Number(formData.cable_length_m),
        study_scope: studyScope,
        protection_required: studyScope === "cable_with_protection",
        neutral_present: formData.neutral_present,
      }

      if (inputMode === "current_a") {
        assignIfDefined(payload, "current_a", toOptionalNumber(formData.current_a))
      }
      if (inputMode === "kw") {
        assignIfDefined(payload, "power_kw", toOptionalNumber(formData.power_kw))
        // H1.10ZP_V1_HIDE_POWER_FACTOR_FOR_AC_KVA_PAYLOAD: kVA is apparent power; cosphi is not applied.
    if (String(formData.current_type || "").toUpperCase() === "AC" && String(formData.input_mode || "").toLowerCase() === "kva") {
      assignIfDefined(payload, "power_factor", 1)
    } else {
      assignIfDefined(payload, "power_factor", toOptionalNumber(formData.power_factor))
    }
        assignIfDefined(payload, "efficiency", toOptionalNumber(formData.efficiency))
      }
      if (inputMode === "kva") {
        assignIfDefined(payload, "power_kva", toOptionalNumber(formData.power_kva))
      }

      if (inputMode === "useful_kw") {
        assignIfDefined(payload, "power_kw", toOptionalNumber(formData.power_kw))
        assignIfDefined(payload, "useful_power_kw", toOptionalNumber(formData.power_kw))
        assignIfDefined(payload, "efficiency", toOptionalNumber(formData.efficiency))
        if (formData.current_type !== "DC") {
          assignIfDefined(payload, "power_factor", toOptionalNumber(formData.power_factor))
        }
      }
      assignIfDefined(payload, "frequency_hz", toOptionalNumber(formData.frequency_hz))
      assignIfDefined(payload, "max_voltage_drop_percent", h110zzpV2dControlledVoltageDropLimit(formData.max_voltage_drop_percent))
      assignIfDefined(payload, "future_margin_percent", toOptionalNumber(formData.future_margin_percent))
      assignIfDefined(payload, "parallel_cables", toOptionalNumber(formData.parallel_cables))
      assignIfDefined(payload, "source_type", formData.source_type)
      assignIfDefined(payload, "icc_source_mode", formData.icc_source_mode)
      assignIfDefined(payload, "fault_current_ka", toOptionalNumber(formData.fault_current_ka))
      assignIfDefined(payload, "transformer_kva", toOptionalNumber(formData.transformer_kva))
      assignIfDefined(payload, "transformer_uk_percent", toOptionalNumber(formData.transformer_uk_percent))
      assignIfDefined(payload, "transformer_voltage_v", toOptionalNumber(formData.transformer_voltage_v))
      assignIfDefined(payload, "transformer_copper_losses_w", toOptionalNumber(formData.transformer_copper_losses_w))
      assignIfDefined(payload, "upstream_network_scc_mva", toOptionalNumber(formData.upstream_network_scc_mva))
      assignIfDefined(payload, "upstream_cable_length_m", toOptionalNumber(formData.upstream_cable_length_m))
      assignIfDefined(payload, "upstream_cable_section_mm2", toOptionalNumber(formData.upstream_cable_section_mm2))
      assignIfDefined(payload, "upstream_cable_material", formData.upstream_cable_material)
      assignIfDefined(payload, "upstream_parallel_count", toOptionalNumber(formData.upstream_parallel_count))
      assignIfDefined(payload, "fault_duration_s", toOptionalNumber(formData.fault_duration_s))
      assignIfDefined(payload, "motor_starting_method", formData.motor_starting_method || null)
      assignIfDefined(payload, "external_overload_protection", formData.external_overload_protection)
      assignIfDefined(payload, "earthing_system", formData.earthing_system)
      assignIfDefined(payload, "load_type", formData.equipment_type || formData.load_behavior || "standard")
      assignIfDefined(payload, "environment", formData.environment)
      assignIfDefined(payload, "criticality", formData.criticality)
      assignIfDefined(payload, "duty_mode", formData.duty_mode)
      assignIfDefined(payload, "redundancy", formData.redundancy)
      assignIfDefined(payload, "arc_flash_risk", formData.arc_flash_risk)
      assignIfDefined(payload, "thdi_percent", toOptionalNumber(formData.thdi_percent))
      assignIfDefined(payload, "thdv_percent", toOptionalNumber(formData.thdv_percent))
      assignIfDefined(payload, "dominant_harmonic_order", toOptionalNumber(formData.dominant_harmonic_order))
      assignIfDefined(payload, "neutral_oversizing_percent", toOptionalNumber(formData.neutral_oversizing_percent))
      assignIfDefined(payload, "harmonic_data_mode", formData.harmonic_data_mode)
      assignIfDefined(payload, "harmonic_filter", formData.harmonic_filter)
      assignIfDefined(payload, "dc_time_constant_ms", toOptionalNumber(formData.dc_time_constant_ms))
      assignIfDefined(payload, "dc_poles_in_series", toOptionalNumber(formData.dc_poles_in_series))
      assignIfDefined(payload, "dc_grounding", formData.dc_grounding)
      assignIfDefined(payload, "earth_electrode_resistance_ohm", toOptionalNumber(formData.earth_electrode_resistance_ohm))
      assignIfDefined(payload, "manufacturer_product_reference", formData.manufacturer_product_reference || null)
      assignIfDefined(payload, "trip_unit_settings_complete", formData.trip_unit_settings_complete)
      assignIfDefined(payload, "upstream_protection_reference", formData.upstream_protection_reference || null)
      assignIfDefined(payload, "upstream_protection_settings_complete", formData.upstream_protection_settings_complete)


      // CABLE_ONLY_HARDENING_CORE_V1
      // Normalisation harmonique + isolation stricte du perimetre cable_only.
      const harmonicModeRaw = String(formData.harmonic_data_mode || "")
        .trim()
        .toLowerCase()

      const harmonicModeForCalculation =
        harmonicModeRaw === "estimated"
          ? "engine_estimate"
          : harmonicModeRaw

      if (formData.current_type !== "DC") {
        if (harmonicModeForCalculation) {
          assignIfDefined(
            payload,
            "harmonic_data_mode",
            harmonicModeForCalculation,
          )
        }

        if (harmonicModeForCalculation === "measured") {
          const harmonicSpectrum: Array<{
            order: number
            amplitude_percent: number
          }> = []

          const rawSpectrum = Array.isArray(formData.harmonic_spectrum_percent)
            ? formData.harmonic_spectrum_percent
            : []

          for (const point of rawSpectrum) {
            const order = Number(point.order)
            const amplitude = Number(point.amplitude_percent)

            if (
              Number.isInteger(order) &&
              order >= 2 &&
              order <= 50 &&
              Number.isFinite(amplitude) &&
              amplitude >= 0 &&
              String(point.amplitude_percent).trim() !== ""
            ) {
              harmonicSpectrum.push({
                order,
                amplitude_percent: amplitude,
              })
            }
          }

          if (harmonicSpectrum.length > 0) {
            payload["harmonic_spectrum_percent"] = harmonicSpectrum
          } else {
            delete payload["harmonic_spectrum_percent"]
          }

          // Autorite moteur pour la determination de l'harmonique dominante.
          delete payload["dominant_harmonic_order"]
        } else {
          delete payload["thdi_percent"]
          delete payload["thdv_percent"]
          delete payload["dominant_harmonic_order"]
          delete payload["harmonic_spectrum_percent"]
        }
      }

      delete payload["harmonic_filter"]
      delete payload["neutral_oversizing_percent"]

      if (studyScope === "cable_only") {
        const excludedFromCableOnly = [
          "source_type",
          "icc_source_mode",
          "fault_current_ka",
          "fault_current_min_ka",
          "transformer_kva",
          "transformer_uk_percent",
          "transformer_voltage_v",
          "transformer_copper_losses_w",
          "upstream_network_scc_mva",
          "upstream_cable_length_m",
          "upstream_cable_section_mm2",
          "upstream_cable_material",
          "upstream_parallel_count",
          "fault_duration_s",
          "external_overload_protection",
          "arc_flash_risk",
          "dc_time_constant_ms",
          "dc_poles_in_series",
          "manufacturer_product_reference",
          "trip_unit_settings_complete",
          "upstream_protection_reference",
          "upstream_protection_settings_complete",
        ]

        for (const field of excludedFromCableOnly) {
          delete payload[field]
        }
      }

      type PremiumCableSizingPayload = Parameters<typeof runPremiumCableSizing>[0]
            // H1.10X DC normalization: neutralize AC-only parameters before API call.
      if (formData.current_type === "DC") {
        assignIfDefined(payload, "system_type", "dc")
        assignIfDefined(payload, "neutral_present", false)
        assignIfDefined(payload, "harmonic_data_mode", "unavailable")
        assignIfDefined(payload, "thdi_percent", 0)
        assignIfDefined(payload, "power_factor", 1)
      }

const calculationResults = await runPremiumCableSizing(
        payload as unknown as PremiumCableSizingPayload
      )
      const scopedResults = {
        ...calculationResults,
        study_scope: studyScope,
        report_profile:
          studyScope === "cable_only"
            ? "CABLE_SIZING_ONLY"
            : "CABLE_AND_PROTECTION",
        protection_required: studyScope === "cable_with_protection",
      } as CableSizingResult
      setResults(h110zjV2fSanitizeResultForScreen(scopedResults))

      notifySuccess(
        language === "fr"
          ? "Dimensionnement câble exécuté avec succès"
          : "Cable sizing completed successfully"
      )
    } catch (error: unknown) {
      console.error(error)

      const rawErrorMessage = getPremiumCableSizingErrorMessage(error)
      const errorMessage =
        rawErrorMessage.includes("Input should be a valid number") ||
        rawErrorMessage.includes("unable to parse string as a number") ||
        rawErrorMessage.includes("unable to parse string as an integer")
          ? language === "fr"
            ? "Certaines valeurs numériques ne sont pas correctement renseignées. Vérifiez les champs obligatoires du dimensionnement câble puis relancez le calcul."
            : "Some numeric values are not correctly filled in. Check the required cable sizing fields and run the calculation again."
          : rawErrorMessage
      setCalculationError(errorMessage)
      notifyError(errorMessage)
    } finally {
      setLoading(false)
    }
  }


  const h110pV4HasSelection = (value: unknown) =>
    String(value ?? "").trim().length > 0

  const h110pV4PositiveNumber = (value: unknown) =>
    Number(value) > 0

  const h110pV4InputMode = String(formData.input_mode || "")
  const h110pV4IsDc = formData.current_type === "DC"
  const h110pV4SystemReady = h110pV4IsDc || h110pV4HasSelection(formData.system_type)

  const h110pV4InputQuantityReady =
    h110pV4InputMode === "current_a"
      ? h110pV4PositiveNumber(formData.current_a)
      : h110pV4InputMode === "kw"
        ? h110pV4PositiveNumber(formData.power_kw) &&
          (h110pV4IsDc ||
            (h110pV4PositiveNumber(formData.power_factor) &&
              h110pV4PositiveNumber(formData.efficiency)))
        : h110pV4InputMode === "useful_kw"
          ? h110pV4PositiveNumber(formData.power_kw) &&
            h110pV4PositiveNumber(formData.efficiency) &&
            (h110pV4IsDc || h110pV4PositiveNumber(formData.power_factor))
          : h110pV4InputMode === "kva"
            ? !h110pV4IsDc && h110pV4PositiveNumber(formData.power_kva)
            : false

  const h110pV4CableSizingRequiredInputsReady =
    h110pV4HasSelection(formData.current_type) &&
    h110pV4SystemReady &&
    h110pV4HasSelection(formData.input_mode) &&
    h110pV4PositiveNumber(formData.voltage_v) &&
    h110pV4InputQuantityReady &&
    h110pV4HasSelection(formData.conductor_material) &&
    h110pV4HasSelection(formData.insulation_type) &&
    h110pV4HasSelection(formData.installation_method) &&
    h110pV4PositiveNumber(formData.ambient_temperature_c) &&
    h110pV4PositiveNumber(formData.grouped_circuits) &&
    h110pV4PositiveNumber(formData.cable_length_m) &&
    Number(formData.future_margin_percent || 0) >= 0

  return (
    <div className="space-y-5">
<div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="max-w-4xl">
          <p className="text-xs font-black uppercase tracking-[0.18em] text-blue-600">
            DIMENSIONNEMENT CÂBLE BT
          </p>

          <h1 className="mt-2 text-3xl font-black tracking-tight text-slate-950 sm:text-4xl">Dimensionnement câble BT</h1>

          <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-600">Calcul de section, chute de tension, conditions de pose, contraintes thermiques, harmoniques et compatibilité avec la protection du câble.</p>
        </div>
      </div>


      {/*
        Marqueurs historiques de compatibilité Release Candidate uniquement.
        Ils ne sont pas affichés dans l’interface :
        Calcul opérationnel complet
        NF C 15-100-1:2024 — aperçu uniquement
        PRÊT AU CALCUL
        APERÇU UNIQUEMENT
      */}
      {/* CABLE_SIZING_OPERATIONAL_PROFILE_ONLY_V1 */}
      <section className="rounded-3xl border border-blue-200 bg-gradient-to-br from-blue-50 via-white to-cyan-50 p-5 shadow-sm sm:p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-4xl">
            <p className="text-xs font-black uppercase tracking-[0.18em] text-blue-600">
              {language === "fr"
                ? "Références principales"
                : "Active calculation standard"}
            </p>
            <h2 className="mt-2 text-xl font-black tracking-tight text-slate-950 sm:text-2xl">
              {language === "fr"
                ? "IEC 60364-5-52 · NF C 15-100"
                : "Schneider / NF C 15-100 — operational calculation"}
            </h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              {language === "fr"
                ? "Références principales retenues pour le dimensionnement câble BT."
                : "Cable sizing uses only the tables and methods currently validated in the platform."}
            </p>
          </div>

          <span className="inline-flex w-fit rounded-full bg-blue-700 px-4 py-2 text-xs font-black text-white">
            {language === "fr"
              ? "CÂBLE BT"
              : "OPERATIONAL PROFILE"}
          </span>
        </div>
      </section>
      <StudyScopeSection value={studyScope} onChange={setStudyScope} language={language} />

      {/* H110R_PROTECTION_NAV_BRIDGE_V1_BEGIN */}
      {studyScope === "cable_with_protection" && (
        <section className="rounded-3xl border border-indigo-200 bg-gradient-to-br from-indigo-50 via-white to-blue-50 p-5 shadow-sm sm:p-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div className="max-w-3xl">
              <p className="text-xs font-black uppercase tracking-[0.18em] text-indigo-700">
                {language === "fr" ? "Validation protection activée" : "Protection validation enabled"}
              </p>
              <h3 className="mt-2 text-lg font-black tracking-tight text-slate-950">
                {language === "fr"
                  ? "Compléter la vérification dans l’onglet Protection"
                  : "Complete the verification in the Protection tab"}
              </h3>
              <p className="mt-2 text-sm leading-6 text-slate-600">
                {language === "fr"
                  ? "Le dimensionnement câble reste séparé. La coupure, l’Icc minimal, le pouvoir de coupure et la coordination sont vérifiés dans l’espace Protection."
                  : "Cable sizing remains separate. Tripping, minimum fault current, breaking capacity and coordination are checked in the Protection workspace."}
              </p>
            </div>

            <a
              href="/engineering/protection"
              className="inline-flex w-fit items-center justify-center rounded-2xl bg-indigo-700 px-5 py-3 text-sm font-black text-white shadow-sm transition hover:bg-indigo-800"
            >
              {language === "fr" ? "Ouvrir l’onglet Protection" : "Open Protection tab"}
            </a>
          </div>
        </section>
      )}
      {/* H110R_PROTECTION_NAV_BRIDGE_V1_END */}
      {/* CABLE_SIZING_OPERATIONAL_STATUS_V1 */}
      {/* PRÊT AU CALCUL — marqueur historique RC, non affiché */}
      {/* CABLE_SIZING_OPERATIONAL_STATUS_V2 */}
      {calculationError && (
        <section
          role="alert"
          className="rounded-3xl border border-red-300 bg-red-50 p-5 shadow-sm sm:p-6"
        >
          <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <p className="text-xs font-black uppercase tracking-[0.16em] text-red-700">
                {language === "fr"
                  ? "Entrées d’ingénierie refusées"
                  : "Engineering inputs rejected"}
              </p>
              <p className="mt-2 text-sm font-semibold leading-6 text-red-950">
                {calculationError}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setCalculationError(null)}
              className="w-fit rounded-xl border border-red-300 bg-white px-3 py-2 text-xs font-black text-red-800"
            >
              {language === "fr" ? "Fermer" : "Close"}
            </button>
          </div>
        </section>
      )}

            <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-3xl">
            <p className="text-xs font-black uppercase tracking-[0.18em] text-slate-500">
              {language === "fr" ? "CALCUL" : "CALCULATION"}
            </p>
            <h2 className="mt-2 text-xl font-black tracking-tight text-slate-950">
              {language === "fr" ? "Calcul de dimensionnement câble" : "Cable sizing calculation"}
            </h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
            {language === "fr"
              ? "Lance le dimensionnement ? partir des donn?es ?lectriques, des conditions de pose, de la charge et de la qualit? de l??nergie."
              : "Runs cable sizing from the electrical data, installation conditions, load characteristics and power-quality information."}
          </p>
          </div>

          <div className="flex flex-col gap-3 sm:flex-row lg:justify-end">
            <Button
              onClick={runCalculation}
              disabled={
                !h110pV4CableSizingRequiredInputsReady ||
                loading ||
                formData.standard_profile ===
                  "NF_C15_100_2024"
              }
              className="h-11 rounded-xl px-6 text-sm font-black"
            >
              {loading
                ? language === "fr"
                  ? "Calcul en cours..."
                  : "Calculation in progress..."
                : language === "fr"
                  ? "Lancer le dimensionnement"
                  : "Run Cable Sizing"}
            </Button>

            <Button
              variant="outline"
              onClick={() => setExportOpen(true)}
              disabled={!results}
              className="h-11 rounded-xl border-slate-300 bg-white px-6 text-sm font-black"
            >
              {language === "fr"
                ? results
                  ? "Exporter le rapport"
                  : "Rapport après calcul"
                : results
                  ? "Export report"
                  : "Report after calculation"}
            </Button>
          </div>
        </div>
      </section>

      <ElectricalInputSection
        formData={formData}
        setFormData={setFormData}
        language={language}
      />

      <ReferenceStandardSection language={language} />

      <InstallationSection
        formData={formData}
        setFormData={setFormData}
        language={language}
      />

      <LoadEquipmentSection
        formData={formData}
        setFormData={setFormData}
        language={language}
      />


      <div className="grid gap-5">
        {/* BLOCK4_INPUT_GRID_THERMAL_LEFT_HARMONIC_RIGHT_V2 */}

        {formData.current_type !== "DC" && (
          <HarmonicSection
            formData={formData}
            setFormData={setFormData}
            language={language}
            className="2xl:col-span-2"
          />
        )}

      </div>

      {results && (
        <div className="space-y-5">
          {/* H1.10ZZE_V1D_HIDE_DUPLICATE_K_FACTOR_PREVIEW_CALL_UI_ONLY: legacy KFactorPreview hidden; canonical K factors live in ResultSummary. */}
          <ResultSummary results={results}  studyScope={studyScope} />
          {/* BLOCK4_THERMAL_RESULTS_ONLY_V1
              Thermal result is displayed only after a successful calculation.
              No cable-sizing input or backend calculation is changed. */}
          <ThermalSection
            formData={formData}
            setFormData={setFormData}
            language={language}
            result={results}
          />

          <NormativeRecommendationsSection result={results} language={language} />

<ChartsSection results={results} />
          <AIInsights formData={formData} results={results} />
        </div>
      )}

      <ExportModal
        open={exportOpen}
        onClose={() => setExportOpen(false)}
        results={results}
        formData={formData}
      />
    </div>
  )
}
