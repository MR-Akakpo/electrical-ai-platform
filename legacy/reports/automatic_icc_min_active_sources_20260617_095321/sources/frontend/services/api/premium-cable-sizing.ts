import axios from "axios"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export async function runPremiumCableSizing(payload: any) {
  try {
    const response = await axios.post(
      `${API_URL}/engineering/cable-sizing/analysis`,
      payload
    )

    const data = response.data || {}
    const selected = data.selected_cable || data.optimized_cable?.selected || {}

    return {
      ...data,
      selected_cable: selected,
      optimized_cable: {
        ...(data.optimized_cable || {}),
        selected,
        section_mm2: selected.section_mm2,
        solution_label: selected.solution_label,
        parallel_count: selected.parallel_count,
        corrected_ampacity_total_a: selected.corrected_ampacity_total_a,
        voltage_drop_percent: selected.voltage_drop_percent,
      },
    }
  } catch (error: any) {
    console.error("PREMIUM_CABLE_422_DETAIL", {
      payload,
      status: error?.response?.status,
      data: error?.response?.data,
    })
    throw error
  }
}
