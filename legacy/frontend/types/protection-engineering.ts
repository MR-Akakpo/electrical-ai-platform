import type {
  ProtectionEngineering,
} from "@/types/cable-sizing-ui"

export type ProtectionCurrentType = "AC" | "DC"
export type ProtectionSystemType =
  | "three_phase"
  | "single_phase"
  | "dc"

export type ProtectionSelectivityEvidenceType =
  | "NONE"
  | "PARTIAL"
  | "TOTAL"

export type ProtectionTripFunctionProfile =
  | "NONE"
  | "LI"
  | "LSI"
  | "LSIG"

export type ProtectionMotorCoordinationType =
  | "NONE"
  | "TYPE_1"
  | "TYPE_2"

export type ProtectionMotorUtilizationCategory =
  | "NONE"
  | "AC_3"
  | "AC_4"
  | "DC_3"
  | "DC_5"
  | "MANUFACTURER_SPECIFIED"

export type ProtectionPowerElectronicSourceTopology =
  | "NONE"
  | "ONLINE_DOUBLE_CONVERSION"
  | "LINE_INTERACTIVE"
  | "STATIC_INVERTER"
  | "RECTIFIER_DC"
  | "MANUFACTURER_SPECIFIED"

export type ProtectionResidualCurrentDeviceType =
  | "NONE"
  | "AC"
  | "A"
  | "F"
  | "B"
  | "B_PLUS"
  | "MANUFACTURER_SPECIFIED"

export type ProtectionDeviceType =
  | "MCB"
  | "MCCB"
  | "ACB"
  | "DC_BREAKER_OR_FUSE"
  | "DC_PROTECTION"

export interface ProtectionEngineeringAnalysisRequest {
  current_type: ProtectionCurrentType
  system_type: ProtectionSystemType
  voltage_v: number
  frequency_hz: number
  load_type: string

  protection_type: ProtectionDeviceType
  rated_current_a: number
  breaking_capacity_ka: number | null

  design_current_a: number
  corrected_ampacity_a: number
  fault_current_max_ka: number
  fault_current_min_ka: number | null
  design_fault_duration_s: number | null

  inrush_current_multiplier: number | null
  inrush_duration_ms: number | null
  motor_starting_method: string | null
  external_overload_protection: boolean | null
  motor_coordination_evidence_complete: boolean
  motor_coordination_type:
    ProtectionMotorCoordinationType
  motor_contactor_reference: string | null
  motor_contactor_utilization_category:
    ProtectionMotorUtilizationCategory
  motor_contactor_operational_current_a: number | null
  motor_overload_device_reference: string | null
  motor_overload_setting_a: number | null
  motor_scpd_reference: string | null
  motor_scpd_rated_current_a: number | null
  motor_coordination_evidence_reference: string | null
  motor_coordination_fault_level_ka: number | null

  transformer_protection_evidence_complete: boolean
  transformer_reference: string | null
  transformer_rated_power_kva: number | null
  transformer_primary_voltage_v: number | null
  transformer_secondary_voltage_v: number | null
  transformer_vector_group: string | null
  transformer_impedance_percent: number | null
  transformer_inrush_multiplier: number | null
  transformer_inrush_duration_ms: number | null
  transformer_protection_evidence_reference: string | null
  transformer_protection_fault_level_ka: number | null

  generator_protection_evidence_complete: boolean
  generator_reference: string | null
  generator_rated_power_kva: number | null
  generator_rated_voltage_v: number | null
  generator_subtransient_fault_current_ka: number | null
  generator_subtransient_duration_ms: number | null
  generator_transient_fault_current_ka: number | null
  generator_transient_duration_ms: number | null
  generator_steady_fault_current_ka: number | null
  generator_decrement_curve_reference: string | null
  generator_protection_evidence_reference: string | null
  generator_protection_fault_level_ka: number | null
  generator_declared_clearing_time_s: number | null

  power_electronic_source_evidence_complete: boolean
  power_electronic_source_reference: string | null
  power_electronic_source_topology:
    ProtectionPowerElectronicSourceTopology
  power_electronic_rated_power_kva: number | null
  power_electronic_rated_voltage_v: number | null
  power_electronic_current_limit_a: number | null
  power_electronic_current_limit_duration_ms: number | null
  power_electronic_protection_trip_current_a: number | null
  power_electronic_bypass_available: boolean
  power_electronic_bypass_fault_level_ka: number | null
  power_electronic_bypass_protection_reference: string | null
  power_electronic_protection_evidence_reference: string | null
  power_electronic_declared_clearing_time_s: number | null

  earthing_system: string
  environment: string
  source_type: string
  criticality: string
  duty_mode: string
  redundancy: string
  thdi_percent: number
  neutral_present: boolean | null
  neutral_oversizing_percent: number
  arc_flash_risk: string

  dc_time_constant_ms: number | null
  dc_poles_in_series: number | null
  dc_grounding: string
  earth_electrode_resistance_ohm: number | null

  residual_current_protection_present: boolean
  residual_current_settings_complete: boolean
  residual_current_device_type:
    ProtectionResidualCurrentDeviceType
  residual_operating_current_ma: number | null
  residual_device_reference: string | null
  residual_evidence_reference: string | null
  residual_declared_operating_time_s: number | null
  touch_voltage_limit_v: number

  manufacturer_product_reference: string | null
  trip_unit_settings_complete: boolean | null
  trip_unit_model_reference: string | null
  trip_curve_evidence_reference: string | null
  trip_function_profile: ProtectionTripFunctionProfile
  long_time_pickup_a: number | null
  long_time_delay_s: number | null
  short_time_pickup_a: number | null
  short_time_delay_s: number | null
  instantaneous_pickup_a: number | null
  ground_fault_pickup_a: number | null
  ground_fault_delay_s: number | null
  declared_max_clearing_time_s: number | null
  upstream_protection_reference: string | null
  upstream_protection_settings_complete: boolean | null
  upstream_rated_current_a: number | null

  selectivity_evidence_type:
    ProtectionSelectivityEvidenceType
  selectivity_evidence_reference: string | null
  selectivity_limit_ka: number | null

  backup_cascading_evidence_reference: string | null
  backup_cascading_limit_ka: number | null
}

export interface ProtectionEngineeringAnalysisResponse {
  module: "PROTECTION_ENGINEERING"
  endpoint_contract_version:
    "BLOCK4_PROTECTION_ENDPOINT_V1"
  engine_contract_version: string
  decision_status: string
  is_final: boolean
  analysis: ProtectionEngineering
}
