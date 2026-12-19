"use client"

import { useState } from "react"

import { runCableSizing } from "@/services/api/cable-sizing"

import {
  CableSizingRequest,
  CableSizingResponse,
} from "@/types/cable-sizing"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent } from "@/components/ui/card"

export function CableSizingEnterpriseForm() {

  const [loading, setLoading] =
    useState(false)

  const [result, setResult] =
    useState<CableSizingResponse | null>(null)

  const [formData, setFormData] =
    useState<CableSizingRequest>({
      power_kw: 120,
      voltage_v: 400,
      power_factor: 0.92,
      installation_method: "cable_tray",
      conductor_material: "copper",
      insulation_type: "xlpe",
      ambient_temperature_c: 35,
      cable_length_m: 85,
      voltage_drop_percent_limit: 3,
      system_type: "three_phase"
    })

  async function handleSubmit() {

    try {

      setLoading(true)

      const response =
        await runCableSizing(formData)

      setResult(response)

    } catch (error) {

      console.error(error)

      alert(
        "Cable sizing calculation failed."
      )

    } finally {

      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">

      <Card className="rounded-2xl">
        <CardContent className="p-6 space-y-4">

          <div>
            <h2 className="text-2xl font-bold text-slate-950">
              Cable Sizing
            </h2>

            <p className="text-sm text-slate-500 mt-1">
              IEC based cable sizing calculation
            </p>
          </div>

          <div className="grid md:grid-cols-2 gap-4">

            <Input
              type="number"
              placeholder="Power (kW)"
              value={formData.power_kw}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  power_kw: Number(e.target.value)
                })
              }
            />

            <Input
              type="number"
              placeholder="Voltage (V)"
              value={formData.voltage_v}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  voltage_v: Number(e.target.value)
                })
              }
            />

            <Input
              type="number"
              placeholder="Power Factor"
              value={formData.power_factor}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  power_factor: Number(e.target.value)
                })
              }
            />

            <Input
              type="number"
              placeholder="Cable Length (m)"
              value={formData.cable_length_m}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  cable_length_m: Number(e.target.value)
                })
              }
            />

          </div>

          <Button
            onClick={handleSubmit}
            disabled={loading}
            className="w-full"
          >
            {
              loading
                ? "Calculating..."
                : "Run Cable Sizing"
            }
          </Button>

        </CardContent>
      </Card>

      {
        result && (
          <Card className="rounded-2xl border-blue-200">
            <CardContent className="p-6 space-y-4">

              <h3 className="text-xl font-bold text-slate-950">
                Results
              </h3>

              <div className="grid md:grid-cols-3 gap-4">

                <div className="rounded-xl bg-slate-100 p-4">
                  <p className="text-sm text-slate-500">
                    Recommended Section
                  </p>

                  <p className="mt-2 text-2xl font-bold">
                    {result.recommended_section_mm2} mm²
                  </p>
                </div>

                <div className="rounded-xl bg-slate-100 p-4">
                  <p className="text-sm text-slate-500">
                    Design Current
                  </p>

                  <p className="mt-2 text-2xl font-bold">
                    {result.design_current_a} A
                  </p>
                </div>

                <div className="rounded-xl bg-slate-100 p-4">
                  <p className="text-sm text-slate-500">
                    Voltage Drop
                  </p>

                  <p className="mt-2 text-2xl font-bold">
                    {result.voltage_drop_percent} %
                  </p>
                </div>

              </div>

              <div>
                <h4 className="font-semibold text-slate-900">
                  Recommendations
                </h4>

                <ul className="mt-2 space-y-2">
                  {result.recommendations.map((item) => (
                    <li
                      key={item}
                      className="rounded-lg bg-blue-50 px-3 py-2 text-sm text-blue-900"
                    >
                      {item}
                    </li>
                  ))}
                </ul>
              </div>

            </CardContent>
          </Card>
        )
      }

    </div>
  )
}
