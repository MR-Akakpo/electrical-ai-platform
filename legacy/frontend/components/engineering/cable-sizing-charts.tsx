"use client"

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
} from "recharts"

interface CableSizingChartOption {
  section_mm2: number
  corrected_ampacity_a?: number
  voltage_drop_percent?: number
  compliant?: boolean
  short_circuit_withstand_a?: number
  short_circuit_ok?: boolean
}

interface CableSizingChartResult {
  evaluated_options?: CableSizingChartOption[]
  selected_cable?: CableSizingChartOption | null
  required_current_with_margin_a?: number
  input_summary?: {
    fault_current_ka?: number | null
  }
}

interface CableSizingChartsProps {
  result: CableSizingChartResult | null
}

export function CableSizingCharts({
  result
}: CableSizingChartsProps) {

  const chartData =
    result?.evaluated_options?.map(
      (item) => ({
        section: item.section_mm2,
        ampacity: item.corrected_ampacity_a,
        voltageDrop: item.voltage_drop_percent,
        compliant: item.compliant ? 100 : 30,
      })
    ) || []

  const selected =
    result?.selected_cable

  const radarData = [
    {
      subject: "Ampacity",
      value: Math.min(
        (
          (selected?.corrected_ampacity_a || 0)
          /
          (result?.required_current_with_margin_a || 1)
        ) * 100,
        100
      ),
    },
    {
      subject: "Voltage Drop",
      value: Math.max(
        100 - ((selected?.voltage_drop_percent || 0) * 15),
        10
      ),
    },
    {
      subject: "Short Circuit",
      value: Math.min(
        (
          (selected?.short_circuit_withstand_a || 0)
          /
          (
            (
              result?.input_summary?.fault_current_ka || 1
            ) * 1000
          )
        ) * 100,
        100
      ),
    },
    {
      subject: "Thermal Margin",
      value: 85,
    },
    {
      subject: "Compliance",
      value: selected?.compliant ? 100 : 40,
    },
  ]

  return (
    <div className="space-y-8">

      <div className="grid gap-6 xl:grid-cols-2">

        <div className="
          rounded-3xl border border-slate-200
          bg-white p-6 shadow-sm
        ">

          <div className="mb-5">

            <p className="
              text-sm font-semibold uppercase
              tracking-wide text-blue-600
            ">
              Voltage Drop & Ampacity
            </p>

            <h3 className="mt-2 text-2xl font-black text-slate-950">
              Cable Section Comparison
            </h3>

          </div>

          <div className="h-[350px]">

            <ResponsiveContainer width="100%" height="100%">

              <BarChart data={chartData}>

                <CartesianGrid strokeDasharray="3 3" />

                <XAxis dataKey="section" />

                <YAxis />

                <Tooltip />

                <Bar
                  dataKey="ampacity"
                  radius={[8, 8, 0, 0]}
                />

                <Bar
                  dataKey="voltageDrop"
                  radius={[8, 8, 0, 0]}
                />

              </BarChart>

            </ResponsiveContainer>

          </div>

        </div>

        <div className="
          rounded-3xl border border-slate-200
          bg-white p-6 shadow-sm
        ">

          <div className="mb-5">

            <p className="
              text-sm font-semibold uppercase
              tracking-wide text-violet-600
            ">
              Engineering Evaluation
            </p>

            <h3 className="mt-2 text-2xl font-black text-slate-950">
              Cable Engineering Radar
            </h3>

          </div>

          <div className="h-[350px]">

            <ResponsiveContainer width="100%" height="100%">

              <RadarChart data={radarData}>

                <PolarGrid />

                <PolarAngleAxis dataKey="subject" />

                <PolarRadiusAxis />

                <Radar
                  dataKey="value"
                  fillOpacity={0.6}
                />

              </RadarChart>

            </ResponsiveContainer>

          </div>

        </div>

      </div>

      <div className="
        rounded-3xl border border-slate-200
        bg-white p-6 shadow-sm
      ">

        <div className="mb-5">

          <p className="
            text-sm font-semibold uppercase
            tracking-wide text-emerald-600
          ">
            IEC Compliance
          </p>

          <h3 className="mt-2 text-2xl font-black text-slate-950">
            Engineering Compliance Matrix
          </h3>

        </div>

        <div className="overflow-auto">

          <table className="min-w-full text-sm">

            <thead>

              <tr className="border-b border-slate-200">

                <th className="px-4 py-3 text-left font-bold text-slate-700">
                  Section
                </th>

                <th className="px-4 py-3 text-left font-bold text-slate-700">
                  Ampacity
                </th>

                <th className="px-4 py-3 text-left font-bold text-slate-700">
                  Voltage Drop
                </th>

                <th className="px-4 py-3 text-left font-bold text-slate-700">
                  Short Circuit
                </th>

                <th className="px-4 py-3 text-left font-bold text-slate-700">
                  Compliance
                </th>

              </tr>

            </thead>

            <tbody>

              {
                result?.evaluated_options?.map(
                  (item) => (

                    <tr
                      key={item.section_mm2}
                      className="border-b border-slate-100"
                    >

                      <td className="px-4 py-4 font-bold text-slate-900">
                        {item.section_mm2} mm²
                      </td>

                      <td className="px-4 py-4">
                        {item.corrected_ampacity_a} A
                      </td>

                      <td className="px-4 py-4">
                        {item.voltage_drop_percent} %
                      </td>

                      <td className="px-4 py-4">
                        {
                          item.short_circuit_ok
                            ? "OK"
                            : "NON"
                        }
                      </td>

                      <td className="px-4 py-4">

                        <span
                          className={`rounded-full px-3 py-1 text-xs font-bold ${
                            item.compliant
                              ? "bg-emerald-100 text-emerald-700"
                              : "bg-rose-100 text-rose-700"
                          }`}
                        >
                          {
                            item.compliant
                              ? "COMPLIANT"
                              : "NON-COMPLIANT"
                          }
                        </span>

                      </td>

                    </tr>
                  )
                )
              }

            </tbody>

          </table>

        </div>

      </div>

    </div>
  )
}
