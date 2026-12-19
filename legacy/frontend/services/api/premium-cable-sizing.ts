import axios from "axios"

import type { PremiumCableSizingRequest } from "@/types/premium-cable-sizing"
import type { CableOption, CableSizingResult } from "@/types/cable-sizing-ui"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
const DEFAULT_ERROR_MESSAGE = "Le dimensionnement n’a pas pu être exécuté."

type ValidationDetail = {
  msg?: string
  loc?: Array<string | number>
}

type EngineeringErrorDetail = {
  code?: string
  message?: string
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null
}

function detailMessage(detail: unknown): string | null {
  if (typeof detail === "string" && detail.trim()) {
    return detail.trim()
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (!isRecord(item)) return null

        const validation = item as ValidationDetail
        if (typeof validation.msg !== "string") return null

        const location = Array.isArray(validation.loc)
          ? validation.loc.filter((part) => part !== "body").join(".")
          : ""

        return location
          ? `${location} : ${validation.msg}`
          : validation.msg
      })
      .filter((message): message is string => Boolean(message))

    return messages.length > 0 ? messages.join(" · ") : null
  }

  if (isRecord(detail) && typeof detail.message === "string") {
    return detail.message
  }

  return null
}

export class PremiumCableSizingApiError extends Error {
  readonly status?: number
  readonly code?: string
  readonly detail?: unknown

  constructor(
    message: string,
    options?: {
      status?: number
      code?: string
      detail?: unknown
    },
  ) {
    super(message)
    this.name = "PremiumCableSizingApiError"
    this.status = options?.status
    this.code = options?.code
    this.detail = options?.detail
  }
}

export function getPremiumCableSizingErrorMessage(error: unknown): string {
  if (error instanceof PremiumCableSizingApiError) {
    return error.message
  }

  if (error instanceof Error && error.message.trim()) {
    return error.message
  }

  return DEFAULT_ERROR_MESSAGE
}

export async function runPremiumCableSizing(
  payload: PremiumCableSizingRequest,
): Promise<CableSizingResult> {
  try {
    const response = await axios.post<CableSizingResult>(
      `${API_URL}/engineering/cable-sizing/analysis`,
      payload,
    )

    const data = response.data ?? {}
    const selected: CableOption =
      data.selected_cable ?? data.optimized_cable?.selected ?? {}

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
  } catch (error: unknown) {
    if (axios.isAxiosError(error)) {
      const responseData = isRecord(error.response?.data)
        ? error.response?.data
        : undefined
      const detail = responseData?.detail
      const detailObject = isRecord(detail)
        ? (detail as EngineeringErrorDetail)
        : undefined
      const message =
        detailMessage(detail) ||
        (typeof error.message === "string" && error.message.trim()
          ? error.message
          : DEFAULT_ERROR_MESSAGE)

      console.error("PREMIUM_CABLE_ENGINEERING_ERROR", {
        payload,
        status: error.response?.status,
        code: detailObject?.code,
        detail,
      })

      throw new PremiumCableSizingApiError(message, {
        status: error.response?.status,
        code: detailObject?.code,
        detail,
      })
    }

    console.error("PREMIUM_CABLE_REQUEST_ERROR", {
      payload,
      error,
    })

    throw new PremiumCableSizingApiError(
      getPremiumCableSizingErrorMessage(error),
    )
  }
}
