import axios from "axios"

import {
  TechnicalAuditEvaluationRequest,
  TechnicalAuditEvaluationResult,
  TechnicalAuditExportRequest,
  TechnicalAuditExportResponse,
} from "@/types/technical-audit"

const API_URL = "http://127.0.0.1:8000"

export async function getTechnicalAuditChecklist() {
  const response = await axios.get(
    `${API_URL}/technical-audit/checklist`
  )

  return response.data
}

export async function evaluateTechnicalAudit(
  payload: TechnicalAuditEvaluationRequest
): Promise<TechnicalAuditEvaluationResult> {
  const response = await axios.post<TechnicalAuditEvaluationResult>(
    `${API_URL}/technical-audit/evaluate`,
    payload
  )

  return response.data
}

export async function exportTechnicalAudit(
  payload: TechnicalAuditExportRequest
): Promise<TechnicalAuditExportResponse> {
  const response = await axios.post<TechnicalAuditExportResponse>(
    `${API_URL}/technical-audit/export`,
    payload
  )

  return response.data
}
