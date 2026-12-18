import type {
  ShortCircuitEngineeringRequest,
  ShortCircuitEngineeringResponse,
} from "@/types/short-circuit-engineering"

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000"

const SHORT_CIRCUIT_STUDY_ENDPOINT =
  "/engineering/short-circuit/study"

export async function runShortCircuitEngineeringStudy(
  payload: ShortCircuitEngineeringRequest,
): Promise<ShortCircuitEngineeringResponse> {
  const response = await fetch(
    `${API_BASE_URL}${SHORT_CIRCUIT_STUDY_ENDPOINT}`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    },
  )

  if (!response.ok) {
    let detail = "Short-Circuit Engineering request failed"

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
      detail =
        `Short-Circuit Engineering request failed ` +
        `(${response.status})`
    }

    throw new Error(detail)
  }

  return response.json() as Promise<
    ShortCircuitEngineeringResponse
  >
}
