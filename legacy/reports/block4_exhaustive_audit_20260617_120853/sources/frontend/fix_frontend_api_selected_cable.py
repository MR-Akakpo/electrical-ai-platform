from pathlib import Path

p = Path("services/api/premium-cable-sizing.ts")

p.write_text(r'''import axios from "axios"

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"

export async function runPremiumCableSizing(payload: any) {
  const response = await axios.post(
    `${API_URL}/engineering/cable-sizing/analysis`,
    payload
  )

  const data = response.data

  // IMPORTANT :
  // Ne jamais écraser selected_cable par comparative_analysis.recommended_solution.
  // selected_cable est la décision backend officielle.
  return data
}
''', encoding="utf-8")

print("FRONTEND_API_SELECTED_CABLE_TRUST_BACKEND_OK")
