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
