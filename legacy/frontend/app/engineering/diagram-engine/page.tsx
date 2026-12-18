"use client"

import {
  Cable,
  ShieldCheck,
  Cpu,
  Zap,
  Network,
  Download,
  Move,
  Layers3,
} from "lucide-react"

import { motion } from "framer-motion"

import { DashboardLayout } from "@/components/layout/dashboard-layout"

const components = [
  {
    name: "Transformer",
    icon: Cpu,
    color: "bg-blue-600",
  },
  {
    name: "Circuit Breaker",
    icon: ShieldCheck,
    color: "bg-emerald-600",
  },
  {
    name: "Cable Feeder",
    icon: Cable,
    color: "bg-orange-500",
  },
  {
    name: "Busbar",
    icon: Zap,
    color: "bg-violet-600",
  },
]

const networkNodes = [
  {
    title: "MV Incoming",
    position: "top-[8%] left-[42%]",
    color: "bg-blue-600",
  },
  {
    title: "Transformer TR-01",
    position: "top-[28%] left-[38%]",
    color: "bg-emerald-600",
  },
  {
    title: "Main LV Switchboard",
    position: "top-[52%] left-[32%]",
    color: "bg-orange-500",
  },
  {
    title: "Critical Load",
    position: "top-[78%] left-[18%]",
    color: "bg-violet-600",
  },
  {
    title: "UPS System",
    position: "top-[78%] left-[58%]",
    color: "bg-cyan-600",
  },
]

