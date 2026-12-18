export interface PremiumCableSizingRequest {
  input_mode: string
  power_kw?: number | null
  power_kva?: number | null
  current_a?: number | null
  voltage_v: number
  frequency_hz?: number
  power_factor?: number | null
  system_type: string
  current_type: string
  conductor_material: string
  insulation_type: string
  installation_method: string
  ambient_temperature_c: number
  grouped_circuits: number
  buried_spacing?: string
  buried_layers?: number
  soil_nature?: string
  soil_temperature_c?: number
  cable_length_m: number
  max_voltage_drop_percent: number

  icc_source_mode: "manual" | "auto"
  source_type: string
  fault_current_ka: number | null
  transformer_kva?: number | null
  transformer_uk_percent?: number | null
  transformer_voltage_v?: number | null
  transformer_copper_losses_w?: number | null
  upstream_network_scc_mva?: number | null
  upstream_cable_length_m?: number
  upstream_cable_section_mm2?: number
  upstream_cable_material?: string
  upstream_parallel_count?: number
  fault_current_min_ka?: number | null
  fault_duration_s: number | null

  inrush_current_multiplier?: number | null
  inrush_duration_ms?: number | null
  motor_starting_method?: string | null
  external_overload_protection?: boolean | null

  earthing_system: string
  load_type: string
  environment: string
  criticality?: string
  duty_mode?: string
  redundancy?: string
  arc_flash_risk?: string

  thdi_percent: number
  neutral_present?: boolean | null
  neutral_oversizing_percent?: number

  dc_time_constant_ms?: number | null
  dc_poles_in_series?: number | null
  dc_grounding?: string

  earth_electrode_resistance_ohm?: number | null
  manufacturer_product_reference?: string | null
  trip_unit_settings_complete?: boolean | null
  upstream_protection_reference?: string | null
  upstream_protection_settings_complete?: boolean | null

  future_margin_percent: number
  efficiency?: number | null
  parallel_cables: number

  study_scope?: "cable_only" | "cable_with_protection"
  protection_required?: boolean
  thdv_percent?: number | null
  dominant_harmonic_order?: number | null
  harmonic_spectrum_percent?: Array<{
    order: number
    amplitude_percent: number
  }>
}

// NF2024_REFERENCE_METHOD_TYPES_M2

export type NF2024ReferenceMethod =
  | "A1"
  | "A2"
  | "B1"
  | "B2"
  | "C"
  | "E"
  | "F"
  | "G"
  | "D1"
  | "D2"

export interface NF2024ReferenceMethodResolveRequest {
  standard_profile: "NF_C15_100_2024"
  reference_method?: NF2024ReferenceMethod | null
  installation_method?: string | null
  cable_family?: "multicore" | "single_core" | null
  single_core_arrangement?:
    | "touching"
    | "trefoil"
    | "spaced"
    | null
  buried_installation_type?:
    | "duct"
    | "direct_buried"
    | null
  tray_type?:
    | "perforated"
    | "non_perforated"
    | null
}

export interface NF2024ReferenceMethodResolveResponse {
  standard_profile: "NF_C15_100_2024"
  reference_method: NF2024ReferenceMethod
  resolution_source: string
  installation_method: string | null
  cable_family: string | null
  single_core_arrangement: string | null
  buried_installation_type: string | null
  tray_type: string | null
  contract_version: string
  contract_status: string
  ampacity_table_status: string
}
