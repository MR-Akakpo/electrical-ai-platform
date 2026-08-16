"use client"

import type { CableOption, CableSizingResult } from "@/types/cable-sizing-ui"

type Props = {
  results: CableSizingResult
}

export function ChartsSection({ results }: Props) {
  const selected =
    results?.selected_cable ||
    results?.optimized_cable?.selected ||
    null

  const evaluated = Array.isArray(results?.evaluated_options)
    ? results.evaluated_options
    : []

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <p className="text-sm font-black uppercase tracking-wide text-violet-600">
        ENGINEERING ANALYTICS
      </p>

      <h2 className="mt-3 text-3xl font-black text-slate-950">
        Analyse des options de câbles
      </h2>

      <p className="mt-3 text-slate-600">
        Visualisation simplifiée des options évaluées pour le dimensionnement.
      </p>

      <div className="mt-8 grid gap-4">
        {evaluated.slice(0, 12).map((item: CableOption) => {
          const percent = Math.min(
            100,
            Math.round(
              ((item.corrected_ampacity_a || 0) /
                Math.max(results?.required_current_with_margin_a || 1, 1)) *
                100
            )
          )

          return (
            <div
              key={item.section_mm2}
              className={`rounded-2xl border p-4 ${
                item.compliant
                  ? "border-emerald-200 bg-emerald-50"
                  : "border-slate-200 bg-slate-50"
              }`}
            >
              <div className="flex items-center justify-between gap-4">
                <div className="font-black text-slate-950">
                  {item.section_mm2} mm²
                </div>

                <div className="text-sm font-bold text-slate-600">
                  Iz corrigé : {item.corrected_ampacity_a} A
                </div>
              </div>

              <div className="mt-3 h-3 overflow-hidden rounded-full bg-white">
                <div
                  className={`h-full rounded-full ${
                    item.compliant ? "bg-emerald-500" : "bg-blue-500"
                  }`}
                  style={{ width: `${percent}%` }}
                />
              </div>

              <div className="mt-2 text-xs font-medium text-slate-500">
                ΔU {item.voltage_drop_percent}% · Icc admissible {item.short_circuit_withstand_ka} kA
              </div>
            </div>
          )
        })}
      </div>

      {selected && (
        <div className="mt-8 rounded-3xl border border-emerald-200 bg-emerald-50 p-6">
          <h3 className="text-xl font-black text-emerald-950">
            Section sélectionnée : {selected.section_mm2} mm²
          </h3>
        </div>
      )}
    </div>
  )
}
