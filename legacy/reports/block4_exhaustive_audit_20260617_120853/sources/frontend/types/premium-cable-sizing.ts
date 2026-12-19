export interface PremiumCableSizingRequest {
  input_mode: string
  power_kw?: number | null
  power_kva?: number | null
  current_a?: number | null
  voltage_v: number
  power_factor?: number | null
  system_type: string
  current_type: string
  conductor_material: string
  insulation_type: string
  installation_method: string
  ambient_temperature_c: number
  grouped_circuits: number
  cable_length_m: number
  max_voltage_drop_percent: number
  fault_current_ka: number
  fault_duration_s: number
  earthing_system: string
  load_type: string
  environment: string
  thdi_percent: number
  future_margin_percent: number
  efficiency?: number | null
  parallel_cables: number
}
