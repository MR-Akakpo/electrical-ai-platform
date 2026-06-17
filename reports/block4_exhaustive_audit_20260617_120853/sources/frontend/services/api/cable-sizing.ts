import axios from "axios"

import {
  CableSizingRequest,
  CableSizingResponse,
} from "@/types/cable-sizing"

const API_URL =
  "http://127.0.0.1:8000"

export async function runCableSizing(
  payload: CableSizingRequest
): Promise<CableSizingResponse> {

  const response = await axios.post(
    `${API_URL}/cables/size`,
    payload
  )

  return response.data
}
