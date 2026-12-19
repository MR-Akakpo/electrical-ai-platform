import axios from "axios"

import {

  CableSizingRequest,

  CableSizingResponse

} from "@/types/cable"


const API_URL =
  "http://127.0.0.1:8000"


export async function calculateCableSizing(

  data: CableSizingRequest

): Promise<CableSizingResponse> {

  const response = await axios.post(

    `${API_URL}/cable-sizing`,

    data
  )

  return response.data
}