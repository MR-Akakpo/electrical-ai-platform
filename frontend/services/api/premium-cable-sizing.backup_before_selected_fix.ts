import axios from "axios"

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"

export async function runPremiumCableSizing(payload: any) {
  try {
    const response = await axios.post(
      `${API_URL}/engineering/cable-sizing/analysis`,
      payload
    )

  const data = response.data

  // IMPORTANT :
  // Ne jamais écraser selected_cable par comparative_analysis.recommended_solution.
  // selected_cable est la décision backend officielle.
  return data
  } catch (error: any) {
    console.error("PREMIUM_CABLE_422_DETAIL", {
      payload,
      status: error?.response?.status,
      data: error?.response?.data,
    })
    throw error
  }
}
