"use client"

import { useMemo, useState } from "react"

import {
  ShieldCheck,
  AlertTriangle,
  FileCheck,
  BrainCircuit,
  ClipboardCheck,
  Activity,
} from "lucide-react"

import { motion } from "framer-motion"

import { DashboardLayout } from "@/components/layout/dashboard-layout"

const auditChecklist = [
  {
    category: "Grounding System",
    item: "Ground resistance compliant",
    critical: true,
  },
  {
    category: "Protection System",
    item: "Protection coordination verified",
    critical: true,
  },
  {
    category: "Cable Installation",
    item: "Cable routing compliant",
    critical: false,
  },
  {
    category: "HTA Substation",
    item: "Surge protection installed",
    critical: true,
  },
  {
    category: "Documentation",
    item: "Single line diagram available",
    critical: false,
  },
  {
    category: "Power Quality",
    item: "Harmonic distortion acceptable",
    critical: true,
  },
]

export default function AuditIntelligencePage() {

  const [checks, setChecks] = useState<Record<string, boolean>>({})

  const completed = useMemo(() => {

    return Object.values(checks)
      .filter(Boolean)
      .length

  }, [checks])

  const score = useMemo(() => {

    return Math.round(
      (completed / auditChecklist.length) * 100
    )

  }, [completed])

  const status = useMemo(() => {

    if (score >= 90) return "EXCELLENT"
    if (score >= 75) return "ACCEPTABLE"
    if (score >= 50) return "LIMITED"
    return "NON-COMPLIANT"

  }, [score])

  return (
    <DashboardLayout>
    <div className="space-y-10">

      <div className="
        relative overflow-hidden rounded-[34px]
        border border-slate-200
        bg-gradient-to-br
        from-slate-950
        via-slate-900
        to-emerald-950
        p-10 text-white shadow-2xl
      ">

        <div className="
          absolute right-0 top-0 h-72 w-72
          rounded-full bg-emerald-500/20 blur-3xl
        " />

        <div className="relative z-10">

          <div className="
            inline-flex items-center gap-2
            rounded-full border border-white/10
            bg-white/5 px-4 py-2
            text-xs font-bold uppercase tracking-[0.3em]
            text-emerald-200 backdrop-blur
          ">
            <ClipboardCheck className="h-4 w-4" />
            Intelligent Electrical Audit
          </div>

          <h1 className="
            mt-6 text-5xl font-black tracking-tight
          ">
            Audit Intelligence Center
          </h1>

          <p className="
            mt-6 max-w-4xl text-lg leading-8
            text-slate-300
          ">
            Advanced electrical engineering audit platform integrating
            doctrine validation, compliance scoring,
            AI engineering recommendations,
            premium reporting and intelligent audit workflows.
          </p>

        </div>

      </div>

      <div className="grid gap-6 xl:grid-cols-4">

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="
            rounded-[28px]
            border border-slate-200
            bg-white p-7 shadow-sm
          "
        >

          <div className="
            flex h-14 w-14 items-center
            justify-center rounded-2xl
            bg-emerald-500 text-white
          ">
            <ShieldCheck className="h-7 w-7" />
          </div>

          <p className="
            mt-6 text-sm font-bold uppercase
            tracking-wide text-slate-500
          ">
            Compliance Score
          </p>

          <h2 className="
            mt-3 text-5xl font-black text-slate-950
          ">
            {score}%
          </h2>

        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.08 }}
          className="
            rounded-[28px]
            border border-slate-200
            bg-white p-7 shadow-sm
          "
        >

          <div className="
            flex h-14 w-14 items-center
            justify-center rounded-2xl
            bg-blue-600 text-white
          ">
            <FileCheck className="h-7 w-7" />
          </div>

          <p className="
            mt-6 text-sm font-bold uppercase
            tracking-wide text-slate-500
          ">
            Checked Items
          </p>

          <h2 className="
            mt-3 text-5xl font-black text-slate-950
          ">
            {completed}
          </h2>

        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.16 }}
          className="
            rounded-[28px]
            border border-slate-200
            bg-white p-7 shadow-sm
          "
        >

          <div className="
            flex h-14 w-14 items-center
            justify-center rounded-2xl
            bg-violet-600 text-white
          ">
            <BrainCircuit className="h-7 w-7" />
          </div>

          <p className="
            mt-6 text-sm font-bold uppercase
            tracking-wide text-slate-500
          ">
            AI Audit Engine
          </p>

          <h2 className="
            mt-3 text-4xl font-black text-slate-950
          ">
            ACTIVE
          </h2>

        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.24 }}
          className="
            rounded-[28px]
            border border-slate-200
            bg-white p-7 shadow-sm
          "
        >

          <div className="
            flex h-14 w-14 items-center
            justify-center rounded-2xl
            bg-orange-500 text-white
          ">
            <Activity className="h-7 w-7" />
          </div>

          <p className="
            mt-6 text-sm font-bold uppercase
            tracking-wide text-slate-500
          ">
            Audit Status
          </p>

          <h2 className="
            mt-3 text-4xl font-black text-slate-950
          ">
            {status}
          </h2>

        </motion.div>

      </div>

      <div className="grid gap-6 xl:grid-cols-[1.4fr_0.8fr]">

        <div className="
          rounded-[30px]
          border border-slate-200
          bg-white p-8 shadow-sm
        ">

          <div className="
            flex items-center justify-between
          ">

            <div>

              <p className="
                text-sm font-bold uppercase
                tracking-wide text-emerald-500
              ">
                Intelligent Checklist
              </p>

              <h2 className="
                mt-2 text-3xl font-black
                text-slate-950
              ">
                Engineering Audit Validation
              </h2>

            </div>

            <div className="
              rounded-full bg-slate-100
              px-4 py-2 text-sm font-bold
              text-slate-700
            ">
              {completed}/{auditChecklist.length} Completed
            </div>

          </div>

          <div className="mt-8 space-y-5">

            {
              auditChecklist.map((item) => {

                const checked =
                  checks[item.item] || false

                return (
                  <motion.div
                    key={item.item}
                    initial={{
                      opacity: 0,
                      y: 10,
                    }}
                    animate={{
                      opacity: 1,
                      y: 0,
                    }}
                    className={`
                      rounded-[24px]
                      border p-6 transition-all
                      ${
                        checked
                          ? "border-emerald-200 bg-emerald-50"
                          : "border-slate-200 bg-white"
                      }
                    `}
                  >

                    <div className="
                      flex items-start justify-between gap-5
                    ">

                      <div>

                        <div className="
                          flex items-center gap-3
                        ">

                          <h3 className="
                            text-xl font-black
                            text-slate-950
                          ">
                            {item.item}
                          </h3>

                          {
                            item.critical && (
                              <span className="
                                rounded-full
                                bg-rose-100 px-3 py-1
                                text-xs font-bold
                                text-rose-700
                              ">
                                CRITICAL
                              </span>
                            )
                          }

                        </div>

                        <p className="
                          mt-3 text-sm leading-6
                          text-slate-500
                        ">
                          Category: {item.category}
                        </p>

                      </div>

                      <button
                        onClick={() =>
                          setChecks({
                            ...checks,
                            [item.item]: !checked,
                          })
                        }
                        className={`
                          rounded-2xl px-5 py-3
                          text-sm font-bold transition-all
                          ${
                            checked
                              ? "bg-emerald-500 text-white"
                              : "bg-slate-100 text-slate-700"
                          }
                        `}
                      >
                        {
                          checked
                            ? "Validated"
                            : "Validate"
                        }
                      </button>

                    </div>

                  </motion.div>
                )
              })
            }

          </div>

        </div>

        <div className="space-y-6">

          <div className="
            rounded-[30px]
            border border-violet-200
            bg-gradient-to-br
            from-violet-50
            to-fuchsia-50
            p-8 shadow-sm
          ">

            <div className="
              flex h-14 w-14 items-center
              justify-center rounded-2xl
              bg-violet-600 text-white
            ">
              <BrainCircuit className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-violet-500
            ">
              AI Engineering Insight
            </p>

            <h2 className="
              mt-3 text-3xl font-black
              text-slate-950
            ">
              Intelligent Audit Analysis
            </h2>

            <div className="
              mt-6 space-y-4 text-sm
              leading-7 text-slate-700
            ">

              <p>
                • Grounding system requires
                periodic measurement verification.
              </p>

              <p>
                • Harmonic distortion monitoring
                recommended for UPS distribution feeders.
              </p>

              <p>
                • Additional surge protection advised
                for sensitive electronic equipment.
              </p>

            </div>

          </div>

          <div className="
            rounded-[30px]
            border border-rose-200
            bg-gradient-to-br
            from-rose-50
            to-orange-50
            p-8 shadow-sm
          ">

            <div className="
              flex h-14 w-14 items-center
              justify-center rounded-2xl
              bg-rose-500 text-white
            ">
              <AlertTriangle className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-rose-500
            ">
              Critical Audit Alerts
            </p>

            <div className="
              mt-6 space-y-5 text-sm
              leading-7 text-slate-700
            ">

              <p>
                • Voltage drop approaching
                engineering limit on feeder section F2.
              </p>

              <p>
                • Grounding interlock verification
                required on MV switchgear.
              </p>

              <p>
                • Thermal inspection recommended
                for overloaded cable routing.
              </p>

            </div>

          </div>

        </div>

      </div>

    </div>
    </DashboardLayout>
  )
}

