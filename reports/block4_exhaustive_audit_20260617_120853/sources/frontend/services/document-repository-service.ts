const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000"

export async function fetchEngineeringDocuments() {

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
