from pathlib import Path

p = Path("services/api/premium-cable-sizing.ts")
s = p.read_text(encoding="utf-8", errors="ignore")

old = '''export async function runPremiumCableSizing(payload: any) {
  const response = await axios.post(
    `${API_URL}/engineering/cable-sizing/analysis`,
    payload
  )'''

new = '''export async function runPremiumCableSizing(payload: any) {
  try {
    const response = await axios.post(
      `${API_URL}/engineering/cable-sizing/analysis`,
      payload
    )'''

if old not in s:
    raise SystemExit("BLOC API NON TROUVE")

s = s.replace(old, new, 1)

old2 = '''  return data
}'''

new2 = '''  return data
  } catch (error: any) {
    console.error("PREMIUM_CABLE_422_DETAIL", {
      payload,
      status: error?.response?.status,
      data: error?.response?.data,
    })
    throw error
  }
}'''

s = s.replace(old2, new2, 1)

p.write_text(s, encoding="utf-8")
print("AXIOS_422_DETAIL_LOG_ENABLED")
