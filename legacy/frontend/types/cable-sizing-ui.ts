import type { Dispatch, SetStateAction } from "react"

export type Language = "fr" | "en"

export type SupplySourceType =
  | ""
  | "public_grid"
  | "transformer"
  | "generator"
  | "ups"
  | "upstream_panel"
  | "external_values"

export interface CableSizingFormData {
  input_mode: string
  power_kw: number
  power_kva: number
  current_a: number
  voltage_v: number
  frequency_hz: number
  power_factor: number
  efficiency: number
  current_type: string
  system_type: string

  standard_profile: "LEGACY_SCHNEIDER_2009" | "NF_C15_100_2024"
  reference_method: "" | "A1" | "A2" | "B1" | "B2" | "C" | "E" | "F" | "G" | "D1" | "D2"
  cable_family: "multicore" | "single_core"
  single_core_arrangement: "touching" | "trefoil" | "spaced"
  buried_installation_type: "duct" | "direct_buried"
  tray_type: "perforated" | "non_perforated"

  installation_method: string
  ambient_temperature_c: number
  grouped_circuits: number
  cable_length_m: number
  future_margin_percent: number

  conductor_material: string
  insulation_type: string
  earthing_system: string
  environment: string

  equipment_type: string
  load_type?: string
  load_behavior: string
  criticality: string
  duty_mode: string
  inrush_current_multiplier: number | null
  inrush_duration_ms: number | null
  motor_starting_method: string | null
  external_overload_protection: boolean | null
  redundancy: string

  icc_source_mode: "manual" | "auto"
  source_type: SupplySourceType | string
  fault_current_ka: number | null
  transformer_kva: number | null
  transformer_uk_percent: number | null
  transformer_voltage_v: number | null
  transformer_copper_losses_w: number | null
  upstream_network_scc_mva: number | null
  upstream_cable_length_m: number
  upstream_cable_section_mm2: number
  upstream_cable_material: string
  upstream_parallel_count: number
  fault_current_min_ka: number | null
  fault_duration_s: number | null
  arc_flash_risk: string

  dc_time_constant_ms: number | null
  dc_poles_in_series: number | null
  dc_grounding: string
  earth_electrode_resistance_ohm: number | null

  manufacturer_product_reference: string
  trip_unit_settings_complete: boolean
  upstream_protection_reference: string
  upstream_protection_settings_complete: boolean

  thdi_percent: number
  harmonic_data_mode?: "unavailable" | "measured" | "engine_estimate"
  thdv_percent: number
  dominant_harmonic_order: number
  neutral_present: boolean | null
  neutral_oversizing_percent: number
  harmonic_filter: string

  max_voltage_drop_percent: number
  parallel_cables: number

  harmonic_spectrum_percent?: Array<{
    order: number
    amplitude_percent: number | string
  }>
}

export type SetCableSizingFormData = Dispatch<SetStateAction<CableSizingFormData>>
export type NumericInputValue = number | null | undefined | ""

export interface CorrectionFactors {
  selection_letter?: string
  K_final?: number
  K1?: number
  K2?: number
  K3?: number
  K4?: number
  K5?: number
  K6?: number
  K7?: number
  Kn?: number
  Ks?: number
  formula?: string
}

export interface ProtectionDevice {
  protection_type?: string
  rated_current_a?: number
  breaking_capacity_ka?: number
  protection_engineering?: ProtectionEngineering
}

export interface CableOption {
  section_mm2?: number
  parallel_count?: number
  solution?: string
  solution_label?: string
  corrected_ampacity_a?: number
  corrected_ampacity_total_a?: number
  iz_total_a?: number
  voltage_drop_percent?: number
  short_circuit_withstand_ka?: number
  effective_fault_duration_s?: number | null
  dominant_constraint?: string
  compliant?: boolean
  protection?: ProtectionDevice
}

export interface FunctionalAssessment {
  status?: string | null
  strategy?: string
  recommended_waveform_class?: string | null
  missing_data?: string[]
}

export interface SelectivityAssessment extends FunctionalAssessment {
  selectivity_status?: unknown
  backup_cascading_status?: unknown
}

export interface FunctionalAssessments {
  earth_fault?: FunctionalAssessment
  residual_current?: FunctionalAssessment
  neutral_harmonics?: FunctionalAssessment
  source_behaviour?: FunctionalAssessment
  voltage_frequency_scope?: FunctionalAssessment
  service_context?: FunctionalAssessment
  dc_application?: FunctionalAssessment
  motor_coordination?: FunctionalAssessment
  transformer_protection?: FunctionalAssessment
  generator_protection?: FunctionalAssessment
  power_electronic_source?: FunctionalAssessment
  selectivity_and_backup?: SelectivityAssessment
  trip_unit_settings?: FunctionalAssessment
}

export interface TripSettings {
  long_time_pickup_ir_min_a?: number
  long_time_pickup_ir_max_a?: number
  short_time_pickup_min_a?: number
  instantaneous_pickup_max_a_for_fault_proof?: number
}

export interface ProtectionSelection {
  standard?: string
  product_family_reference?: string
  curve?: string
  curve_image?: string
  curve_application?: string
  curve_limits?: {
    min?: number
    max?: number
  }
  reference_temperature_c?: number | string | null
  setting_constraints?: TripSettings
}

export type ProtectionQualificationStatus =
  | "VERIFIED"
  | "NON_COMPLIANT"
  | "INSUFFICIENT_DATA"
  | "MANUFACTURER_DATA_REQUIRED"
  | "ENGINEERING_REVIEW_REQUIRED"
  | "NOT_VERIFIED"
  | "OUT_OF_SCOPE"