export default function DiagramEnginePage() {

  return (
    <DashboardLayout>

      <div className="space-y-10">

        <div className="
          relative overflow-hidden rounded-[34px]
          border border-slate-200
          bg-gradient-to-br
          from-slate-950
          via-indigo-950
          to-violet-950
          p-10 text-white shadow-2xl
        ">

          <div className="
            absolute right-0 top-0 h-72 w-72
            rounded-full bg-violet-500/20 blur-3xl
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
              text-violet-200 backdrop-blur
            ">
              <Layers3 className="h-4 w-4" />
              Electrical Diagram Workspace
            </div>

            <h1 className="
              mt-6 text-5xl font-black tracking-tight
            ">
              Diagram & Single Line Engine
            </h1>

            <p className="
              mt-6 max-w-4xl text-lg leading-8
              text-slate-300
            ">
              Intelligent electrical diagram platform for
              HTA/BT architectures, TGBT systems,
              transformers, feeders, protection systems,
              network visualization and engineering exports.
            </p>

          </div>

        </div>

        <div className="grid gap-6 xl:grid-cols-4">

          {
            components.map((item, index) => {

              const Icon = item.icon

              return (
                <motion.div
                  key={item.name}
                  initial={{
                    opacity: 0,
                    y: 20,
                  }}
                  animate={{
                    opacity: 1,
                    y: 0,
                  }}
                  transition={{
                    delay: index * 0.08,
                  }}
                  className="
                    rounded-[28px]
                    border border-slate-200
                    bg-white p-7 shadow-sm
                  "
                >

                  <div className={`
                    flex h-14 w-14 items-center
                    justify-center rounded-2xl
                    text-white ${item.color}
                  `}>
                    <Icon className="h-7 w-7" />
                  </div>

                  <p className="
                    mt-6 text-sm font-bold uppercase
                    tracking-wide text-slate-500
                  ">
                    Engineering Component
                  </p>

                  <h2 className="
                    mt-3 text-2xl font-black text-slate-950
                  ">
                    {item.name}
                  </h2>

                </motion.div>
              )
            })
          }

        </div>

        <div className="grid gap-6 xl:grid-cols-[0.85fr_1.15fr]">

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
                  bg-violet-100 text-violet-600
                ">
                  <Move className="h-6 w-6" />
                </div>

                <div>

                  <p className="
                    text-sm font-bold uppercase
                    tracking-wide text-violet-500
                  ">
                    Diagram Components
                  </p>

                  <h2 className="
                    mt-1 text-3xl font-black
                    text-slate-950
                  ">
                    Electrical Symbols
                  </h2>

                </div>

              </div>

              <div className="
                mt-8 grid gap-4 md:grid-cols-2
              ">

                {
                  components.map((item) => {

                    const Icon = item.icon

                    return (
                      <div
                        key={item.name}
                        className="
                          rounded-[24px]
                          border border-slate-200
                          bg-slate-50 p-5
                          transition-all hover:scale-[1.02]
                        "
                      >

                        <div className={`
                          flex h-12 w-12 items-center
                          justify-center rounded-2xl
                          text-white ${item.color}
                        `}>
                          <Icon className="h-6 w-6" />
                        </div>

                        <h3 className="
                          mt-5 text-xl font-black
                          text-slate-950
                        ">
                          {item.name}
                        </h3>

                        <p className="
                          mt-3 text-sm leading-6
                          text-slate-500
                        ">
                          Drag and connect component
                          into intelligent electrical diagrams.
                        </p>

                      </div>
                    )
                  })
                }

              </div>

            </div>

            <div className="
              rounded-[30px]
              border border-cyan-200
              bg-gradient-to-br
              from-cyan-50
              to-blue-50
              p-8 shadow-sm
            ">

              <div className="
                flex h-14 w-14 items-center
                justify-center rounded-2xl
                bg-cyan-600 text-white
              ">
                <Network className="h-7 w-7" />
              </div>

              <p className="
                mt-6 text-sm font-bold uppercase
                tracking-wide text-cyan-500
              ">
                AI Engineering Insight
              </p>

              <div className="
                mt-6 space-y-5 text-sm
                leading-7 text-slate-700
              ">

                <p>
                  • Redundant feeder architecture recommended
                  for critical electrical infrastructure.
                </p>

                <p>
                  • Protection selectivity review advised
                  between MV and LV distribution sections.
                </p>

                <p>
                  • Diagram topology compatible with
                  Tier III electrical redundancy principles.
                </p>

              </div>

            </div>

          </div>

          <div className="
            rounded-[30px]
            border border-slate-200
            bg-white shadow-sm
          ">

            <div className="
              flex items-center justify-between
              border-b border-slate-100
              px-8 py-6
            ">

              <div>

                <p className="
                  text-sm font-bold uppercase
                  tracking-wide text-indigo-500
                ">
                  Intelligent Diagram Canvas
                </p>

                <h2 className="
                  mt-2 text-3xl font-black
                  text-slate-950
                ">
                  Single Line Architecture
                </h2>

              </div>

              <button className="
                inline-flex items-center gap-3
                rounded-2xl bg-slate-950
                px-5 py-3 text-sm font-bold
                text-white transition-all
                hover:scale-105
              ">
                <Download className="h-5 w-5" />
                Export SVG
              </button>

            </div>

            <div className="p-8">

              <div className="
                relative h-[720px]
                overflow-hidden rounded-[30px]
                border border-slate-200
                bg-[radial-gradient(circle_at_center,#eef2ff,#ffffff)]
              ">

                <div className="
                  absolute left-1/2 top-[12%]
                  h-[120px] w-[4px]
                  -translate-x-1/2 bg-slate-300
                " />

                <div className="
                  absolute left-1/2 top-[36%]
                  h-[120px] w-[4px]
                  -translate-x-1/2 bg-slate-300
                " />

                <div className="
                  absolute left-[28%] top-[60%]
                  h-[4px] w-[44%]
                  bg-slate-300
                " />

                {
                  networkNodes.map((node, index) => (

                    <motion.div
                      key={node.title}
                      initial={{
                        opacity: 0,
                        scale: 0.9,
                      }}
                      animate={{
                        opacity: 1,
                        scale: 1,
                      }}
                      transition={{
                        delay: index * 0.1,
                      }}
                      className={`
                        absolute ${node.position}
                        rounded-[26px]
                        border border-slate-200
                        bg-white px-6 py-5 shadow-xl
                      `}
                    >

                      <div className="
                        flex items-center gap-4
                      ">

                        <div className={`
                          h-5 w-5 rounded-full ${node.color}
                        `} />

                        <div>

                          <h3 className="
                            text-lg font-black
                            text-slate-950
                          ">
                            {node.title}
                          </h3>

                          <p className="
                            mt-1 text-xs uppercase
                            tracking-wide text-slate-400
                          ">
                            Electrical Node
                          </p>

                        </div>

                      </div>

                    </motion.div>
                  ))
                }

              </div>

            </div>

          </div>

        </div>

      </div>

    </DashboardLayout>
  )
}
