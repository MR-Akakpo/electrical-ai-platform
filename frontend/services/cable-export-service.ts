export interface EngineeringJustification {
  title: string
  description: string
  details?: unknown
}

export interface CableSizingExportPayload {
  project_name: string
  voltage: number
  current: number
  power_kw: number
  cable_section: string
  voltage_drop: string
  protection_device: string
  compliance: string
  engineering_justification?: EngineeringJustification[]
}

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000"

export async function exportCableSizingReport(
  data: CableSizingExportPayload
) {

  const payload = {
    title: "Cable Sizing Engineering Report",
    project_name: data.project_name,
    study_type: "cable_sizing",

    sections: [
      {
        title: "Executive Summary",
        content:
          "Industrial cable sizing report generated from the premium electrical engineering platform.",
      },

      {
        title: "Electrical Parameters",
        content:
          "Calculated electrical design parameters and engineering sizing results.",

        table: [
          ["Parameter", "Value"],
          ["Voltage", `${data.voltage} V`],
          ["Current", `${data.current} A`],
          ["Power", `${data.power_kw} kW`],
          ["Cable Section", data.cable_section],
          ["Voltage Drop", data.voltage_drop],
          ["Protection", data.protection_device],
          ["Compliance", data.compliance],
        ],
      },

      {
        title: "Engineering Recommendations",
        content:
          "Final cable sizing validation must comply with IEC installation methods, thermal correction factors and local electrical regulations.",
      },

      ...(data.engineering_justification || []).map(
        (item) => ({
          title: item.title,
          content: item.description +
            (
              item.details
                ? `

Details:
${JSON.stringify(item.details, null, 2)}`
                : ""
            ),
        })
      ),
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
    throw new Error("Cable sizing export failed")
  }

  return response.json()
}
