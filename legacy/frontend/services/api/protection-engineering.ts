import type {
  ProtectionEngineeringAnalysisRequest,
  ProtectionEngineeringAnalysisResponse,
} from "@/types/protection-engineering"

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000"

export async function runProtectionEngineeringAnalysis(
  payload: ProtectionEngineeringAnalysisRequest,
): Promise<ProtectionEngineeringAnalysisResponse> {
  const response = await fetch(
    `${API_BASE_URL}/engineering/protection/analysis`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    },
  )

  if (!response.ok) {
    let detail = "Protection Engineering request failed"

    try {
      const body = (await response.json()) as {
        detail?: string | Array<{ msg?: string }>
      }

      if (typeof body.detail === "string") {
        detail = body.detail
      } else if (Array.isArray(body.detail)) {
        detail = body.detail
          .map((item) => item.msg || "Invalid input")
          .join(" · ")
      }
    } catch {
      detail = `Protection Engineering request failed (${response.status})`
    }

    throw new Error(detail)
  }

  return response.json() as Promise<
    ProtectionEngineeringAnalysisResponse
  >
}
