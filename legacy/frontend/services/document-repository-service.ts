export interface EngineeringDocument {
  study_type: string
  project_name: string
  title: string
  version: string
  status: string
  generated_at: string
}

export interface EngineeringDocumentsResponse {
  documents: EngineeringDocument[]
}

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000"

export async function fetchEngineeringDocuments(): Promise<EngineeringDocumentsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/engineering-documents/`
  )

  if (!response.ok) {
    throw new Error(
      "Failed to load engineering documents"
    )
  }

  return response.json()
}
