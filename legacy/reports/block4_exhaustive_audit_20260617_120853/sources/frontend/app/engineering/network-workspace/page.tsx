"use client"

import {
  Activity,
  ShieldCheck,
  Zap,
  Cable,
  Cpu,
  Gauge,
  AlertTriangle,
  Workflow,
} from "lucide-react"

import { motion } from "framer-motion"

import { DashboardLayout } from "@/components/layout/dashboard-layout"

const feeders = [
  {
    name: "Feeder F1",
    load: "78%",
    status: "NORMAL",
  },
  {
    name: "Feeder F2",
    load: "93%",
    status: "WARNING",
  },
  {
    name: "Feeder F3",
    load: "64%",
    status: "NORMAL",
  },
]

const transformers = [
  {
    name: "TR-01",
    rating: "1600 kVA",
    status: "ONLINE",
  },
  {
    name: "TR-02",
    rating: "2500 kVA",
    status: "ONLINE",
  },
]

const protections = [
  {
    device: "Main ACB",
    status: "COORDINATED",
  },
  {
    device: "MV Relay",
    status: "VALIDATED",
  },
  {
    device: "UPS Protection",
    status: "REVIEW",
  },
]

export default function NetworkWorkspacePage() {

  return (
    <DashboardLayout>

      <div className="space-y-10">

        <div className="
          relative overflow-hidden rounded-[34px]
          border border-slate-200
          bg-gradient-to-br
          from-slate-950
          via-blue-950
          to-indigo-950
          p-10 text-white shadow-2xl
        ">

          <div className="
            absolute right-0 top-0 h-72 w-72
            rounded-full bg-blue-500/20 blur-3xl
          " />

          <div className="
            absolute bottom-0 left-0 h-72 w-72
            rounded-full bg-cyan-500/20 blur-3xl
          " />

          <div className="relative z-10">

            <div className="
              inline-flex items-center gap-2
              rounded-full border border-white/10
              bg-white/5 px-4 py-2
              text-xs font-bold uppercase tracking-[0.3em]
              text-cyan-200 backdrop-blur
            ">
              <Workflow className="h-4 w-4" />
              HTA BT Electrical Network
            </div>

            <h1 className="
              mt-6 text-5xl font-black tracking-tight
            ">
              HTA/BT Network Workspace
            </h1>

            <p className="
              mt-6 max-w-4xl text-lg leading-8
              text-slate-300
            ">
              Advanced electrical distribution engineering workspace
              integrating feeders, transformers,
              protection coordination, network supervision,
              intelligent engineering analysis and compliance monitoring.
            </p>

          </div>

        </div>

        <div className="grid gap-6 xl:grid-cols-4">

          <div className="
            rounded-[28px]
            border border-slate-200
            bg-white p-7 shadow-sm
          ">

            <div className="
              flex h-14 w-14 items-center
              justify-center rounded-2xl
              bg-blue-600 text-white
            ">
              <Cable className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-slate-500
            ">
              Active Feeders
            </p>

            <h2 className="
              mt-3 text-5xl font-black text-slate-950
            ">
              12
            </h2>

          </div>

          <div className="
            rounded-[28px]
            border border-slate-200
            bg-white p-7 shadow-sm
          ">

            <div className="
              flex h-14 w-14 items-center
              justify-center rounded-2xl
              bg-emerald-500 text-white
            ">
              <Cpu className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-slate-500
            ">
              Transformers
            </p>

            <h2 className="
              mt-3 text-5xl font-black text-slate-950
            ">
              4
            </h2>

          </div>

          <div className="
            rounded-[28px]
            border border-slate-200
            bg-white p-7 shadow-sm
          ">

            <div className="
              flex h-14 w-14 items-center
              justify-center rounded-2xl
              bg-violet-600 text-white
            ">
              <ShieldCheck className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-slate-500
            ">
              Protection Status
            </p>

            <h2 className="
              mt-3 text-4xl font-black text-slate-950
            ">
              STABLE
            </h2>

          </div>

          <div className="
            rounded-[28px]
            border border-slate-200
            bg-white p-7 shadow-sm
          ">

            <div className="
              flex h-14 w-14 items-center
              justify-center rounded-2xl
              bg-orange-500 text-white
            ">
              <Gauge className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-slate-500
            ">
              Network Load
            </p>

            <h2 className="
              mt-3 text-4xl font-black text-slate-950
            ">
              81%
            </h2>

          </div>

        </div>

        <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">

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
                  tracking-wide text-blue-500
                ">
                  Electrical Feeders
                </p>

                <h2 className="
                  mt-2 text-3xl font-black text-slate-950
                ">
                  Distribution Feeders
                </h2>

              </div>

              <div className="
                rounded-full bg-blue-100
                px-4 py-2 text-sm font-bold
                text-blue-700
              ">
                LIVE
              </div>

            </div>

            <div className="mt-8 space-y-5">

              {
                feeders.map((feeder, index) => (

                  <motion.div
                    key={feeder.name}
                    initial={{
                      opacity: 0,
                      y: 10,
                    }}
                    animate={{
                      opacity: 1,
                      y: 0,
                    }}
                    transition={{
                      delay: index * 0.08,
                    }}
                    className="
                      rounded-[24px]
                      border border-slate-200
                      bg-slate-50 p-6
                    "
                  >

                    <div className="
                      flex items-center justify-between
                    ">

                      <div>

                        <h3 className="
                          text-2xl font-black text-slate-950
                        ">
                          {feeder.name}
                        </h3>

                        <p className="
                          mt-2 text-sm text-slate-500
                        ">
                          Feeder loading and supervision
                        </p>

                      </div>

                      <div className={`
                        rounded-full px-4 py-2 text-sm font-bold
                        ${
                          feeder.status === "WARNING"
                            ? "bg-orange-100 text-orange-700"
                            : "bg-emerald-100 text-emerald-700"
                        }
                      `}>
                        {feeder.status}
                      </div>

                    </div>

                    <div className="mt-6">

                      <div className="
                        flex items-center justify-between
                        text-sm font-bold text-slate-600
                      ">

                        <span>Load Level</span>

                        <span>{feeder.load}</span>

                      </div>

                      <div className="
                        mt-3 h-3 overflow-hidden
                        rounded-full bg-slate-200
                      ">

                        <div
                          className={`
                            h-full rounded-full
                            ${
                              feeder.status === "WARNING"
                                ? "bg-orange-500"
                                : "bg-emerald-500"
                            }
                          `}
                          style={{
                            width: feeder.load,
                          }}
                        />

                      </div>

                    </div>

                  </motion.div>
                ))
              }

            </div>

          </div>

          <div className="space-y-6">

            <div className="
              rounded-[30px]
              border border-slate-200
              bg-white p-8 shadow-sm
            ">

              <div className="
                flex items-center gap-3
              ">

                <div className="
                  flex h-12 w-12 items-center
                  justify-center rounded-2xl
                  bg-emerald-100 text-emerald-600
                ">
                  <Cpu className="h-6 w-6" />
                </div>

                <div>

                  <p className="
                    text-sm font-bold uppercase
                    tracking-wide text-emerald-500
                  ">
                    Power Transformers
                  </p>

                  <h2 className="
                    mt-1 text-3xl font-black
                    text-slate-950
                  ">
                    Transformer Fleet
                  </h2>

                </div>

              </div>

              <div className="mt-8 space-y-4">

                {
                  transformers.map((tr) => (

                    <div
                      key={tr.name}
                      className="
                        rounded-2xl border border-slate-200
                        bg-slate-50 p-5
                      "
                    >

                      <div className="
                        flex items-center justify-between
                      ">

                        <div>

                          <h3 className="
                            text-xl font-black text-slate-950
                          ">
                            {tr.name}
                          </h3>

                          <p className="
                            mt-2 text-sm text-slate-500
                          ">
                            {tr.rating}
                          </p>

                        </div>

                        <div className="
                          rounded-full bg-emerald-100
                          px-4 py-2 text-xs
                          font-bold text-emerald-700
                        ">
                          {tr.status}
                        </div>

                      </div>

                    </div>
                  ))
                }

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
                Network Alerts
              </p>

              <div className="
                mt-6 space-y-5 text-sm
                leading-7 text-slate-700
              ">

                <p>
                  • Feeder F2 approaching thermal loading limit.
                </p>

                <p>
                  • UPS protection coordination review recommended.
                </p>

                <p>
                  • Harmonic analysis advised on critical distribution section.
                </p>

              </div>

            </div>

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
                <Zap className="h-7 w-7" />
              </div>

              <p className="
                mt-6 text-sm font-bold uppercase
                tracking-wide text-violet-500
              ">
                AI Engineering Insight
              </p>

              <div className="
                mt-6 space-y-5 text-sm
                leading-7 text-slate-700
              ">

                <p>
                  • Additional redundancy recommended for critical feeders.
                </p>

                <p>
                  • Transformer loading remains within acceptable engineering margin.
                </p>

                <p>
                  • MV grounding validation should be scheduled periodically.
                </p>

              </div>

            </div>

          </div>

        </div>

      </div>

    </DashboardLayout>
  )
}
