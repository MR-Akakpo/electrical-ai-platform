from pathlib import Path
import shutil

p = Path("services/api/premium-cable-sizing.ts")
backup = Path("services/api/premium-cable-sizing.backup_before_selected_fix.ts")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

start = s.find("export async function runPremiumCableSizing")
if start == -1:
    raise SystemExit("FUNCTION_NOT_FOUND")

new = r'''import axios from "axios"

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
'''

p.write_text(new, encoding="utf-8")
print("PREMIUM_API_SELECTED_CABLE_MAPPING_FIXED")
print("Backup:", backup)
