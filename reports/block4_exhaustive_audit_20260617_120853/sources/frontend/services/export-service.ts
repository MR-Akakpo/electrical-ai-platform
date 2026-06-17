const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000"

export async function generateEngineeringPdfReport() {

  const payload = {
    title: "Electrical Engineering Report",
    project_name: "Premium Engineering Platform",
    sections: [
      {
        title: "Executive Summary",
        content:
          "Industrial electrical engineering report generated from the premium engineering platform.",
      },
      {
        title: "Engineering Analysis",
        content:
          "Electrical calculations, compliance checks and engineering recommendations successfully completed.",
        table: [
          ["Parameter", "Value"],
          ["Voltage", "400 V"],
          ["Power", "250 kVA"],
          ["Status", "COMPLIANT"],
        ],
      },
      {
        title: "Engineering Recommendations",
        content:
          "Protection coordination and cable sizing validation recommended for final project implementation.",
      },
    ],
  }

  const response = await fetch(
    `${API_BASE_URL}/unified-exports/pdf`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    }
  )

  if (!response.ok) {
    throw new Error("PDF export failed")
  }

  return response.json()
}
