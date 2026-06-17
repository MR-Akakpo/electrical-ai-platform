import axios from "axios"

const API_URL = "http://127.0.0.1:8000"

export async function getEngineeringAIRecommendations(
  studyType: string,
  payload: Record<string, unknown>
) {

  const response = await axios.post(
    `${API_URL}/engineering-ai/recommendations`,
    {
      study_type: studyType,
      payload
    }
  )

  return response.data
}
