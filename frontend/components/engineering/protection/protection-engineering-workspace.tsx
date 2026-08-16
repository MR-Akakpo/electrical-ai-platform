"use client"

import { useMemo, useState } from "react"
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  CircuitBoard,
  Gauge,
  Loader2,
  Network,
  RefreshCw,
  ShieldCheck,
  SlidersHorizontal,
  Zap,
} from "lucide-react"

import { runProtectionEngineeringAnalysis } from "@/services/api/protection-engineering"
import { ProtectionSourceIccCard } from "@/components/engineering/protection/protection-source-icc-card"
import type {
  FunctionalAssessment,
  ProtectionEngineering,
  SelectivityAssessment,
} from "@/types/cable-sizing-ui"
import type {
  ProtectionDeviceType,
  ProtectionEngineeringAnalysisRequest,
  ProtectionEngineeringAnalysisResponse,
  ProtectionMotorCoordinationType,
  ProtectionMotorUtilizationCategory,
  ProtectionPowerElectronicSourceTopology,
  ProtectionResidualCurrentDeviceType,
  ProtectionSelectivityEvidenceType,
  ProtectionTripFunctionProfile,
} from "@/types/protection-engineering"

import { ProtectionThermalFaultCard } from "@/components/engineering/protection/protection-thermal-fault-card"

type FormState = {
  currentType: "AC" | "DC"
  systemType: "three_phase" | "single_phase" | "dc"
  voltageV: number
  frequencyHz: number
  currentA: number
  correctedAmpacityA: number
  loadType: string
  protectionType: ProtectionDeviceType
  ratedCurrentA: number
  breakingCapacityKa: number
  faultCurrentMaxKa: number
  faultCurrentMinKa: number
  faultDurationS: number
  inrushMultiplier: number
  inrushDurationMs: number
  sourceType: string
  earthingSystem: string
  environment: string
  criticality: string
  dutyMode: string
  redundancy: string
  thdiPercent: number
  neutralPresent: boolean
  neutralOversizingPercent: number
  motorStartingMethod: string
  externalOverloadProtection: boolean
  motorCoordinationEvidenceComplete: boolean
  motorCoordinationType:
    ProtectionMotorCoordinationType
  motorContactorReference: string
  motorContactorUtilizationCategory:
    ProtectionMotorUtilizationCategory
  motorContactorOperationalCurrentA: number
  motorOverloadDeviceReference: string
  motorOverloadSettingA: number
  motorScpdReference: string
  motorScpdRatedCurrentA: number
  motorCoordinationEvidenceReference: string
  motorCoordinationFaultLevelKa: number
  transformerProtectionEvidenceComplete: boolean
  transformerReference: string
  transformerRatedPowerKva: number
  transformerPrimaryVoltageV: number
  transformerSecondaryVoltageV: number
  transformerVectorGroup: string
  transformerImpedancePercent: number
  transformerInrushMultiplier: number
  transformerInrushDurationMs: number
  transformerProtectionEvidenceReference: string
  transformerProtectionFaultLevelKa: number
  generatorProtectionEvidenceComplete: boolean
  generatorReference: string
  generatorRatedPowerKva: number
  generatorRatedVoltageV: number
  generatorSubtransientFaultCurrentKa: number
  generatorSubtransientDurationMs: number
  generatorTransientFaultCurrentKa: number
  generatorTransientDurationMs: number
  generatorSteadyFaultCurrentKa: number
  generatorDecrementCurveReference: string
  generatorProtectionEvidenceReference: string
  generatorProtectionFaultLevelKa: number
  generatorDeclaredClearingTimeS: number
  powerElectronicSourceEvidenceComplete: boolean
  powerElectronicSourceReference: string
  powerElectronicSourceTopology:
    ProtectionPowerElectronicSourceTopology
  powerElectronicRatedPowerKva: number
  powerElectronicRatedVoltageV: number
  powerElectronicCurrentLimitA: number
  powerElectronicCurrentLimitDurationMs: number
  powerElectronicProtectionTripCurrentA: number
  powerElectronicBypassAvailable: boolean
  powerElectronicBypassFaultLevelKa: number
  powerElectronicBypassProtectionReference: string
  powerElectronicProtectionEvidenceReference: string
  powerElectronicDeclaredClearingTimeS: number
  earthElectrodeResistanceOhm: number
  residualCurrentProtectionPresent: boolean
  residualCurrentSettingsComplete: boolean
  residualCurrentDeviceType:
    ProtectionResidualCurrentDeviceType
  residualOperatingCurrentMa: number
  residualDeviceReference: string
  residualEvidenceReference: string
  residualDeclaredOperatingTimeS: number
  touchVoltageLimitV: number
  manufacturerProductReference: string
  tripUnitSettingsComplete: boolean
  tripUnitModelReference: string
  tripCurveEvidenceReference: string
  tripFunctionProfile: ProtectionTripFunctionProfile
  longTimePickupA: number
  longTimeDelayS: number
  shortTimePickupA: number
  shortTimeDelayS: number
  instantaneousPickupA: number
  groundFaultPickupA: number
  groundFaultDelayS: number
  declaredMaxClearingTimeS: number
  upstreamProtectionReference: string
  upstreamProtectionSettingsComplete: boolean
  upstreamRatedCurrentA: number
  selectivityEvidenceType:
    ProtectionSelectivityEvidenceType
  selectivityEvidenceReference: string
  selectivityLimitKa: number
  backupCascadingEvidenceReference: string
  backupCascadingLimitKa: number
  dcTimeConstantMs: number
  dcPolesInSeries: number
  dcGrounding: string
}

type AssessmentEntry = [
  string,
  FunctionalAssessment | SelectivityAssessment | undefined,
]

type OverloadAssessment = NonNullable<
  ProtectionEngineering["overload_check"]
> & {
  status?: string
  ib_a?: number
  in_a?: number
  iz_a?: number
}

type CoordinationAssessment = SelectivityAssessment & {
  status?: string
  contract_version?: string
  selectivity_status?: string
  backup_cascading_status?: string
  selectivity_claimed?: boolean
  partial_selectivity_claimed?: boolean
  backup_cascading_claimed?: boolean
  rating_hierarchy_ok?: boolean | null
  downstream_rated_current_a?: number | null
  upstream_rated_current_a?: number | null
  fault_current_max_ka?: number | null
  selectivity_evidence?: {
    evidence_type?: string
    reference?: string | null
    declared_limit_ka?: number | null
    covers_installation_fault_level?: boolean | null
  }
  backup_cascading_evidence?: {
    reference?: string | null
    declared_limit_ka?: number | null
    covers_installation_fault_level?: boolean | null
  }
  decision_policy?: string
}

type MotorCoordinationAssessment =
  FunctionalAssessment & {
    status?: string
    contract_version?: string
    coordination_type?: string
    utilization_category?: string
    required_standard?: string | null
    references?: {
      contactor?: string | null
      overload_device?: string | null
      scpd?: string | null
      coordination_evidence?: string | null
    }
    ratings?: {
      design_current_a?: number | null
      contactor_operational_current_a?: number | null
      overload_setting_a?: number | null
      scpd_rated_current_a?: number | null
      installation_fault_current_max_ka?: number | null
      declared_coordination_fault_level_ka?: number | null
    }
    checks?: Record<string, boolean | null>
    failed_checks?: string[]
    decision_policy?: string
  }

type ResidualCurrentAssessment =
  FunctionalAssessment & {
    status?: string
    contract_version?: string
    recommended_waveform_class?: string | null
    declared_waveform_class?: string | null
    required_for_tt?: boolean
    device?: {
      reference?: string | null
      type?: string | null
      rated_residual_current_ma?: number | null
      evidence_reference?: string | null
      declared_operating_time_s?: number | null
    }
    earthing_context?: {
      earthing_system?: string | null
      earth_electrode_resistance_ohm?: number | null
      touch_voltage_limit_v?: number | null
      prospective_touch_voltage_v?: number | null
      maximum_residual_current_ma?: number | null
    }
    time_context?: {
      design_disconnection_time_s?: number | null
      declared_operating_time_s?: number | null
    }
    checks?: Record<string, boolean | null>
    failed_checks?: string[]
    decision_policy?: string
  }

type TripUnitSettingsAssessment =
  FunctionalAssessment & {
    status?: string
    contract_version?: string
    profile?: string
    references?: {
      device?: string | null
      trip_unit?: string | null
      curve_evidence?: string | null
    }
    settings?: {
      long_time_pickup_a?: number | null
      long_time_delay_s?: number | null
      short_time_pickup_a?: number | null
      short_time_delay_s?: number | null
      instantaneous_pickup_a?: number | null
      ground_fault_pickup_a?: number | null
      ground_fault_delay_s?: number | null
      declared_max_clearing_time_s?: number | null
    }
    calculated_context?: {
      fault_current_min_a?: number | null
      inrush_peak_a?: number | null
      fault_pickup_threshold_a?: number | null
      design_fault_duration_s?: number | null | null
    }
    checks?: Record<string, boolean | null>
    decision_policy?: string
  }

const initialForm: FormState = {
  currentType: "AC",
  systemType: "three_phase",
  voltageV: 400,
  frequencyHz: 50,
  currentA: 125,
  correctedAmpacityA: 190,
  loadType: "general_distribution",
  protectionType: "MCCB",
  ratedCurrentA: 160,
  breakingCapacityKa: 36,
  faultCurrentMaxKa: 15,
  faultCurrentMinKa: 2.5,
  faultDurationS: 0.2,
  inrushMultiplier: 3,
  inrushDurationMs: 20,
  sourceType: "transformer",
  earthingSystem: "TN-S",
  environment: "industrial",
  criticality: "standard",
  dutyMode: "continuous",
  redundancy: "none",
  thdiPercent: 5,
  neutralPresent: true,
  neutralOversizingPercent: 0,
  motorStartingMethod: "",
  externalOverloadProtection: false,
  motorCoordinationEvidenceComplete: false,
  motorCoordinationType: "NONE",
  motorContactorReference: "",
  motorContactorUtilizationCategory: "AC_3",
  motorContactorOperationalCurrentA: 150,
  motorOverloadDeviceReference: "",
  motorOverloadSettingA: 125,
  motorScpdReference: "",
  motorScpdRatedCurrentA: 160,
  motorCoordinationEvidenceReference: "",
  motorCoordinationFaultLevelKa: 25,
  transformerProtectionEvidenceComplete: false,
  transformerReference: "",
  transformerRatedPowerKva: 1000,
  transformerPrimaryVoltageV: 20000,
  transformerSecondaryVoltageV: 400,
  transformerVectorGroup: "Dyn11",
  transformerImpedancePercent: 6,
  transformerInrushMultiplier: 10,
  transformerInrushDurationMs: 200,
  transformerProtectionEvidenceReference: "",
  transformerProtectionFaultLevelKa: 25,
  generatorProtectionEvidenceComplete: false,
  generatorReference: "",
  generatorRatedPowerKva: 1000,
  generatorRatedVoltageV: 400,
  generatorSubtransientFaultCurrentKa: 18,
  generatorSubtransientDurationMs: 20,
  generatorTransientFaultCurrentKa: 8,
  generatorTransientDurationMs: 150,
  generatorSteadyFaultCurrentKa: 3,
  generatorDecrementCurveReference: "",
  generatorProtectionEvidenceReference: "",
  generatorProtectionFaultLevelKa: 25,
  generatorDeclaredClearingTimeS: 0.15,
  powerElectronicSourceEvidenceComplete: false,
  powerElectronicSourceReference: "",
  powerElectronicSourceTopology:
    "ONLINE_DOUBLE_CONVERSION",
  powerElectronicRatedPowerKva: 500,
  powerElectronicRatedVoltageV: 400,
  powerElectronicCurrentLimitA: 900,
  powerElectronicCurrentLimitDurationMs: 200,
  powerElectronicProtectionTripCurrentA: 750,
  powerElectronicBypassAvailable: true,
  powerElectronicBypassFaultLevelKa: 25,
  powerElectronicBypassProtectionReference: "",
  powerElectronicProtectionEvidenceReference: "",
  powerElectronicDeclaredClearingTimeS: 0.15,
  earthElectrodeResistanceOhm: 10,
  residualCurrentProtectionPresent: false,
  residualCurrentSettingsComplete: false,
  residualCurrentDeviceType: "A",
  residualOperatingCurrentMa: 300,
  residualDeviceReference: "",
  residualEvidenceReference: "",
  residualDeclaredOperatingTimeS: 0.15,
  touchVoltageLimitV: 50,
  manufacturerProductReference: "",
  tripUnitSettingsComplete: false,
  tripUnitModelReference: "",
  tripCurveEvidenceReference: "",
  tripFunctionProfile: "NONE",
  longTimePickupA: 140,
  longTimeDelayS: 10,
  shortTimePickupA: 750,
  shortTimeDelayS: 0.1,
  instantaneousPickupA: 2000,
  groundFaultPickupA: 400,
  groundFaultDelayS: 0.1,
  declaredMaxClearingTimeS: 0.15,
  upstreamProtectionReference: "",
  upstreamProtectionSettingsComplete: false,
  upstreamRatedCurrentA: 250,
  selectivityEvidenceType: "NONE",
  selectivityEvidenceReference: "",
  selectivityLimitKa: 25,
  backupCascadingEvidenceReference: "",
  backupCascadingLimitKa: 36,
  dcTimeConstantMs: 15,
  dcPolesInSeries: 2,
  dcGrounding: "floating",
}

