export interface CableSizingRequest {
  power_kw: number
  voltage_v: number
  power_factor: number
  installation_method: string
  conductor_material: string
  insulation_type: string
  ambient_temperature_c: number
  cable_length_m: number
  voltage_drop_percent_limit: number
  system_type: string
}

export interface CableSizingResponse {
  recommended_section_mm2: number
  design_current_a: number
  voltage_drop_percent: number
  recommendations: string[]
}
