export interface AuditItem {
  category: string
  requirement: string
  status: string
  severity: string
  comment: string
}

export interface TechnicalAuditEvaluationRequest {
  project_name: string
  auditor_name: string
  site_name: string
  audit_items: AuditItem[]
}

export interface TechnicalAuditExportRequest {
  file_name: string
  export_format: "pdf" | "docx"
  audit_data: Record<string, unknown>
  include_logo_1: boolean
  logo_1_path?: string
  include_logo_2: boolean
  logo_2_path?: string
}

export interface TechnicalAuditSummary {
  score_percent: number
  global_status: string
  non_compliant: number
  critical_findings_count: number
}

export interface TechnicalAuditEvaluationResult {
  summary: TechnicalAuditSummary
  recommendations: string[]
  [key: string]: unknown
}

export interface TechnicalAuditExportResponse {
  path: string
  [key: string]: unknown
}
