export type ShortCircuitStudyMode =
  | "transformer_screening"
  | "declared_fault_levels"
  | "iec60909"

export type ShortCircuitSourceType =
  | "utility"
  | "transformer"
  | "generator"
  | "ups"
  | "mixed"

export interface ShortCircuitEngineeringRequest {
  study_mode: ShortCircuitStudyMode
  source_type: ShortCircuitSourceType
  current_type: "AC"
  phase_system: "three_phase"
  voltage_v: number
  frequency_hz: number

  transformer_power_kva: number | null
  transformer_impedance_percent: number | null
  xr_ratio: number | null

  breaker_capacity_ka: number | null
  fault_duration_s: number | null | null

  declared_ik_max_ka: number | null
  declared_ik_min_ka: number | null

  evidence_reference: string | null
  calculation_reference: string | null
  assumptions_acknowledged: boolean
}

export interface ShortCircuitDecision {
  status: string
  is_final: boolean
  claim_level: string
  reason: string
}

export interface ShortCircuitMethod {
  code?: string
  status?: string
  standard?: string | null
  source_engine?: string
  evidence_reference?: string
  [key: string]: unknown
}

export interface ShortCircuitResults {
  transformer_impedance_ohm?: number | null
  ik_max_ka?: number | null
  ik_min_ka?: number | null
  peak_current_ka?: number | null
  thermal_stress_ka2s?: number | null
  breaking_capacity_analysis?: Record<
    string,
    unknown
  > | null
  legacy_recommendations?: string[]
  [key: string]: unknown
}

export interface ShortCircuitTraceability {
  input_source?: string
  calculation_reference?: string | null
  evidence_reference?: string | null
  assumptions_acknowledged?: boolean
  legacy_short_circuit_engine_reused?: boolean
  iec60909_claimed?: boolean
  contract_version?: string
  engine_version?: string
  [key: string]: unknown
}

export interface ShortCircuitEngineeringResponse {
  module: "SHORT_CIRCUIT_ENGINEERING"
  contract_version: string
  engine_version: string
  decision: ShortCircuitDecision
  study_mode: ShortCircuitStudyMode
  source_type: ShortCircuitSourceType
  calculation_performed: boolean
  normative_claim: boolean
  method: ShortCircuitMethod
  results: ShortCircuitResults
  missing_fields: string[]
  warnings: string[]
  traceability: ShortCircuitTraceability
}