const statusLabels: Record<string, string> = {
  VERIFIED: "Vérifié",
  NON_COMPLIANT: "Non conforme",
  NOT_VERIFIED: "Non vérifié",
  INSUFFICIENT_DATA: "Données insuffisantes",
  MANUFACTURER_DATA_REQUIRED: "Données constructeur requises",
  ENGINEERING_REVIEW_REQUIRED: "Revue d’ingénierie requise",
  OUT_OF_SCOPE: "Hors domaine",
  NOT_APPLICABLE: "Non applicable",
  COMPLIANT_WITH_MANUFACTURER_CONFIRMATION: "Confirmation constructeur requise",
  MANUFACTURER_TABLE_REQUIRED: "Table constructeur requise",
  MANUFACTURER_COORDINATION_TABLE_REQUIRED: "Table de coordination requise",
  PRELIMINARY_CONSTRAINTS_ONLY: "Contraintes préliminaires",
  STANDARD_SOURCE_MODEL: "Modèle de source standard",
  SOURCE_ENVELOPE_VERIFIED_FROM_DECLARED_MANUFACTURER_EVIDENCE:
    "Enveloppe de source vérifiée par preuve constructeur",
  MANUFACTURER_GENERATOR_DATA_REQUIRED:
    "Données constructeur du groupe requises",
  MANUFACTURER_POWER_ELECTRONIC_DATA_REQUIRED:
    "Données constructeur UPS / convertisseur requises",
  APPLICATION_GUIDANCE_ONLY: "Orientation selon l’application",
  DC_APPLICATION_DATA_AVAILABLE: "Données DC disponibles",
  VERIFIED_FROM_DECLARED_MANUFACTURER_EVIDENCE:
    "Vérifié par preuves constructeur déclarées",
  TOTAL_SELECTIVITY_VERIFIED_FROM_DECLARED_MANUFACTURER_EVIDENCE:
    "Sélectivité totale vérifiée par preuve déclarée",
  SELECTIVITY_VERIFIED_FOR_INSTALLATION_BY_DECLARED_MANUFACTURER_LIMIT:
    "Sélectivité vérifiée au niveau de défaut du projet",
  PARTIAL_SELECTIVITY_ONLY_BELOW_INSTALLATION_FAULT_LEVEL:
    "Sélectivité partielle insuffisante au niveau de défaut",
  BACKUP_CASCADING_VERIFIED_FROM_DECLARED_MANUFACTURER_EVIDENCE:
    "Filiation vérifiée par preuve constructeur déclarée",
  BACKUP_CASCADING_LIMIT_BELOW_INSTALLATION_FAULT_LEVEL:
    "Limite de filiation inférieure au courant de défaut",
}

const assessmentLabels: Record<string, string> = {
  overload: "Surcharge",
  breaking_capacity: "Pouvoir de coupure",
  magnetic_or_short_time_trip: "Déclenchement magnétique / court retard",
  earth_fault: "Défaut à la terre",
  residual_current: "Protection différentielle",
  neutral_harmonics: "Neutre et harmoniques",
  source_behaviour: "Comportement de la source",
  voltage_frequency_scope: "Tension et fréquence",
  service_context: "Contexte de service",
  dc_application: "Application DC",
  motor_coordination: "Coordination moteur",
  transformer_protection: "Protection source électrique",
  generator_protection: "Protection groupe électrogène",
  power_electronic_source: "Source UPS / convertisseur",
  trip_unit_settings: "Réglages du déclencheur",
  selectivity_and_backup: "Sélectivité et filiation",
}

function humanStatus(value: unknown) {
  const status = String(value || "NOT_VERIFIED").toUpperCase()
  return statusLabels[status] || status.replaceAll("_", " ")
}

function statusClass(value: unknown) {
  const status = String(value || "NOT_VERIFIED").toUpperCase()

  if (status === "VERIFIED") {
    return "border-emerald-200 bg-emerald-50 text-emerald-950"
  }

  if (status === "NON_COMPLIANT") {
    return "border-rose-200 bg-rose-50 text-rose-950"
  }

  if (
    status === "MANUFACTURER_DATA_REQUIRED" ||
    status === "MANUFACTURER_POWER_ELECTRONIC_DATA_REQUIRED" ||
    status === "INSUFFICIENT_DATA"
  ) {
    return "border-amber-200 bg-amber-50 text-amber-950"
  }

  return "border-violet-200 bg-violet-50 text-violet-950"
}

function numberOrNull(value: string) {
  if (value.trim() === "") return null
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : null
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
      <span className="text-sm font-bold text-slate-700">{label}</span>
      <div className="relative">
        <input
          type="number"
          value={value}
          min={min}
          step={step}
          onChange={(event) => {
            const parsed = numberOrNull(event.target.value)
            if (parsed !== null) onChange(parsed)
          }}
          className="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 pr-16 text-sm font-semibold text-slate-900 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
        />
        <span className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-xs font-black text-slate-400">
          {unit}
        </span>
      </div>
    </label>
  )
}

function SelectField({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: string
  options: Array<{ value: string; label: string }>
  onChange: (value: string) => void
}) {
  return (
    <label className="space-y-2">
      <span className="text-sm font-bold text-slate-700">{label}</span>
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-900 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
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
  placeholder?: string
  onChange: (value: string) => void
}) {
  return (
    <label className="space-y-2">
      <span className="text-sm font-bold text-slate-700">
        {label}
      </span>
      <input
        value={value}
        onChange={(event) =>
          onChange(event.target.value)
        }
        placeholder={placeholder}
        className="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-900 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
      />
    </label>
  )
}

function BooleanField({
  label,
  checked,
  onChange,
}: {
  label: string
  checked: boolean
  onChange: (checked: boolean) => void
}) {
  return (
    <label className="flex min-h-12 items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3">
      <span className="text-sm font-bold text-slate-700">{label}</span>
      <input
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="h-5 w-5 rounded border-slate-300 text-blue-600"
      />
    </label>
  )
}

function AssessmentCard({
  code,
  assessment,
}: {
  code: string
  assessment: FunctionalAssessment | SelectivityAssessment | undefined
}) {
  const status = assessment?.status || "NOT_ASSESSED"
  const missing = assessment?.missing_data || []

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="text-xs font-black uppercase tracking-[0.18em] text-slate-500">
        {assessmentLabels[code] || code.replaceAll("_", " ")}
      </div>
      <div className="mt-3 text-base font-black text-slate-950">
        {humanStatus(status)}
      </div>
      {assessment?.strategy && (
        <p className="mt-3 text-sm leading-6 text-slate-600">
          {assessment.strategy}
        </p>
      )}
      {missing.length > 0 && (
        <p className="mt-3 text-xs leading-5 text-amber-800">
          À compléter : {missing.join(", ")}
        </p>
      )}
    </article>
  )
}