export interface ProtectionQualificationCategory {
  code: string
  title: string
  group: "CORE" | "EVIDENCE" | "CONTEXT"
  status: ProtectionQualificationStatus | "NOT_APPLICABLE"
  raw_status: string
  severity: "CRITICAL" | "HIGH" | "WARNING" | "OK" | "INFO"
  applicable: boolean
  verified: boolean
  blocking_for_final_validation: boolean
  message: string
  missing_data: string[]
  failed_checks: string[]
}

export interface ProtectionQualificationAction {
  code: string
  category: string
  priority: "CRITICAL" | "HIGH" | "MEDIUM"
  blocking: boolean
  label: string
}

export interface ProtectionEngineeringQualification {
  contract_version: "PROTECTION_ENGINEERING_QUALIFICATION_V1"
  status: ProtectionQualificationStatus
  title: string
  summary: string
  calculation_allowed: boolean
  report_allowed: boolean
  final_validation_allowed: boolean
  decision_is_final: boolean
  decision_is_compliant: boolean | null
  applicable_function_count: number
  verified_function_count: number
  pending_function_count: number
  critical_issue_count: number
  blocking_action_count: number
  evidence_completeness_percent: number
  categories: ProtectionQualificationCategory[]
  required_actions: ProtectionQualificationAction[]
  evidence_status: {
    fault_current_min_available: boolean
    fault_current_min_provenance_available: boolean
    exact_device_reference_available: boolean
    trip_unit_evidence_verified: boolean
    coordination_evidence_verified: boolean
  }
  traceability: {
    engine_version?: string
    protection_contract_version?: string
    qualification_contract_version: string
    decision_policy: string
  }
}

export interface ProtectionEngineering {
  engineering_qualification?: ProtectionEngineeringQualification
  selection?: ProtectionSelection
  curve_analysis?: {
    magnetic_guaranteed?: boolean
    magnetic_possible?: boolean
  }
  overload_check?: {
    ib_le_in_le_iz?: boolean
    i2_le_1_45_iz?: boolean
  }
  breaking_capacity_check?: {
    designation?: string
    available_ka?: number
    required_ka?: number
    compliant?: boolean
  }
  selected_device?: ProtectionDevice
  application_profile?: {
    label?: string
    code?: string
    architectures?: string[]
  }
  engineering_context?: unknown
  functional_assessments?: FunctionalAssessments
  coverage_summary?: {
    verified_count?: number
    covered_count?: number
    applicable_count?: number
    total_count?: number
    coverage_percent?: number
    pending_functions?: string[]
  }
  decision?: {
    status?: string
    is_final?: boolean
    is_compliant?: boolean | null
  }
  overall_status?: string
  traceability?: {
    contract_version?: string
    engine_version?: string
    input_origins?: {
      fault_current_max_ka?: string
      fault_current_min_ka?: string
    }
    decision_policy?: string
  }
  adjustable_trip_constraints?: TripSettings
  missing_data?: string[]
  fault_currents?: {
    fault_current_min_ka?: number | null
    fault_current_min_source?: string
    fault_current_max_ka?: number
  }
  fault_duration?: {
    design_fault_duration_s?: number | null
  }
  manufacturer_limits?: {
    i2t_required_above_20_in?: boolean
  }
  selection_reasons?: string[]
}

export interface ShortCircuitResult {
  icc_aval_ka?: number
  icc_amont_selected_ka?: number
  section_selected?: number
  length_selected_m?: number
  method?: string
}

export interface BreakingCapacityResult {
  status?: string
  icc_ka?: number
  breaking_capacity_ka?: number
  margin_ka?: number
}

export interface CableSizingResult {
  selected_cable?: CableOption | null
  optimized_cable?: {
    selected?: CableOption | null
    section_mm2?: number
    solution_label?: string
    parallel_count?: number
    corrected_ampacity_total_a?: number
    voltage_drop_percent?: number
  }
  evaluated_options?: CableOption[]
  compliant_options?: unknown[]
  correction_factors?: CorrectionFactors
  global_correction_factor?: number
  required_current_with_margin_a?: number
  current?: number
  design_current_a?: number
  protection_engineering?: ProtectionEngineering
  short_circuit_schneider_a50?: ShortCircuitResult
  icc_aval_max_ka?: number | null
  icc_min_end_ka?: number | null
  icc_min_end_calculation?: {
    status?: "USER_INPUT" | "NOT_CALCULATED" | string
    source?: string | null
    value_ka?: number | null
    a50_used_as_minimum?: boolean
    final_trip_proof_available?: boolean
  }
  breaking_capacity_schneider_check?: BreakingCapacityResult
  effective_icc_amont_ka?: number
  icc_amont_input_ka?: number
  icc_amont_calculation?: {
    requested_mode?: string
    mode?: string
    status?: string
    source?: string
    fallback_used?: boolean
    icc_max_ka?: number
    icc_amont_ka?: number
    missing_data?: string[]
    error?: string
  }
  comparative_analysis?: Record<string, unknown>
  input_summary?: Record<string, unknown>
  engineering_alerts?: unknown[]
  references?: unknown[]
  calculation_method_notes?: Record<string, unknown>
  [key: string]: unknown

  study_scope?: "cable_only" | "cable_with_protection"
  protection_required?: boolean
  include_protection_validation?: boolean
  report_profile?: "CABLE_SIZING_ONLY" | "CABLE_AND_PROTECTION"
  harmonic_analysis?: {
    mode?: string
    spectrum?: Array<{ order: number; amplitude_percent: number }>
    dominant_harmonic_order?: number | null
    dominant_harmonic_percent?: number | null
    dominant_harmonic_frequency_hz?: number | null
  }
}
