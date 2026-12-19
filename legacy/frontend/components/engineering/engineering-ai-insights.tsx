"use client"

import {
  BrainCircuit,
  TriangleAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react"

interface EngineeringAIInsightsProps {
  data: {
    recommendations: string[]
    warnings: string[]
    optimizations: string[]
    compliance: string[]
  }
}

export function EngineeringAIInsights({
  data
}: EngineeringAIInsightsProps) {

  return (
    <div className="space-y-6">

      <div className="
        relative overflow-hidden rounded-3xl
        border border-violet-200
        bg-gradient-to-br from-slate-950 via-violet-950 to-slate-900
        p-8 text-white shadow-2xl
      ">

        <div className="
          absolute right-0 top-0 h-48 w-48
          rounded-full bg-violet-500/20 blur-3xl
        " />

        <div className="relative z-10">

          <div className="flex items-center gap-3">

            <div className="
              rounded-2xl bg-white/10 p-4
              backdrop-blur-sm
            ">
              <BrainCircuit className="h-8 w-8 text-violet-300" />
            </div>

            <div>

              <p className="
                text-sm font-semibold uppercase
                tracking-[0.25em] text-violet-300
              ">
                AI Engineering Copilot
              </p>

              <h2 className="mt-1 text-3xl font-black">
                Intelligent Engineering Analysis
              </h2>

            </div>

          </div>

          <p className="mt-6 max-w-4xl text-slate-300 leading-7">
            AI-assisted electrical engineering interpretation based on
            cable sizing constraints, thermal analysis, harmonics,
            protection and infrastructure criticality.
          </p>

        </div>

      </div>

      <div className="grid gap-6 xl:grid-cols-2">

        <div className="
          rounded-3xl border border-amber-200
          bg-white p-6 shadow-sm
        ">

          <div className="flex items-center gap-3">

            <div className="rounded-2xl bg-amber-100 p-3">
              <TriangleAlert className="h-6 w-6 text-amber-600" />
            </div>

            <div>

              <h3 className="text-xl font-bold text-slate-950">
                Warnings
              </h3>

              <p className="text-sm text-slate-500">
                Engineering risks and constraints
              </p>

            </div>

          </div>

          <div className="mt-6 space-y-3">

            {
              data.warnings.length === 0
              ? (
                <div className="
                  rounded-2xl bg-emerald-50
                  px-5 py-4 text-sm text-emerald-700
                ">
                  No major engineering warnings detected.
                </div>
              )
              : (
                data.warnings.map(
                  (warning) => (
                    <div
                      key={warning}
                      className="
                        rounded-2xl border border-amber-100
                        bg-gradient-to-r from-amber-50 to-orange-50
                        px-5 py-4 text-sm leading-7 text-slate-700
                      "
                    >
                      {warning}
                    </div>
                  )
                )
              )
            }

          </div>

        </div>

        <div className="
          rounded-3xl border border-violet-200
          bg-white p-6 shadow-sm
        ">

          <div className="flex items-center gap-3">

            <div className="rounded-2xl bg-violet-100 p-3">
              <Sparkles className="h-6 w-6 text-violet-700" />
            </div>

            <div>

              <h3 className="text-xl font-bold text-slate-950">
                Optimizations
              </h3>

              <p className="text-sm text-slate-500">
                AI optimization recommendations
              </p>

            </div>

          </div>

          <div className="mt-6 space-y-3">

            {
              data.optimizations.map(
                (optimization) => (
                  <div
                    key={optimization}
                    className="
                      rounded-2xl border border-violet-100
                      bg-gradient-to-r from-violet-50 to-fuchsia-50
                      px-5 py-4 text-sm leading-7 text-slate-700
                    "
                  >
                    {optimization}
                  </div>
                )
              )
            }

          </div>

        </div>

      </div>

      <div className="grid gap-6 xl:grid-cols-2">

        <div className="
          rounded-3xl border border-blue-200
          bg-white p-6 shadow-sm
        ">

          <div className="flex items-center gap-3">

            <div className="rounded-2xl bg-blue-100 p-3">
              <BrainCircuit className="h-6 w-6 text-blue-700" />
            </div>

            <div>

              <h3 className="text-xl font-bold text-slate-950">
                AI Recommendations
              </h3>

              <p className="text-sm text-slate-500">
                Engineering intelligence recommendations
              </p>

            </div>

          </div>

          <div className="mt-6 space-y-3">

            {
              data.recommendations.map(
                (recommendation) => (
                  <div
                    key={recommendation}
                    className="
                      rounded-2xl border border-blue-100
                      bg-gradient-to-r from-blue-50 to-cyan-50
                      px-5 py-4 text-sm leading-7 text-slate-700
                    "
                  >
                    {recommendation}
                  </div>
                )
              )
            }

          </div>

        </div>

        <div className="
          rounded-3xl border border-emerald-200
          bg-white p-6 shadow-sm
        ">

          <div className="flex items-center gap-3">

            <div className="rounded-2xl bg-emerald-100 p-3">
              <ShieldCheck className="h-6 w-6 text-emerald-700" />
            </div>

            <div>

              <h3 className="text-xl font-bold text-slate-950">
                Compliance Notes
              </h3>

              <p className="text-sm text-slate-500">
                Standards and validation reminders
              </p>

            </div>

          </div>

          <div className="mt-6 space-y-3">

            {
              data.compliance.map(
                (item) => (
                  <div
                    key={item}
                    className="
                      rounded-2xl border border-emerald-100
                      bg-gradient-to-r from-emerald-50 to-teal-50
                      px-5 py-4 text-sm leading-7 text-slate-700
                    "
                  >
                    {item}
                  </div>
                )
              )
            }

          </div>

        </div>

      </div>

    </div>
  )
}