export function ProtectionEngineeringWorkspace() {
  const [form, setForm] = useState<FormState>(initialForm)
  const [result, setResult] =
    useState<ProtectionEngineeringAnalysisResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const engineering: ProtectionEngineering | null =
    result?.analysis || null

  const qualification =
    engineering?.engineering_qualification

  const decisionStatus =
    engineering?.decision?.status ||
    engineering?.overall_status ||
    "NOT_VERIFIED"

  const assessmentEntries = useMemo(
    () =>
      Object.entries(
        engineering?.functional_assessments || {},
      ) as AssessmentEntry[],
    [engineering],
  )

  const selectedProtection =
    engineering?.selected_device || null

  function update<K extends keyof FormState>(
    field: K,
    value: FormState[K],
  ) {
    setForm((current) => ({
      ...current,
      [field]: value,
    }))
  }

  function switchCurrentType(value: "AC" | "DC") {
    setForm((current) => ({
      ...current,
      currentType: value,
      systemType: value === "DC" ? "dc" : "three_phase",
      voltageV: value === "DC" ? 220 : 400,
      frequencyHz: value === "DC" ? 50 : current.frequencyHz,
      neutralPresent: value === "DC" ? false : current.neutralPresent,
      protectionType:
        value === "DC" ? "DC_BREAKER_OR_FUSE" : "MCCB",
      motorContactorUtilizationCategory:
        value === "DC" ? "DC_3" : "AC_3",
      powerElectronicSourceTopology:
        value === "DC"
          ? "RECTIFIER_DC"
          : "ONLINE_DOUBLE_CONVERSION",
    }))
  }

  function buildPayload(): ProtectionEngineeringAnalysisRequest {
    const isMotor = form.loadType === "motor"
    const isTransformer = form.loadType === "transformer"
    const isGeneratorSource = form.sourceType === "generator"
    const isPowerElectronicSource = form.sourceType === "ups"
    const isDC = form.currentType === "DC"
    const isTT = form.earthingSystem.startsWith("TT")

    return {
      current_type: form.currentType,
      system_type: form.systemType,
      voltage_v: form.voltageV,
      frequency_hz: form.frequencyHz,
      load_type: form.loadType,

      protection_type: form.protectionType,
      rated_current_a: form.ratedCurrentA,
      breaking_capacity_ka: form.breakingCapacityKa,

      design_current_a: form.currentA,
      corrected_ampacity_a: form.correctedAmpacityA,
      fault_current_max_ka: form.faultCurrentMaxKa,
      fault_current_min_ka: form.faultCurrentMinKa,
      design_fault_duration_s: form.faultDurationS,

      inrush_current_multiplier: form.inrushMultiplier,
      inrush_duration_ms: form.inrushDurationMs,
      motor_starting_method: isMotor
        ? form.motorStartingMethod || null
        : null,
      external_overload_protection: isMotor
        ? form.externalOverloadProtection
        : null,
      motor_coordination_evidence_complete:
        isMotor && form.motorCoordinationEvidenceComplete,
      motor_coordination_type:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorCoordinationType
          : "NONE",
      motor_contactor_reference:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorContactorReference.trim() || null
          : null,
      motor_contactor_utilization_category:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorContactorUtilizationCategory
          : "NONE",
      motor_contactor_operational_current_a:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorContactorOperationalCurrentA
          : null,
      motor_overload_device_reference:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorOverloadDeviceReference.trim() || null
          : null,
      motor_overload_setting_a:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorOverloadSettingA
          : null,
      motor_scpd_reference:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorScpdReference.trim() || null
          : null,
      motor_scpd_rated_current_a:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorScpdRatedCurrentA
          : null,
      motor_coordination_evidence_reference:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorCoordinationEvidenceReference.trim() || null
          : null,
      motor_coordination_fault_level_ka:
        isMotor && form.motorCoordinationEvidenceComplete
          ? form.motorCoordinationFaultLevelKa
          : null,

      transformer_protection_evidence_complete:
        isTransformer &&
        form.transformerProtectionEvidenceComplete,
      transformer_reference:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerReference.trim() || null
          : null,
      transformer_rated_power_kva:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerRatedPowerKva
          : null,
      transformer_primary_voltage_v:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerPrimaryVoltageV
          : null,
      transformer_secondary_voltage_v:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerSecondaryVoltageV
          : null,
      transformer_vector_group:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerVectorGroup.trim() || null
          : null,
      transformer_impedance_percent:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerImpedancePercent
          : null,
      transformer_inrush_multiplier:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerInrushMultiplier
          : null,
      transformer_inrush_duration_ms:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerInrushDurationMs
          : null,
      transformer_protection_evidence_reference:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? (
              form
                .transformerProtectionEvidenceReference
                .trim() || null
            )
          : null,
      transformer_protection_fault_level_ka:
        isTransformer &&
        form.transformerProtectionEvidenceComplete
          ? form.transformerProtectionFaultLevelKa
          : null,

      generator_protection_evidence_complete:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete,
      generator_reference:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorReference.trim() || null
          : null,
      generator_rated_power_kva:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorRatedPowerKva
          : null,
      generator_rated_voltage_v:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorRatedVoltageV
          : null,
      generator_subtransient_fault_current_ka:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorSubtransientFaultCurrentKa
          : null,
      generator_subtransient_duration_ms:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorSubtransientDurationMs
          : null,
      generator_transient_fault_current_ka:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorTransientFaultCurrentKa
          : null,
      generator_transient_duration_ms:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorTransientDurationMs
          : null,
      generator_steady_fault_current_ka:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorSteadyFaultCurrentKa
          : null,
      generator_decrement_curve_reference:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? (
              form
                .generatorDecrementCurveReference
                .trim() || null
            )
          : null,
      generator_protection_evidence_reference:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? (
              form
                .generatorProtectionEvidenceReference
                .trim() || null
            )
          : null,
      generator_protection_fault_level_ka:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorProtectionFaultLevelKa
          : null,
      generator_declared_clearing_time_s:
        isGeneratorSource &&
        form.generatorProtectionEvidenceComplete
          ? form.generatorDeclaredClearingTimeS
          : null,

      power_electronic_source_evidence_complete:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete,
      power_electronic_source_reference:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? form.powerElectronicSourceReference.trim() || null
          : null,
      power_electronic_source_topology:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? form.powerElectronicSourceTopology
          : "NONE",
      power_electronic_rated_power_kva:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? form.powerElectronicRatedPowerKva
          : null,
      power_electronic_rated_voltage_v:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? form.powerElectronicRatedVoltageV
          : null,
      power_electronic_current_limit_a:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? form.powerElectronicCurrentLimitA
          : null,
      power_electronic_current_limit_duration_ms:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? form.powerElectronicCurrentLimitDurationMs
          : null,
      power_electronic_protection_trip_current_a:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? form.powerElectronicProtectionTripCurrentA
          : null,
      power_electronic_bypass_available:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete &&
        form.powerElectronicBypassAvailable,
      power_electronic_bypass_fault_level_ka:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete &&
        form.powerElectronicBypassAvailable
          ? form.powerElectronicBypassFaultLevelKa
          : null,
      power_electronic_bypass_protection_reference:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete &&
        form.powerElectronicBypassAvailable
          ? (
              form
                .powerElectronicBypassProtectionReference
                .trim() || null
            )
          : null,
      power_electronic_protection_evidence_reference:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? (
              form
                .powerElectronicProtectionEvidenceReference
                .trim() || null
            )
          : null,
      power_electronic_declared_clearing_time_s:
        isPowerElectronicSource &&
        form.powerElectronicSourceEvidenceComplete
          ? form.powerElectronicDeclaredClearingTimeS
          : null,

      earthing_system: form.earthingSystem,
      environment: form.environment,
      source_type: form.sourceType,
      criticality: form.criticality,
      duty_mode: form.dutyMode,
      redundancy: form.redundancy,
      thdi_percent: form.thdiPercent,
      neutral_present: isDC ? false : form.neutralPresent,
      neutral_oversizing_percent: isDC
        ? 0
        : form.neutralOversizingPercent,
      arc_flash_risk: "not_specified",

      dc_time_constant_ms: isDC
        ? form.dcTimeConstantMs
        : null,
      dc_poles_in_series: isDC
        ? form.dcPolesInSeries
        : null,
      dc_grounding: isDC
        ? form.dcGrounding
        : "not_specified",
      earth_electrode_resistance_ohm: isTT
        ? form.earthElectrodeResistanceOhm
        : null,

      residual_current_protection_present:
        form.residualCurrentProtectionPresent,
      residual_current_settings_complete:
        form.residualCurrentSettingsComplete,
      residual_current_device_type:
        form.residualCurrentSettingsComplete
          ? form.residualCurrentDeviceType
          : "NONE",
      residual_operating_current_ma:
        form.residualCurrentSettingsComplete
          ? form.residualOperatingCurrentMa
          : null,
      residual_device_reference:
        form.residualCurrentSettingsComplete
          ? form.residualDeviceReference.trim() || null
          : null,
      residual_evidence_reference:
        form.residualCurrentSettingsComplete
          ? form.residualEvidenceReference.trim() || null
          : null,
      residual_declared_operating_time_s:
        form.residualCurrentSettingsComplete
          ? form.residualDeclaredOperatingTimeS
          : null,
      touch_voltage_limit_v:
        form.touchVoltageLimitV,

      manufacturer_product_reference:
        form.manufacturerProductReference.trim() || null,
      trip_unit_settings_complete:
        form.tripUnitSettingsComplete,
      trip_unit_model_reference:
        form.tripUnitModelReference.trim() || null,
      trip_curve_evidence_reference:
        form.tripCurveEvidenceReference.trim() || null,
      trip_function_profile:
        form.tripFunctionProfile,
      long_time_pickup_a:
        form.tripFunctionProfile === "NONE"
          ? null
          : form.longTimePickupA,
      long_time_delay_s:
        form.tripFunctionProfile === "NONE"
          ? null
          : form.longTimeDelayS,
      short_time_pickup_a:
        form.tripFunctionProfile === "LSI" ||
        form.tripFunctionProfile === "LSIG"
          ? form.shortTimePickupA
          : null,
      short_time_delay_s:
        form.tripFunctionProfile === "LSI" ||
        form.tripFunctionProfile === "LSIG"
          ? form.shortTimeDelayS
          : null,
      instantaneous_pickup_a:
        form.tripFunctionProfile === "NONE"
          ? null
          : form.instantaneousPickupA,
      ground_fault_pickup_a:
        form.tripFunctionProfile === "LSIG"
          ? form.groundFaultPickupA
          : null,
      ground_fault_delay_s:
        form.tripFunctionProfile === "LSIG"
          ? form.groundFaultDelayS
          : null,
      declared_max_clearing_time_s:
        form.tripFunctionProfile === "NONE"
          ? null
          : form.declaredMaxClearingTimeS,
      upstream_protection_reference:
        form.upstreamProtectionReference.trim() || null,
      upstream_protection_settings_complete:
        form.upstreamProtectionSettingsComplete,
      upstream_rated_current_a:
        form.upstreamRatedCurrentA,

      selectivity_evidence_type:
        form.selectivityEvidenceType,
      selectivity_evidence_reference:
        form.selectivityEvidenceType === "NONE"
          ? null
          : form.selectivityEvidenceReference.trim() || null,
      selectivity_limit_ka:
        form.selectivityEvidenceType === "PARTIAL"
          ? form.selectivityLimitKa
          : null,

      backup_cascading_evidence_reference:
        form.backupCascadingEvidenceReference.trim() || null,
      backup_cascading_limit_ka:
        form.backupCascadingEvidenceReference.trim()
          ? form.backupCascadingLimitKa
          : null,
    }
  }

  async function analyzeProtection() {
    setErrorMessage(null)

    if (form.faultCurrentMinKa > form.faultCurrentMaxKa) {
      setErrorMessage(
        "Le courant minimal doit être inférieur ou égal au courant maximal.",
      )
      return
    }

    if (
      form.loadType === "motor" &&
      form.motorCoordinationEvidenceComplete
    ) {
      if (
        form.motorCoordinationType === "NONE" ||
        !form.motorStartingMethod ||
        !form.externalOverloadProtection
      ) {
        setErrorMessage(
          "La coordination moteur complète exige le type 1 ou 2, la méthode de démarrage et la protection surcharge externe.",
        )
        return
      }

      if (
        !form.motorContactorReference.trim() ||
        !form.motorOverloadDeviceReference.trim() ||
        !form.motorScpdReference.trim() ||
        !form.motorCoordinationEvidenceReference.trim()
      ) {
        setErrorMessage(
          "Les références exactes du contacteur, du relais de surcharge, du SCPD et de la table constructeur sont obligatoires.",
        )
        return
      }

      if (
        form.motorContactorOperationalCurrentA <
          form.currentA ||
        form.motorOverloadSettingA < form.currentA ||
        form.motorOverloadSettingA >
          form.motorContactorOperationalCurrentA ||
        form.motorScpdRatedCurrentA < form.currentA
      ) {
        setErrorMessage(
          "Les calibres déclarés du démarreur moteur ne couvrent pas correctement Ib.",
        )
        return
      }

      if (
        form.motorCoordinationFaultLevelKa <
        form.faultCurrentMaxKa
      ) {
        setErrorMessage(
          "La limite de la table de coordination moteur est inférieure à Icc max.",
        )
        return
      }
    }

    if (
      form.loadType === "transformer" &&
      form.transformerProtectionEvidenceComplete
    ) {
      if (
        !form.transformerReference.trim() ||
        !form.transformerVectorGroup.trim() ||
        !form
          .transformerProtectionEvidenceReference
          .trim()
      ) {
        setErrorMessage(
          "La référence exacte de la source électrique, le groupe vectoriel et la preuve constructeur sont obligatoires.",
        )
        return
      }

      if (
        form.transformerPrimaryVoltageV ===
        form.transformerSecondaryVoltageV
      ) {
        setErrorMessage(
          "Les tensions primaire et secondaire de la source électrique doivent être différentes.",
        )
        return
      }

      if (
        form.transformerProtectionFaultLevelKa <
        form.faultCurrentMaxKa
      ) {
        setErrorMessage(
          "La preuve de protection source électrique ne couvre pas Icc max.",
        )
        return
      }
    }

    if (
      form.sourceType === "generator" &&
      form.generatorProtectionEvidenceComplete
    ) {
      if (
        !form.generatorReference.trim() ||
        !form.generatorDecrementCurveReference.trim() ||
        !form.generatorProtectionEvidenceReference.trim()
      ) {
        setErrorMessage(
          "La référence exacte du groupe, la courbe de décroissance et la preuve constructeur sont obligatoires.",
        )
        return
      }

      if (
        !(
          form.generatorSubtransientFaultCurrentKa >=
            form.generatorTransientFaultCurrentKa &&
          form.generatorTransientFaultCurrentKa >=
            form.generatorSteadyFaultCurrentKa
        )
      ) {
        setErrorMessage(
          "L’enveloppe du groupe doit respecter I″k ≥ I′k ≥ Ik permanent.",
        )
        return
      }

      if (
        form.generatorSubtransientDurationMs >=
        form.generatorTransientDurationMs
      ) {
        setErrorMessage(
          "La durée subtransitoire doit être inférieure à la durée transitoire.",
        )
        return
      }

      if (
        form.generatorSubtransientFaultCurrentKa <
          form.faultCurrentMaxKa ||
        form.generatorSteadyFaultCurrentKa <
          form.faultCurrentMinKa ||
        form.generatorProtectionFaultLevelKa <
          form.faultCurrentMaxKa
      ) {
        setErrorMessage(
          "L’enveloppe ou la preuve constructeur du groupe ne couvre pas les courants de défaut du projet.",
        )
        return
      }

      if (
        form.generatorDeclaredClearingTimeS >
        form.faultDurationS
      ) {
        setErrorMessage(
          "Le temps de coupure déclaré du groupe dépasse le temps de conception.",
        )
        return
      }
    }

    if (
      form.residualCurrentSettingsComplete &&
      !form.residualCurrentProtectionPresent
    ) {
      setErrorMessage(
        "Les preuves DDR/RCD complètes exigent un dispositif déclaré installé.",
      )
      return
    }

    if (form.residualCurrentSettingsComplete) {
      if (
        !form.residualDeviceReference.trim() ||
        !form.residualEvidenceReference.trim()
      ) {
        setErrorMessage(
          "La référence du DDR/RCD et la preuve constructeur sont obligatoires.",
        )
        return
      }

      if (
        form.residualCurrentDeviceType === "NONE"
      ) {
        setErrorMessage(
          "Le type du dispositif différentiel doit être renseigné.",
        )
        return
      }
    }

    if (
      form.tripUnitSettingsComplete &&
      !form.manufacturerProductReference.trim()
    ) {
      setErrorMessage(
        "La référence constructeur est obligatoire lorsque les réglages du déclencheur sont déclarés complets.",
      )
      return
    }

    if (form.tripFunctionProfile !== "NONE") {
      if (
        form.protectionType !== "MCCB" &&
        form.protectionType !== "ACB"
      ) {
        setErrorMessage(
          "Les réglages détaillés LI/LSI/LSIG sont réservés aux protections MCCB et ACB.",
        )
        return
      }

      if (!form.tripUnitSettingsComplete) {
        setErrorMessage(
          "Active la déclaration « réglages aval complets » pour analyser les réglages détaillés.",
        )
        return
      }

      if (
        !form.tripUnitModelReference.trim() ||
        !form.tripCurveEvidenceReference.trim()
      ) {
        setErrorMessage(
          "La référence du déclencheur et la preuve de courbe constructeur sont obligatoires.",
        )
        return
      }

      if (
        form.tripFunctionProfile !== "LI" &&
        !(
          form.longTimePickupA <
          form.shortTimePickupA &&
          form.shortTimePickupA <
          form.instantaneousPickupA
        )
      ) {
        setErrorMessage(
          "L’ordre des seuils doit respecter Ir < Isd < Ii.",
        )
        return
      }

      if (
        form.tripFunctionProfile === "LI" &&
        !(
          form.longTimePickupA <
          form.instantaneousPickupA
        )
      ) {
        setErrorMessage(
          "L’ordre des seuils doit respecter Ir < Ii.",
        )
        return
      }
    }

    if (
      form.upstreamProtectionSettingsComplete &&
      !form.upstreamProtectionReference.trim()
    ) {
      setErrorMessage(
        "La référence de la protection amont est obligatoire lorsque ses réglages sont déclarés complets.",
      )
      return
    }

    const exactCoordinationPairReady =
      Boolean(form.manufacturerProductReference.trim()) &&
      Boolean(form.upstreamProtectionReference.trim()) &&
      form.tripUnitSettingsComplete &&
      form.upstreamProtectionSettingsComplete

    if (
      form.selectivityEvidenceType !== "NONE" &&
      !exactCoordinationPairReady
    ) {
      setErrorMessage(
        "Une preuve de sélectivité exige les références exactes aval/amont et les deux réglages complets.",
      )
      return
    }

    if (
      form.selectivityEvidenceType !== "NONE" &&
      !form.selectivityEvidenceReference.trim()
    ) {
      setErrorMessage(
        "La référence de la table ou étude constructeur de sélectivité est obligatoire.",
      )
      return
    }

    if (
      form.backupCascadingEvidenceReference.trim() &&
      !exactCoordinationPairReady
    ) {
      setErrorMessage(
        "Une preuve de filiation exige les références exactes aval/amont et les deux réglages complets.",
      )
      return
    }

    try {
      setLoading(true)
      const response = await runProtectionEngineeringAnalysis(
        buildPayload(),
      )
      setResult(response)
    } catch (error: unknown) {
      const message =
        error instanceof Error
          ? error.message
          : "La requête Vérification protection câble a échoué."
      setErrorMessage(message)
    } finally {
      setLoading(false)
    }
  }

  function resetWorkspace() {
    setForm(initialForm)
    setResult(null)
    setErrorMessage(null)
  }

  const coverage = engineering?.coverage_summary
  const missingData = engineering?.missing_data || []
  const traceability = engineering?.traceability
  const selection = engineering?.selection
  const overload = engineering?.overload_check as
    | OverloadAssessment
    | undefined
  const breaking = engineering?.breaking_capacity_check
  const coordination = engineering?.functional_assessments
    ?.selectivity_and_backup as
    | CoordinationAssessment
    | undefined
  const motorCoordination = engineering?.functional_assessments
    ?.motor_coordination as
    | MotorCoordinationAssessment
    | undefined
  const residualCurrent = engineering?.functional_assessments
    ?.residual_current as
    | ResidualCurrentAssessment
    | undefined
  const tripUnitSettings = engineering?.functional_assessments
    ?.trip_unit_settings as
    | TripUnitSettingsAssessment
    | undefined

  return (
    <div className="space-y-8">
      <header className="relative overflow-hidden rounded-[34px] border border-slate-800 bg-gradient-to-br from-slate-950 via-blue-950 to-indigo-950 p-8 text-white shadow-2xl lg:p-10">
        <div className="absolute -right-20 -top-20 h-72 w-72 rounded-full bg-cyan-400/15 blur-3xl" />
        <div className="absolute -bottom-24 left-16 h-72 w-72 rounded-full bg-violet-500/15 blur-3xl" />

        <div className="relative z-10">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 text-xs font-black uppercase tracking-[0.24em] text-cyan-200">
            <ShieldCheck className="h-4 w-4" />
            Vérification protection câble
          </div>

          <h1 className="mt-6 max-w-4xl text-4xl font-black tracking-tight lg:text-5xl">
            Sélection, vérification et traçabilité des protections
          </h1>

          <p className="mt-5 max-w-4xl text-sm leading-7 text-slate-300 lg:text-base">
            L’analyse relie directement Ib, In, Iz, les courants de défaut,
            le schéma de terre et les limites constructeur. Une conclusion
            positive reste bloquée tant que les preuves nécessaires ne sont
            pas disponibles.
          </p>

          <div className="mt-8 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            {[
              ["Ib ≤ In ≤ Iz", "Coordination surcharge"],
              ["Icu/Icn ≥ Icc", "Pouvoir de coupure"],
              ["Icc min", "Coupure automatique"],
              ["Traçabilité", "Données et décision"],
            ].map(([value, label]) => (
              <div
                key={value}
                className="rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur"
              >
                <div className="font-black text-white">{value}</div>
                <div className="mt-1 text-xs text-slate-300">{label}</div>
              </div>
            ))}
          </div>
        </div>
      </header>


      <ProtectionSourceIccCard />

      <ProtectionThermalFaultCard engineering={engineering} />

      <div className="grid gap-8 2xl:grid-cols-[1.05fr_0.95fr]">
        <section className="space-y-6">
          <div className="rounded-[30px] border border-slate-200 bg-white p-6 shadow-sm lg:p-8">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 text-xs font-black uppercase tracking-[0.2em] text-blue-600">
                  <SlidersHorizontal className="h-4 w-4" />
                  Données du circuit
                </div>
                <h2 className="mt-3 text-2xl font-black text-slate-950">
                  Conditions électriques et contraintes
                </h2>
              </div>

              <button
                type="button"
                onClick={resetWorkspace}
                className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 px-4 py-2 text-sm font-bold text-slate-700 transition hover:bg-slate-50"
              >
                <RefreshCw className="h-4 w-4" />
                Réinitialiser
              </button>
            </div>

            <div className="mt-8 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
              <SelectField
                label="Type de courant"
                value={form.currentType}
                onChange={(value) =>
                  switchCurrentType(value as "AC" | "DC")
                }
                options={[
                  { value: "AC", label: "Courant alternatif (AC)" },
                  { value: "DC", label: "Courant continu (DC)" },
                ]}
              />

              <SelectField
                label="Réseau"
                value={form.systemType}
                onChange={(value) =>
                  update(
                    "systemType",
                    value as FormState["systemType"],
                  )
                }
                options={
                  form.currentType === "DC"
                    ? [{ value: "dc", label: "Réseau DC" }]
                    : [
                        {
                          value: "three_phase",
                          label: "Triphasé",
                        },
                        {
                          value: "single_phase",
                          label: "Monophasé",
                        },
                      ]
                }
              />

              <NumericField
                label="Tension"
                value={form.voltageV}
                unit="V"
                min={1}
                step={1}
                onChange={(value) => update("voltageV", value)}
              />

              <NumericField
                label="Fréquence"
                value={form.frequencyHz}
                unit="Hz"
                min={1}
                step={1}
                onChange={(value) => update("frequencyHz", value)}
              />

              <NumericField
                label="Courant d’emploi Ib"
                value={form.currentA}
                unit="A"
                min={0.1}
                step={0.1}
                onChange={(value) => update("currentA", value)}
              />

              <NumericField
                label="Ampacité corrigée Iz"
                value={form.correctedAmpacityA}
                unit="A"
                min={0.1}
                step={0.1}
                onChange={(value) =>
                  update("correctedAmpacityA", value)
                }
              />

              <SelectField
                label="Type de charge"
                value={form.loadType}
                onChange={(value) => update("loadType", value)}
                options={[
                  {
                    value: "general_distribution",
                    label: "Distribution générale",
                  },
                  { value: "motor", label: "Moteur" },
                  { value: "ups", label: "Onduleur / UPS" },
                  { value: "lighting", label: "Éclairage" },
                  { value: "socket", label: "Prises" },
                  { value: "capacitor_bank", label: "Condensateurs" },
                  { value: "pv", label: "Photovoltaïque" },
                  { value: "battery", label: "Batterie / stockage" },
                ]}
              />

              <SelectField
                label="Technologie de protection"
                value={form.protectionType}
                onChange={(value) =>
                  update(
                    "protectionType",
                    value as ProtectionDeviceType,
                  )
                }
                options={
                  form.currentType === "DC"
                    ? [
                        {
                          value: "DC_BREAKER_OR_FUSE",
                          label: "Disjoncteur ou fusible DC",
                        },
                        {
                          value: "DC_PROTECTION",
                          label: "Protection DC dédiée",
                        },
                      ]
                    : [
                        {
                          value: "MCB",
                          label: "Disjoncteur modulaire MCB",
                        },
                        {
                          value: "MCCB",
                          label: "Disjoncteur boîtier moulé MCCB",
                        },
                        {
                          value: "ACB",
                          label: "Disjoncteur ouvert ACB",
                        },
                      ]
                }
              />

              <NumericField
                label="Calibre de protection In"
                value={form.ratedCurrentA}
                unit="A"
                min={0.1}
                step={0.1}
                onChange={(value) =>
                  update("ratedCurrentA", value)
                }
              />

              <NumericField
                label="Pouvoir de coupure"
                value={form.breakingCapacityKa}
                unit="kA"
                min={0.001}
                step={0.1}
                onChange={(value) =>
                  update("breakingCapacityKa", value)
                }
              />
            </div>
          </div>

          <div className="rounded-[30px] border border-slate-200 bg-white p-6 shadow-sm lg:p-8">
            <div className="flex items-center gap-2 text-xs font-black uppercase tracking-[0.2em] text-violet-600">
              <Zap className="h-4 w-4" />
              Défaut et déclenchement
            </div>

            <div className="mt-7 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
              <NumericField
                label="Icc maximal"
                value={form.faultCurrentMaxKa}
                unit="kA"
                min={0.001}
                step={0.1}
                onChange={(value) =>
                  update("faultCurrentMaxKa", value)
                }
              />

              <NumericField
                label="Icc minimal"
                value={form.faultCurrentMinKa}
                unit="kA"
                min={0.001}
                step={0.1}
                onChange={(value) =>
                  update("faultCurrentMinKa", value)
                }
              />

              <NumericField
                label="Durée de défaut"
                value={form.faultDurationS}
                unit="s"
                min={0.001}
                step={0.001}
                onChange={(value) =>
                  update("faultDurationS", value)
                }
              />

              <NumericField
                label="Courant d’appel"
                value={form.inrushMultiplier}
                unit="× In"
                min={1}
                step={0.1}
                onChange={(value) =>
                  update("inrushMultiplier", value)
                }
              />

              <NumericField
                label="Durée du courant d’appel"
                value={form.inrushDurationMs}
                unit="ms"
                min={0.001}
                step={0.1}
                onChange={(value) =>
                  update("inrushDurationMs", value)
                }
              />

              <SelectField
                label="Source"
                value={form.sourceType}
                onChange={(value) => update("sourceType", value)}
                options={[
                  {
                    value: "transformer",
                    label: "Source électrique / réseau",
                  },
                  {
                    value: "generator",
                    label: "Groupe électrogène",
                  },
                  { value: "ups", label: "UPS / convertisseur" },
                  {
                    value: "multiple_sources",
                    label: "Sources multiples",
                  },
                ]}
              />

              <SelectField
                label="Schéma de terre"
                value={form.earthingSystem}
                onChange={(value) =>
                  update("earthingSystem", value)
                }
                options={[
                  { value: "TN-S", label: "TN-S" },
                  { value: "TN-C", label: "TN-C" },
                  { value: "TT", label: "TT" },
                  { value: "IT", label: "IT" },
                  {
                    value: "not_specified",
                    label: "Non renseigné",
                  },
                ]}
              />

              <SelectField
                label="Environnement"
                value={form.environment}
                onChange={(value) =>
                  update("environment", value)
                }
                options={[
                  { value: "industrial", label: "Industriel" },
                  { value: "commercial", label: "Tertiaire" },
                  { value: "outdoor", label: "Extérieur" },
                  {
                    value: "not_specified",
                    label: "Non renseigné",
                  },
                ]}
              />

              <NumericField
                label="THDi"
                value={form.thdiPercent}
                unit="%"
                min={0}
                step={0.1}
                onChange={(value) =>
                  update("thdiPercent", value)
                }
              />
            </div>

            {form.loadType === "motor" && (
              <div className="mt-6 space-y-5 rounded-2xl border border-blue-200 bg-blue-50 p-5">
                <div className="grid gap-5 md:grid-cols-2">
                  <SelectField
                    label="Démarrage moteur"
                    value={form.motorStartingMethod}
                    onChange={(value) =>
                      update("motorStartingMethod", value)
                    }
                    options={[
                      { value: "", label: "À renseigner" },
                      {
                        value: "direct_on_line",
                        label: "Démarrage direct",
                      },
                      {
                        value: "star_delta",
                        label: "Étoile-triangle",
                      },
                      {
                        value: "soft_starter",
                        label: "Démarreur progressif",
                      },
                      { value: "vfd", label: "Variateur" },
                    ]}
                  />
                  <BooleanField
                    label="Protection externe contre les surcharges"
                    checked={form.externalOverloadProtection}
                    onChange={(value) =>
                      update("externalOverloadProtection", value)
                    }
                  />
                  <BooleanField
                    label="Preuve constructeur de coordination complète"
                    checked={form.motorCoordinationEvidenceComplete}
                    onChange={(value) =>
                      update(
                        "motorCoordinationEvidenceComplete",
                        value,
                      )
                    }
                  />
                  <SelectField
                    label="Type de coordination"
                    value={form.motorCoordinationType}
                    onChange={(value) =>
                      update(
                        "motorCoordinationType",
                        value as ProtectionMotorCoordinationType,
                      )
                    }
                    options={[
                      {
                        value: "NONE",
                        label: "Non déclaré",
                      },
                      {
                        value: "TYPE_1",
                        label: "Type 1",
                      },
                      {
                        value: "TYPE_2",
                        label: "Type 2",
                      },
                    ]}
                  />
                </div>

                {form.motorCoordinationEvidenceComplete && (
                  <div className="grid gap-5 border-t border-blue-200 pt-5 md:grid-cols-2 xl:grid-cols-3">
                    <TextField
                      label="Référence contacteur"
                      value={form.motorContactorReference}
                      placeholder="Ex. LC1D..."
                      onChange={(value) =>
                        update("motorContactorReference", value)
                      }
                    />
                    <SelectField
                      label="Catégorie d’emploi"
                      value={
                        form.motorContactorUtilizationCategory
                      }
                      onChange={(value) =>
                        update(
                          "motorContactorUtilizationCategory",
                          value as ProtectionMotorUtilizationCategory,
                        )
                      }
                      options={
                        form.currentType === "DC"
                          ? [
                              {
                                value: "DC_3",
                                label: "DC-3",
                              },
                              {
                                value: "DC_5",
                                label: "DC-5",
                              },
                              {
                                value:
                                  "MANUFACTURER_SPECIFIED",
                                label:
                                  "Spécifiée constructeur",
                              },
                            ]
                          : [
                              {
                                value: "AC_3",
                                label: "AC-3",
                              },
                              {
                                value: "AC_4",
                                label: "AC-4",
                              },
                              {
                                value:
                                  "MANUFACTURER_SPECIFIED",
                                label:
                                  "Spécifiée constructeur",
                              },
                            ]
                      }
                    />
                    <NumericField
                      label="Courant d’emploi contacteur Ie"
                      value={
                        form.motorContactorOperationalCurrentA
                      }
                      unit="A"
                      min={0.1}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "motorContactorOperationalCurrentA",
                          value,
                        )
                      }
                    />
                    <TextField
                      label="Référence relais de surcharge"
                      value={form.motorOverloadDeviceReference}
                      placeholder="Ex. LRD..."
                      onChange={(value) =>
                        update(
                          "motorOverloadDeviceReference",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Réglage relais de surcharge"
                      value={form.motorOverloadSettingA}
                      unit="A"
                      min={0.1}
                      step={0.1}
                      onChange={(value) =>
                        update("motorOverloadSettingA", value)
                      }
                    />
                    <TextField
                      label="Référence SCPD"
                      value={form.motorScpdReference}
                      placeholder="Disjoncteur ou fusible"
                      onChange={(value) =>
                        update("motorScpdReference", value)
                      }
                    />
                    <NumericField
                      label="Calibre SCPD"
                      value={form.motorScpdRatedCurrentA}
                      unit="A"
                      min={0.1}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "motorScpdRatedCurrentA",
                          value,
                        )
                      }
                    />
                    <TextField
                      label="Table de coordination constructeur"
                      value={
                        form.motorCoordinationEvidenceReference
                      }
                      placeholder="Référence, page, version"
                      onChange={(value) =>
                        update(
                          "motorCoordinationEvidenceReference",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Niveau de défaut couvert"
                      value={
                        form.motorCoordinationFaultLevelKa
                      }
                      unit="kA"
                      min={0.1}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "motorCoordinationFaultLevelKa",
                          value,
                        )
                      }
                    />
                  </div>
                )}
              </div>
            )}

            {form.loadType === "transformer" && (
              <div className="mt-6 space-y-5 rounded-2xl border border-amber-200 bg-amber-50 p-5">
                <BooleanField
                  label="Preuve constructeur source électrique complète"
                  checked={
                    form.transformerProtectionEvidenceComplete
                  }
                  onChange={(value) =>
                    update(
                      "transformerProtectionEvidenceComplete",
                      value,
                    )
                  }
                />

                {form.transformerProtectionEvidenceComplete && (
                  <div className="grid gap-5 border-t border-amber-200 pt-5 md:grid-cols-2 xl:grid-cols-3">
                    <TextField
                      label="Référence exacte de la source électrique"
                      value={form.transformerReference}
                      placeholder="Constructeur, gamme, référence"
                      onChange={(value) =>
                        update("transformerReference", value)
                      }
                    />
                    <NumericField
                      label="Puissance assignée"
                      value={form.transformerRatedPowerKva}
                      unit="kVA"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update("transformerRatedPowerKva", value)
                      }
                    />
                    <NumericField
                      label="Tension primaire"
                      value={form.transformerPrimaryVoltageV}
                      unit="V"
                      min={1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "transformerPrimaryVoltageV",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Tension secondaire"
                      value={form.transformerSecondaryVoltageV}
                      unit="V"
                      min={1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "transformerSecondaryVoltageV",
                          value,
                        )
                      }
                    />
                    <TextField
                      label="Groupe vectoriel"
                      value={form.transformerVectorGroup}
                      placeholder="Ex. Dyn11"
                      onChange={(value) =>
                        update("transformerVectorGroup", value)
                      }
                    />
                    <NumericField
                      label="Impédance de court-circuit uk"
                      value={form.transformerImpedancePercent}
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
                      label="Appel magnétisant"
                      value={form.transformerInrushMultiplier}
                      unit="× Ib"
                      min={1}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "transformerInrushMultiplier",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Durée de l’appel magnétisant"
                      value={form.transformerInrushDurationMs}
                      unit="ms"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "transformerInrushDurationMs",
                          value,
                        )
                      }
                    />
                    <TextField
                      label="Preuve constructeur de protection"
                      value={
                        form
                          .transformerProtectionEvidenceReference
                      }
                      placeholder="Table, courbe, étude, page"
                      onChange={(value) =>
                        update(
                          "transformerProtectionEvidenceReference",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Niveau de défaut couvert"
                      value={
                        form.transformerProtectionFaultLevelKa
                      }
                      unit="kA"
                      min={0.1}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "transformerProtectionFaultLevelKa",
                          value,
                        )
                      }
                    />
                  </div>
                )}
              </div>
            )}

            {form.sourceType === "generator" && (
              <div className="mt-6 space-y-5 rounded-2xl border border-orange-200 bg-orange-50 p-5">
                <BooleanField
                  label="Preuve constructeur groupe électrogène complète"
                  checked={
                    form.generatorProtectionEvidenceComplete
                  }
                  onChange={(value) =>
                    update(
                      "generatorProtectionEvidenceComplete",
                      value,
                    )
                  }
                />

                {form.generatorProtectionEvidenceComplete && (
                  <div className="grid gap-5 border-t border-orange-200 pt-5 md:grid-cols-2 xl:grid-cols-3">
                    <TextField
                      label="Référence exacte du groupe"
                      value={form.generatorReference}
                      placeholder="Constructeur, gamme, référence"
                      onChange={(value) =>
                        update("generatorReference", value)
                      }
                    />
                    <NumericField
                      label="Puissance assignée"
                      value={form.generatorRatedPowerKva}
                      unit="kVA"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update("generatorRatedPowerKva", value)
                      }
                    />
                    <NumericField
                      label="Tension assignée"
                      value={form.generatorRatedVoltageV}
                      unit="V"
                      min={1}
                      step={1}
                      onChange={(value) =>
                        update("generatorRatedVoltageV", value)
                      }
                    />
                    <NumericField
                      label="Courant subtransitoire I″k"
                      value={
                        form.generatorSubtransientFaultCurrentKa
                      }
                      unit="kA"
                      min={0.01}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "generatorSubtransientFaultCurrentKa",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Durée subtransitoire"
                      value={
                        form.generatorSubtransientDurationMs
                      }
                      unit="ms"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "generatorSubtransientDurationMs",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Courant transitoire I′k"
                      value={
                        form.generatorTransientFaultCurrentKa
                      }
                      unit="kA"
                      min={0.01}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "generatorTransientFaultCurrentKa",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Durée transitoire"
                      value={form.generatorTransientDurationMs}
                      unit="ms"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "generatorTransientDurationMs",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Courant permanent de défaut Ik"
                      value={
                        form.generatorSteadyFaultCurrentKa
                      }
                      unit="kA"
                      min={0.01}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "generatorSteadyFaultCurrentKa",
                          value,
                        )
                      }
                    />
                    <TextField
                      label="Courbe de décroissance constructeur"
                      value={
                        form.generatorDecrementCurveReference
                      }
                      placeholder="Courbe, étude, révision, page"
                      onChange={(value) =>
                        update(
                          "generatorDecrementCurveReference",
                          value,
                        )
                      }
                    />
                    <TextField
                      label="Preuve constructeur de protection"
                      value={
                        form.generatorProtectionEvidenceReference
                      }
                      placeholder="Table, courbe, étude, page"
                      onChange={(value) =>
                        update(
                          "generatorProtectionEvidenceReference",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Niveau de défaut couvert"
                      value={
                        form.generatorProtectionFaultLevelKa
                      }
                      unit="kA"
                      min={0.1}
                      step={0.1}
                      onChange={(value) =>
                        update(
                          "generatorProtectionFaultLevelKa",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Temps maximal de coupure déclaré"
                      value={
                        form.generatorDeclaredClearingTimeS
                      }
                      unit="s"
                      min={0.001}
                      step={0.01}
                      onChange={(value) =>
                        update(
                          "generatorDeclaredClearingTimeS",
                          value,
                        )
                      }
                    />
                  </div>
                )}
              </div>
            )}

            {form.sourceType === "ups" && (
              <div className="mt-6 space-y-5 rounded-2xl border border-fuchsia-200 bg-fuchsia-50 p-5">
                <BooleanField
                  label="Preuve constructeur UPS / convertisseur complète"
                  checked={
                    form.powerElectronicSourceEvidenceComplete
                  }
                  onChange={(value) =>
                    update(
                      "powerElectronicSourceEvidenceComplete",
                      value,
                    )
                  }
                />

                {form.powerElectronicSourceEvidenceComplete && (
                  <div className="grid gap-5 border-t border-fuchsia-200 pt-5 md:grid-cols-2 xl:grid-cols-3">
                    <TextField
                      label="Référence exacte de la source"
                      value={form.powerElectronicSourceReference}
                      placeholder="Constructeur, gamme, référence"
                      onChange={(value) =>
                        update(
                          "powerElectronicSourceReference",
                          value,
                        )
                      }
                    />
                    <SelectField
                      label="Topologie de la source"
                      value={form.powerElectronicSourceTopology}
                      onChange={(value) =>
                        update(
                          "powerElectronicSourceTopology",
                          value as ProtectionPowerElectronicSourceTopology,
                        )
                      }
                      options={[
                        {
                          value: "ONLINE_DOUBLE_CONVERSION",
                          label: "UPS double conversion",
                        },
                        {
                          value: "LINE_INTERACTIVE",
                          label: "UPS line-interactive",
                        },
                        {
                          value: "STATIC_INVERTER",
                          label: "Onduleur statique",
                        },
                        {
                          value: "RECTIFIER_DC",
                          label: "Redresseur / source DC",
                        },
                        {
                          value: "MANUFACTURER_SPECIFIED",
                          label: "Topologie constructeur",
                        },
                      ]}
                    />
                    <NumericField
                      label="Puissance assignée"
                      value={form.powerElectronicRatedPowerKva}
                      unit="kVA"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "powerElectronicRatedPowerKva",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Tension assignée"
                      value={form.powerElectronicRatedVoltageV}
                      unit="V"
                      min={1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "powerElectronicRatedVoltageV",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Limitation de courant"
                      value={form.powerElectronicCurrentLimitA}
                      unit="A"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "powerElectronicCurrentLimitA",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Durée de limitation"
                      value={
                        form.powerElectronicCurrentLimitDurationMs
                      }
                      unit="ms"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "powerElectronicCurrentLimitDurationMs",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Seuil de déclenchement à atteindre"
                      value={
                        form.powerElectronicProtectionTripCurrentA
                      }
                      unit="A"
                      min={0.1}
                      step={1}
                      onChange={(value) =>
                        update(
                          "powerElectronicProtectionTripCurrentA",
                          value,
                        )
                      }
                    />
                    <BooleanField
                      label="Bypass statique ou maintenance disponible"
                      checked={form.powerElectronicBypassAvailable}
                      onChange={(value) =>
                        update(
                          "powerElectronicBypassAvailable",
                          value,
                        )
                      }
                    />
                    {form.powerElectronicBypassAvailable && (
                      <>
                        <NumericField
                          label="Niveau de défaut en bypass"
                          value={
                            form.powerElectronicBypassFaultLevelKa
                          }
                          unit="kA"
                          min={0.1}
                          step={0.1}
                          onChange={(value) =>
                            update(
                              "powerElectronicBypassFaultLevelKa",
                              value,
                            )
                          }
                        />
                        <TextField
                          label="Référence protection du bypass"
                          value={
                            form
                              .powerElectronicBypassProtectionReference
                          }
                          placeholder="Disjoncteur, fusible, étude, page"
                          onChange={(value) =>
                            update(
                              "powerElectronicBypassProtectionReference",
                              value,
                            )
                          }
                        />
                      </>
                    )}
                    <TextField
                      label="Preuve constructeur de protection"
                      value={
                        form
                          .powerElectronicProtectionEvidenceReference
                      }
                      placeholder="Courbe limite, étude, révision, page"
                      onChange={(value) =>
                        update(
                          "powerElectronicProtectionEvidenceReference",
                          value,
                        )
                      }
                    />
                    <NumericField
                      label="Temps maximal de coupure déclaré"
                      value={
                        form.powerElectronicDeclaredClearingTimeS
                      }
                      unit="s"
                      min={0.001}
                      step={0.01}
                      onChange={(value) =>
                        update(
                          "powerElectronicDeclaredClearingTimeS",
                          value,
                        )
                      }
                    />
                  </div>
                )}
              </div>
            )}

            {form.currentType === "DC" && (
              <div className="mt-6 grid gap-5 rounded-2xl border border-violet-200 bg-violet-50 p-5 md:grid-cols-3">
                <NumericField
                  label="Constante de temps DC"
                  value={form.dcTimeConstantMs}
                  unit="ms"
                  min={0.001}
                  step={0.1}
                  onChange={(value) =>
                    update("dcTimeConstantMs", value)
                  }
                />
                <NumericField
                  label="Pôles en série"
                  value={form.dcPolesInSeries}
                  unit="pôles"
                  min={1}
                  step={1}
                  onChange={(value) =>
                    update(
                      "dcPolesInSeries",
                      Math.max(1, Math.round(value)),
                    )
                  }
                />
                <SelectField
                  label="Mise à la terre DC"
                  value={form.dcGrounding}
                  onChange={(value) =>
                    update("dcGrounding", value)
                  }
                  options={[
                    { value: "floating", label: "Flottant" },
                    {
                      value: "positive_grounded",
                      label: "Pôle positif à la terre",
                    },
                    {
                      value: "negative_grounded",
                      label: "Pôle négatif à la terre",
                    },
                    {
                      value: "midpoint_grounded",
                      label: "Point milieu à la terre",
                    },
                  ]}
                />
              </div>
            )}
          </div>

          <div className="rounded-[30px] border border-cyan-200 bg-cyan-50 p-6 shadow-sm lg:p-8">
            <div className="flex items-center gap-2 text-xs font-black uppercase tracking-[0.2em] text-cyan-800">
              <ShieldCheck className="h-4 w-4" />
              Protection différentielle et défaut à la terre
            </div>

            <p className="mt-3 text-sm leading-6 text-cyan-950">
              Le contrôle TT applique RA × IΔn ≤ UL et compare
              le temps déclaré du DDR/RCD au temps de coupure
              du projet. Une preuve constructeur exacte reste
              obligatoire.
            </p>

            <div className="mt-7 grid gap-5 md:grid-cols-2">
              <BooleanField
                label="DDR / RCD installé"
                checked={form.residualCurrentProtectionPresent}
                onChange={(value) =>
                  update(
                    "residualCurrentProtectionPresent",
                    value,
                  )
                }
              />

              <BooleanField
                label="Réglages et preuves DDR complets"
                checked={form.residualCurrentSettingsComplete}
                onChange={(value) =>
                  update(
                    "residualCurrentSettingsComplete",
                    value,
                  )
                }
              />

              <SelectField
                label="Type du dispositif différentiel"
                value={form.residualCurrentDeviceType}
                onChange={(value) =>
                  update(
                    "residualCurrentDeviceType",
                    value as ProtectionResidualCurrentDeviceType,
                  )
                }
                options={[
                  { value: "AC", label: "Type AC" },
                  { value: "A", label: "Type A" },
                  { value: "F", label: "Type F" },
                  { value: "B", label: "Type B" },
                  { value: "B_PLUS", label: "Type B+" },
                  {
                    value: "MANUFACTURER_SPECIFIED",
                    label: "Spécifié par le constructeur",
                  },
                ]}
              />

              <NumericField
                label="Courant différentiel assigné IΔn"
                value={form.residualOperatingCurrentMa}
                unit="mA"
                min={0.001}
                step={1}
                onChange={(value) =>
                  update(
                    "residualOperatingCurrentMa",
                    value,
                  )
                }
              />

              <NumericField
                label="Temps maximal de fonctionnement déclaré"
                value={form.residualDeclaredOperatingTimeS}
                unit="s"
                min={0.001}
                step={0.01}
                onChange={(value) =>
                  update(
                    "residualDeclaredOperatingTimeS",
                    value,
                  )
                }
              />

              <NumericField
                label="Tension limite de contact UL"
                value={form.touchVoltageLimitV}
                unit="V"
                min={1}
                step={1}
                onChange={(value) =>
                  update("touchVoltageLimitV", value)
                }
              />

              {form.earthingSystem.startsWith("TT") && (
                <NumericField
                  label="Résistance de terre RA"
                  value={form.earthElectrodeResistanceOhm}
                  unit="Ω"
                  min={0.001}
                  step={0.1}
                  onChange={(value) =>
                    update(
                      "earthElectrodeResistanceOhm",
                      value,
                    )
                  }
                />
              )}

              <label className="space-y-2">
                <span className="text-sm font-bold text-slate-700">
                  Référence exacte du DDR / RCD
                </span>
                <input
                  value={form.residualDeviceReference}
                  onChange={(event) =>
                    update(
                      "residualDeviceReference",
                      event.target.value,
                    )
                  }
                  placeholder="Ex. gamme, calibre et référence exacte"
                  className="h-12 w-full rounded-2xl border border-cyan-200 bg-white px-4 text-sm font-semibold text-slate-900 outline-none transition focus:border-cyan-500 focus:ring-4 focus:ring-cyan-100"
                />
              </label>

              <label className="space-y-2 md:col-span-2">
                <span className="text-sm font-bold text-slate-700">
                  Preuve constructeur / rapport d’essai DDR
                </span>
                <input
                  value={form.residualEvidenceReference}
                  onChange={(event) =>
                    update(
                      "residualEvidenceReference",
                      event.target.value,
                    )
                  }
                  placeholder="Ex. fiche technique, courbe ou rapport d’essai"
                  className="h-12 w-full rounded-2xl border border-cyan-200 bg-white px-4 text-sm font-semibold text-slate-900 outline-none transition focus:border-cyan-500 focus:ring-4 focus:ring-cyan-100"
                />
              </label>
            </div>
          </div>

          <div className="rounded-[30px] border border-slate-200 bg-white p-6 shadow-sm lg:p-8">
            <div className="flex items-center gap-2 text-xs font-black uppercase tracking-[0.2em] text-emerald-700">
              <CircuitBoard className="h-4 w-4" />
              Données constructeur et coordination
            </div>

            <div className="mt-7 grid gap-5 md:grid-cols-2">
              <label className="space-y-2">
                <span className="text-sm font-bold text-slate-700">
                  Référence de l’appareil aval
                </span>
                <input
                  value={form.manufacturerProductReference}
                  onChange={(event) =>
                    update(
                      "manufacturerProductReference",
                      event.target.value,
                    )
                  }
                  placeholder="Référence disjoncteur + déclencheur"
                  className="h-12 w-full rounded-2xl border border-slate-200 px-4 text-sm font-semibold outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
                />
              </label>

              <BooleanField
                label="Réglages aval complets"
                checked={form.tripUnitSettingsComplete}
                onChange={(value) =>
                  update("tripUnitSettingsComplete", value)
                }
              />

              <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 md:col-span-2">
                <div className="text-xs font-black uppercase tracking-[0.18em] text-emerald-800">
                  Réglages détaillés du déclencheur
                </div>
                <p className="mt-2 text-xs leading-5 text-emerald-900">
                  Déclare les seuils exacts uniquement à partir
                  de la fiche du déclencheur et de sa courbe TCC.
                  Sans profil renseigné, la vérification reste non disponible jusqu’à saisie des réglages constructeur.
                </p>

                <div className="mt-5 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
                  <SelectField
                    label="Profil de fonctions"
                    value={form.tripFunctionProfile}
                    onChange={(value) =>
                      update(
                        "tripFunctionProfile",
                        value as ProtectionTripFunctionProfile,
                      )
                    }
                    options={[
                      {
                        value: "NONE",
                        label: "Non documenté",
                      },
                      {
                        value: "LI",
                        label: "LI · Long retard + instantané",
                      },
                      {
                        value: "LSI",
                        label: "LSI · Long + court + instantané",
                      },
                      {
                        value: "LSIG",
                        label: "LSIG · Avec défaut terre",
                      },
                    ]}
                  />

                  <label className="space-y-2">
                    <span className="text-sm font-bold text-slate-700">
                      Référence du déclencheur
                    </span>
                    <input
                      value={form.tripUnitModelReference}
                      onChange={(event) =>
                        update(
                          "tripUnitModelReference",
                          event.target.value,
                        )
                      }
                      placeholder="Modèle exact du trip unit"
                      className="h-12 w-full rounded-2xl border border-emerald-200 bg-white px-4 text-sm font-semibold outline-none focus:border-emerald-500 focus:ring-4 focus:ring-emerald-100"
                    />
                  </label>

                  <label className="space-y-2">
                    <span className="text-sm font-bold text-slate-700">
                      Preuve courbe / TCC
                    </span>
                    <input
                      value={form.tripCurveEvidenceReference}
                      onChange={(event) =>
                        update(
                          "tripCurveEvidenceReference",
                          event.target.value,
                        )
                      }
                      placeholder="Document, page ou courbe constructeur"
                      className="h-12 w-full rounded-2xl border border-emerald-200 bg-white px-4 text-sm font-semibold outline-none focus:border-emerald-500 focus:ring-4 focus:ring-emerald-100"
                    />
                  </label>

                  {form.tripFunctionProfile !== "NONE" && (
                    <>
                      <NumericField
                        label="Seuil long retard Ir"
                        value={form.longTimePickupA}
                        unit="A"
                        min={1}
                        step={1}
                        onChange={(value) =>
                          update("longTimePickupA", value)
                        }
                      />

                      <NumericField
                        label="Temporisation long retard tr"
                        value={form.longTimeDelayS}
                        unit="s"
                        min={0.01}
                        step={0.01}
                        onChange={(value) =>
                          update("longTimeDelayS", value)
                        }
                      />

                      {(form.tripFunctionProfile === "LSI" ||
                        form.tripFunctionProfile === "LSIG") && (
                        <>
                          <NumericField
                            label="Seuil court retard Isd"
                            value={form.shortTimePickupA}
                            unit="A"
                            min={1}
                            step={1}
                            onChange={(value) =>
                              update("shortTimePickupA", value)
                            }
                          />

                          <NumericField
                            label="Temporisation court retard tsd"
                            value={form.shortTimeDelayS}
                            unit="s"
                            min={0}
                            step={0.01}
                            onChange={(value) =>
                              update("shortTimeDelayS", value)
                            }
                          />
                        </>
                      )}

                      <NumericField
                        label="Seuil instantané Ii"
                        value={form.instantaneousPickupA}
                        unit="A"
                        min={1}
                        step={1}
                        onChange={(value) =>
                          update("instantaneousPickupA", value)
                        }
                      />

                      {form.tripFunctionProfile === "LSIG" && (
                        <>
                          <NumericField
                            label="Seuil défaut terre Ig"
                            value={form.groundFaultPickupA}
                            unit="A"
                            min={1}
                            step={1}
                            onChange={(value) =>
                              update("groundFaultPickupA", value)
                            }
                          />

                          <NumericField
                            label="Temporisation défaut terre tg"
                            value={form.groundFaultDelayS}
                            unit="s"
                            min={0}
                            step={0.01}
                            onChange={(value) =>
                              update("groundFaultDelayS", value)
                            }
                          />
                        </>
                      )}

                      <NumericField
                        label="Temps de coupure maximal déclaré"
                        value={form.declaredMaxClearingTimeS}
                        unit="s"
                        min={0.001}
                        step={0.001}
                        onChange={(value) =>
                          update(
                            "declaredMaxClearingTimeS",
                            value,
                          )
                        }
                      />
                    </>
                  )}
                </div>
              </div>

              <label className="space-y-2">
                <span className="text-sm font-bold text-slate-700">
                  Référence de la protection amont
                </span>
                <input
                  value={form.upstreamProtectionReference}
                  onChange={(event) =>
                    update(
                      "upstreamProtectionReference",
                      event.target.value,
                    )
                  }
                  placeholder="Référence pour étude de sélectivité"
                  className="h-12 w-full rounded-2xl border border-slate-200 px-4 text-sm font-semibold outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
                />
              </label>

              <BooleanField
                label="Réglages amont complets"
                checked={form.upstreamProtectionSettingsComplete}
                onChange={(value) =>
                  update(
                    "upstreamProtectionSettingsComplete",
                    value,
                  )
                }
              />

              <NumericField
                label="Calibre protection amont"
                value={form.upstreamRatedCurrentA}
                unit="A"
                min={1}
                step={1}
                onChange={(value) =>
                  update("upstreamRatedCurrentA", value)
                }
              />

              <SelectField
                label="Preuve de sélectivité"
                value={form.selectivityEvidenceType}
                onChange={(value) =>
                  update(
                    "selectivityEvidenceType",
                    value as ProtectionSelectivityEvidenceType,
                  )
                }
                options={[
                  {
                    value: "NONE",
                    label: "Aucune preuve déclarée",
                  },
                  {
                    value: "PARTIAL",
                    label: "Sélectivité partielle avec limite",
                  },
                  {
                    value: "TOTAL",
                    label: "Sélectivité totale constructeur",
                  },
                ]}
              />

              {form.selectivityEvidenceType !== "NONE" && (
                <label className="space-y-2">
                  <span className="text-sm font-bold text-slate-700">
                    Référence preuve de sélectivité
                  </span>
                  <input
                    value={form.selectivityEvidenceReference}
                    onChange={(event) =>
                      update(
                        "selectivityEvidenceReference",
                        event.target.value,
                      )
                    }
                    placeholder="Table constructeur, page ou étude TCC"
                    className="h-12 w-full rounded-2xl border border-slate-200 px-4 text-sm font-semibold outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
                  />
                </label>
              )}

              {form.selectivityEvidenceType === "PARTIAL" && (
                <NumericField
                  label="Limite de sélectivité déclarée"
                  value={form.selectivityLimitKa}
                  unit="kA"
                  min={0.01}
                  step={0.1}
                  onChange={(value) =>
                    update("selectivityLimitKa", value)
                  }
                />
              )}

              <label className="space-y-2">
                <span className="text-sm font-bold text-slate-700">
                  Référence preuve de filiation
                </span>
                <input
                  value={form.backupCascadingEvidenceReference}
                  onChange={(event) =>
                    update(
                      "backupCascadingEvidenceReference",
                      event.target.value,
                    )
                  }
                  placeholder="Table constructeur de filiation"
                  className="h-12 w-full rounded-2xl border border-slate-200 px-4 text-sm font-semibold outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
                />
              </label>

              <NumericField
                label="Limite de filiation déclarée"
                value={form.backupCascadingLimitKa}
                unit="kA"
                min={0.01}
                step={0.1}
                onChange={(value) =>
                  update("backupCascadingLimitKa", value)
                }
              />
            </div>

            <div className="mt-7 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm leading-6 text-amber-950">
              La plateforme ne calcule pas la sélectivité à partir des
              seuls calibres. Elle vérifie uniquement la cohérence et la
              couverture du niveau de défaut par les preuves constructeur
              déclarées.
            </div>
          </div>

          {errorMessage && (
            <div className="flex items-start gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-5 text-sm text-rose-900">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
              <span>{errorMessage}</span>
            </div>
          )}

          <button
            type="button"
            onClick={analyzeProtection}
            disabled={loading}
            className="flex h-14 w-full items-center justify-center gap-3 rounded-2xl bg-gradient-to-r from-blue-700 to-violet-700 px-6 text-sm font-black uppercase tracking-[0.16em] text-white shadow-xl transition hover:scale-[1.01] disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-5 w-5 animate-spin" />
                Analyse en cours
              </>
            ) : (
              <>
                <ShieldCheck className="h-5 w-5" />
                Analyser la protection
              </>
            )}
          </button>
        </section>

        <section className="space-y-6">
          {!engineering ? (
            <div className="rounded-[30px] border border-dashed border-slate-300 bg-slate-50 p-8">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-950 text-white">
                <Network className="h-7 w-7" />
              </div>
              <h2 className="mt-6 text-2xl font-black text-slate-950">
                Résultat Vérification protection câble
              </h2>
              <p className="mt-4 text-sm leading-7 text-slate-600">
                Lance l’analyse pour obtenir le dispositif proposé, la
                coordination Ib / In / Iz, les fonctions couvertes, les
                données manquantes et la décision traçable.
              </p>
            </div>
          ) : (
            <>
              <div
                className={`rounded-[30px] border p-6 shadow-sm lg:p-8 ${statusClass(
                  decisionStatus,
                )}`}
              >
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="text-xs font-black uppercase tracking-[0.2em]">
                      Décision du moteur
                    </div>
                    <h2 className="mt-3 text-3xl font-black">
                      {humanStatus(decisionStatus)}
                    </h2>
                    <p className="mt-3 max-w-xl text-sm leading-6">
                      {engineering.decision?.is_final
                        ? "Décision finale établie avec les preuves disponibles."
                        : "Décision non finale : une ou plusieurs preuves techniques restent nécessaires."}
                    </p>
                  </div>

                  {engineering.decision?.is_final ? (
                    <CheckCircle2 className="h-10 w-10" />
                  ) : (
                    <AlertTriangle className="h-10 w-10" />
                  )}
                </div>
              </div>

              {qualification && (
                <div className="rounded-[30px] border border-slate-200 bg-white p-6 shadow-sm">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div className="max-w-3xl">
                      <div className="text-xs font-black uppercase tracking-[0.2em] text-slate-500">
                        Qualification de l’étude
                      </div>
                      <h3 className="mt-2 text-xl font-black text-slate-950">
                        {qualification.title}
                      </h3>
                      <p className="mt-2 text-sm leading-6 text-slate-600">
                        {qualification.summary}
                      </p>
                    </div>
                    <div className="rounded-2xl bg-slate-950 px-5 py-4 text-center text-white">
                      <div className="text-2xl font-black">
                        {qualification.evidence_completeness_percent}%
                      </div>
                      <div className="mt-1 text-[10px] font-black uppercase tracking-wide text-slate-300">
                        couverture démontrée
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    <div className="rounded-2xl bg-slate-50 p-4">
                      <div className="text-xs font-bold text-slate-500">
                        Fonctions vérifiées
                      </div>
                      <div className="mt-1 text-xl font-black text-slate-950">
                        {qualification.verified_function_count}/
                        {qualification.applicable_function_count}
                      </div>
                    </div>
                    <div className="rounded-2xl bg-slate-50 p-4">
                      <div className="text-xs font-bold text-slate-500">
                        Fonctions en attente
                      </div>
                      <div className="mt-1 text-xl font-black text-slate-950">
                        {qualification.pending_function_count}
                      </div>
                    </div>
                    <div className="rounded-2xl bg-slate-50 p-4">
                      <div className="text-xs font-bold text-slate-500">
                        Non-conformités
                      </div>
                      <div className="mt-1 text-xl font-black text-slate-950">
                        {qualification.critical_issue_count}
                      </div>
                    </div>
                    <div className="rounded-2xl bg-slate-50 p-4">
                      <div className="text-xs font-bold text-slate-500">
                        Validation finale
                      </div>
                      <div className="mt-1 text-sm font-black text-slate-950">
                        {qualification.final_validation_allowed
                          ? "AUTORISÉE"
                          : "BLOQUÉE"}
                      </div>
                    </div>
                  </div>

                  {qualification.required_actions.length > 0 && (
                    <details className="mt-4 rounded-2xl border border-amber-200 bg-amber-50 p-4">
                      <summary className="cursor-pointer text-sm font-black text-amber-950">
                        Actions de clôture ({qualification.required_actions.length})
                      </summary>
                      <div className="mt-3 grid gap-2 sm:grid-cols-2">
                        {qualification.required_actions.map((action) => (
                          <div
                            key={`${action.category}-${action.code}`}
                            className="rounded-xl border border-amber-200 bg-white p-3 text-xs leading-5 text-amber-950"
                          >
                            <b>{action.priority}</b> · {action.label}
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              )}

              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-2xl border border-slate-200 bg-white p-5">
                  <Gauge className="h-5 w-5 text-blue-600" />
                  <div className="mt-3 text-xs font-bold text-slate-500">
                    Courant de calcul
                  </div>
                  <div className="mt-1 text-xl font-black text-slate-950">
                    {overload?.ib_a ?? "—"} A
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-5">
                  <Activity className="h-5 w-5 text-emerald-600" />
                  <div className="mt-3 text-xs font-bold text-slate-500">
                    Ampacité corrigée Iz
                  </div>
                  <div className="mt-1 text-xl font-black text-slate-950">
                    {overload?.iz_a ?? "—"} A
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-5">
                  <ShieldCheck className="h-5 w-5 text-violet-600" />
                  <div className="mt-3 text-xs font-bold text-slate-500">
                    Protection
                  </div>
                  <div className="mt-1 text-xl font-black text-slate-950">
                    {selectedProtection?.protection_type || "—"}
                  </div>
                  <div className="mt-1 text-xs text-slate-500">
                    {selectedProtection?.rated_current_a ?? "—"} A
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-5">
                  <Zap className="h-5 w-5 text-amber-600" />
                  <div className="mt-3 text-xs font-bold text-slate-500">
                    Couverture
                  </div>
                  <div className="mt-1 text-xl font-black text-slate-950">
                    {coverage?.coverage_percent ?? 0} %
                  </div>
                </div>
              </div>

              <div className="rounded-[30px] border border-slate-200 bg-white p-6 shadow-sm">
                <div className="text-xs font-black uppercase tracking-[0.2em] text-slate-500">
                  Sélection et contraintes
                </div>

                <dl className="mt-5 grid gap-4 sm:grid-cols-2">
                  <div className="rounded-2xl bg-slate-50 p-4">
                    <dt className="text-xs font-bold text-slate-500">
                      Norme appareil
                    </dt>
                    <dd className="mt-1 font-black text-slate-950">
                      {selection?.standard || "À confirmer"}
                    </dd>
                  </div>
                  <div className="rounded-2xl bg-slate-50 p-4">
                    <dt className="text-xs font-bold text-slate-500">
                      Courbe / déclencheur
                    </dt>
                    <dd className="mt-1 font-black text-slate-950">
                      {selection?.curve ||
                        selection?.product_family_reference ||
                        "Réglable / constructeur"}
                    </dd>
                  </div>
                  <div className="rounded-2xl bg-slate-50 p-4">
                    <dt className="text-xs font-bold text-slate-500">
                      Condition Ib ≤ In ≤ Iz
                    </dt>
                    <dd className="mt-1 font-black text-slate-950">
                      {overload?.ib_le_in_le_iz === true
                        ? "Respectée"
                        : overload?.ib_le_in_le_iz === false
                          ? "Non respectée"
                          : "Non démontrée"}
                    </dd>
                  </div>
                  <div className="rounded-2xl bg-slate-50 p-4">
                    <dt className="text-xs font-bold text-slate-500">
                      Pouvoir de coupure
                    </dt>
                    <dd className="mt-1 font-black text-slate-950">
                      {breaking?.available_ka ?? "—"} kA / requis{" "}
                      {breaking?.required_ka ?? "—"} kA
                    </dd>
                  </div>
                </dl>
              </div>

              {assessmentEntries.length > 0 && (
                <div>
                  <div className="mb-4 text-xs font-black uppercase tracking-[0.2em] text-slate-500">
                    Fonctions de protection
                  </div>
                  <div className="grid gap-4 md:grid-cols-2">
                    {assessmentEntries.map(([code, assessment]) => (
                      <AssessmentCard
                        key={code}
                        code={code}
                        assessment={assessment}
                      />
                    ))}
                  </div>
                </div>
              )}

              {motorCoordination && (
                <div className="rounded-[30px] border border-blue-200 bg-blue-50 p-6">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div>
                      <div className="text-xs font-black uppercase tracking-[0.2em] text-blue-700">
                        Coordination démarreur moteur
                      </div>
                      <h3 className="mt-2 text-xl font-black text-blue-950">
                        {humanStatus(motorCoordination.status)}
                      </h3>
                    </div>
                    <div className="rounded-full border border-blue-300 bg-white px-3 py-1 text-xs font-black text-blue-800">
                      {motorCoordination.contract_version ||
                        "Contrat non indiqué"}
                    </div>
                  </div>

                  <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-2 xl:grid-cols-4">
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Type / catégorie
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {motorCoordination.coordination_type ||
                          "—"}{" "}
                        /{" "}
                        {motorCoordination.utilization_category ||
                          "—"}
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Contacteur Ie / relais
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {motorCoordination.ratings
                          ?.contactor_operational_current_a ??
                          "—"}{" "}
                        /{" "}
                        {motorCoordination.ratings
                          ?.overload_setting_a ?? "—"}{" "}
                        A
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        SCPD
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {motorCoordination.ratings
                          ?.scpd_rated_current_a ?? "—"}{" "}
                        A
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Défaut couvert / projet
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {motorCoordination.ratings
                          ?.declared_coordination_fault_level_ka ??
                          "—"}{" "}
                        /{" "}
                        {motorCoordination.ratings
                          ?.installation_fault_current_max_ka ??
                          "—"}{" "}
                        kA
                      </dd>
                    </div>
                  </dl>

                  <div className="mt-5 grid gap-3 md:grid-cols-2">
                    {Object.entries(
                      motorCoordination.checks || {},
                    ).map(([check, value]) => (
                      <div
                        key={check}
                        className="flex items-center justify-between gap-3 rounded-2xl border border-blue-200 bg-white p-4 text-sm"
                      >
                        <span className="font-bold text-slate-700">
                          {check.replaceAll("_", " ")}
                        </span>
                        <span className="font-black text-slate-950">
                          {value === null
                            ? "—"
                            : value
                              ? "OK"
                              : "NON"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {residualCurrent && (
                <div className="rounded-[30px] border border-cyan-200 bg-cyan-50 p-6">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div>
                      <div className="text-xs font-black uppercase tracking-[0.2em] text-cyan-800">
                        Preuve DDR / RCD
                      </div>
                      <h3 className="mt-2 text-xl font-black text-cyan-950">
                        {humanStatus(residualCurrent.status)}
                      </h3>
                    </div>
                    <div className="rounded-full border border-cyan-300 bg-white px-3 py-1 text-xs font-black text-cyan-900">
                      {residualCurrent.contract_version ||
                        "Contrat non indiqué"}
                    </div>
                  </div>

                  <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-2 xl:grid-cols-4">
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Type / IΔn
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {residualCurrent.device?.type || "—"} /{" "}
                        {residualCurrent.device
                          ?.rated_residual_current_ma ?? "—"}{" "}
                        mA
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        RA × IΔn
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {residualCurrent.earthing_context
                          ?.prospective_touch_voltage_v ?? "—"}{" "}
                        V
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Limite UL
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {residualCurrent.earthing_context
                          ?.touch_voltage_limit_v ?? "—"}{" "}
                        V
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Temps déclaré / projet
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {residualCurrent.time_context
                          ?.declared_operating_time_s ?? "—"}{" "}
                        /{" "}
                        {residualCurrent.time_context
                          ?.design_disconnection_time_s ?? "—"}{" "}
                        s
                      </dd>
                    </div>
                  </dl>

                  <div className="mt-5 grid gap-3 md:grid-cols-2">
                    {Object.entries(
                      residualCurrent.checks || {},
                    ).map(([check, value]) => (
                      <div
                        key={check}
                        className="flex items-center justify-between gap-3 rounded-2xl border border-cyan-200 bg-white p-4 text-sm"
                      >
                        <span className="font-bold text-slate-700">
                          {check.replaceAll("_", " ")}
                        </span>
                        <span className="font-black text-slate-950">
                          {value === true
                            ? "OK"
                            : value === false
                              ? "NON"
                              : "N/A"}
                        </span>
                      </div>
                    ))}
                  </div>

                  {residualCurrent.decision_policy && (
                    <p className="mt-5 text-xs leading-6 text-cyan-950">
                      {residualCurrent.decision_policy}
                    </p>
                  )}
                </div>
              )}

              {tripUnitSettings && (
                <div className="rounded-[30px] border border-emerald-200 bg-emerald-50 p-6">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div>
                      <div className="text-xs font-black uppercase tracking-[0.2em] text-emerald-700">
                        Réglages du déclencheur
                      </div>
                      <h3 className="mt-2 text-xl font-black text-emerald-950">
                        {humanStatus(tripUnitSettings.status)}
                      </h3>
                    </div>
                    <div className="rounded-full border border-emerald-300 bg-white px-3 py-1 text-xs font-black text-emerald-800">
                      {tripUnitSettings.contract_version ||
                        "Contrat non indiqué"}
                    </div>
                  </div>

                  <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-2 xl:grid-cols-4">
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Profil
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {tripUnitSettings.profile || "—"}
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Ir
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {tripUnitSettings.settings
                          ?.long_time_pickup_a ?? "—"}{" "}
                        A
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Isd / Ii
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {tripUnitSettings.settings
                          ?.short_time_pickup_a ?? "—"}{" "}
                        /{" "}
                        {tripUnitSettings.settings
                          ?.instantaneous_pickup_a ?? "—"}{" "}
                        A
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Temps maximal déclaré
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {tripUnitSettings.settings
                          ?.declared_max_clearing_time_s ?? "—"}{" "}
                        s
                      </dd>
                    </div>
                  </dl>

                  <div className="mt-5 grid gap-3 md:grid-cols-2">
                    {Object.entries(
                      tripUnitSettings.checks || {},
                    ).map(([check, value]) => (
                      <div
                        key={check}
                        className="flex items-center justify-between gap-3 rounded-2xl border border-emerald-200 bg-white p-4 text-sm"
                      >
                        <span className="font-bold text-slate-700">
                          {check.replaceAll("_", " ")}
                        </span>
                        <span className="font-black text-slate-950">
                          {value === true
                            ? "OK"
                            : value === false
                              ? "NON"
                              : "N/A"}
                        </span>
                      </div>
                    ))}
                  </div>

                  {tripUnitSettings.decision_policy && (
                    <p className="mt-5 text-xs leading-6 text-emerald-900">
                      {tripUnitSettings.decision_policy}
                    </p>
                  )}
                </div>
              )}

              {coordination && (
                <div className="rounded-[30px] border border-indigo-200 bg-indigo-50 p-6">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <div>
                      <div className="text-xs font-black uppercase tracking-[0.2em] text-indigo-700">
                        Coordination aval / amont
                      </div>
                      <h3 className="mt-2 text-xl font-black text-indigo-950">
                        {humanStatus(coordination.status)}
                      </h3>
                    </div>
                    <div className="rounded-full border border-indigo-300 bg-white px-3 py-1 text-xs font-black text-indigo-800">
                      {coordination.contract_version || "Contrat non indiqué"}
                    </div>
                  </div>

                  <div className="mt-5 grid gap-4 md:grid-cols-2">
                    <div className="rounded-2xl border border-indigo-200 bg-white p-4">
                      <div className="text-xs font-bold text-slate-500">
                        Sélectivité
                      </div>
                      <div className="mt-2 font-black text-slate-950">
                        {humanStatus(
                          coordination.selectivity_status,
                        )}
                      </div>
                      <div className="mt-2 text-xs leading-5 text-slate-600">
                        Preuve :{" "}
                        {coordination.selectivity_evidence
                          ?.reference || "non fournie"}
                        {" · "}limite :{" "}
                        {coordination.selectivity_evidence
                          ?.declared_limit_ka ?? "—"}{" "}
                        kA
                      </div>
                    </div>

                    <div className="rounded-2xl border border-indigo-200 bg-white p-4">
                      <div className="text-xs font-bold text-slate-500">
                        Filiation / cascading
                      </div>
                      <div className="mt-2 font-black text-slate-950">
                        {humanStatus(
                          coordination.backup_cascading_status,
                        )}
                      </div>
                      <div className="mt-2 text-xs leading-5 text-slate-600">
                        Preuve :{" "}
                        {coordination.backup_cascading_evidence
                          ?.reference || "non fournie"}
                        {" · "}limite :{" "}
                        {coordination.backup_cascading_evidence
                          ?.declared_limit_ka ?? "—"}{" "}
                        kA
                      </div>
                    </div>
                  </div>

                  <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-3">
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Calibre aval
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {coordination.downstream_rated_current_a ?? "—"} A
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Calibre amont
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {coordination.upstream_rated_current_a ?? "—"} A
                      </dd>
                    </div>
                    <div className="rounded-2xl bg-white p-4">
                      <dt className="text-xs font-bold text-slate-500">
                        Hiérarchie des calibres
                      </dt>
                      <dd className="mt-1 font-black text-slate-950">
                        {coordination.rating_hierarchy_ok === true
                          ? "Cohérente"
                          : coordination.rating_hierarchy_ok === false
                            ? "À revoir"
                            : "Non évaluée"}
                      </dd>
                    </div>
                  </dl>

                  {coordination.decision_policy && (
                    <p className="mt-5 text-xs leading-6 text-indigo-900">
                      {coordination.decision_policy}
                    </p>
                  )}
                </div>
              )}

              {missingData.length > 0 && (
                <div className="rounded-[30px] border border-amber-200 bg-amber-50 p-6">
                  <div className="flex items-center gap-2 text-sm font-black text-amber-950">
                    <AlertTriangle className="h-5 w-5" />
                    Données encore nécessaires
                  </div>
                  <div className="mt-4 flex flex-wrap gap-2">
                    {missingData.map((item) => (
                      <span
                        key={item}
                        className="rounded-full border border-amber-300 bg-white px-3 py-1 text-xs font-bold text-amber-900"
                      >
                        {item}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="rounded-[30px] border border-slate-800 bg-slate-950 p-6 text-white">
                <div className="text-xs font-black uppercase tracking-[0.2em] text-cyan-300">
                  Traçabilité
                </div>
                <div className="mt-5 grid gap-4 text-sm sm:grid-cols-2">
                  <div>
                    <div className="text-slate-400">Contrat</div>
                    <div className="mt-1 font-bold">
                      {traceability?.contract_version || "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-slate-400">Moteur</div>
                    <div className="mt-1 font-bold">
                      {traceability?.engine_version || "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-slate-400">Origine Icc max</div>
                    <div className="mt-1 font-bold">
                      {traceability?.input_origins?.fault_current_max_ka ||
                        "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-slate-400">Origine Icc min</div>
                    <div className="mt-1 font-bold">
                      {traceability?.input_origins?.fault_current_min_ka ||
                        "—"}
                    </div>
                  </div>
                </div>
                <p className="mt-5 text-xs leading-6 text-slate-400">
                  {traceability?.decision_policy}
                </p>
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  )
}
