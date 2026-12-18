export interface CableSizingRequest {

  power_kw: number

  voltage: number

  power_factor: number

  phase: string

  length_m: number

  temperature_factor: number

  grouping_factor: number

  installation_method: string

  material: string
}


export interface VoltageDrop {

  voltage_drop_v: number

  voltage_drop_percent: number
}


export interface ValidationResult {

  ampacity_ok: boolean

  voltage_drop_ok: boolean

  breaker_ok: boolean

  compliant: boolean
}


export interface OptimizedCable {

  section_mm2: number

  ampacity: number

  corrected_ampacity: number

  recommended_breaker_a: number

  short_circuit_capacity_a: number

  material: string

  voltage_drop: VoltageDrop

  validation: ValidationResult

  recommendations: string[]
}


export interface CableSizingResponse {

  current: number

  apparent_power_kva: number

  installation_method_factor: number

  optimized_cable: OptimizedCable
}