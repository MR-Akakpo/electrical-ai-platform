"use client"

import { useState } from "react"

import {
  BrainCircuit,
  Send,
  ShieldCheck,
  Zap,
  Cable,
  FileText,
  Activity,
} from "lucide-react"

import { motion } from "framer-motion"

import { DashboardLayout } from "@/components/layout/dashboard-layout"

const quickSuggestions = [
  "Optimize cable sizing for voltage drop",
  "Audit HTA grounding system",
  "Generate protection coordination recommendations",
  "Explain harmonic distortion impact",
  "Create engineering report summary",
  "Recommend MV surge protection strategy",
]

const aiResponses = [
  {
    trigger: "cable",
    response:
      "Recommended increasing cable section to reduce voltage drop and improve thermal margin compliance.",
  },
  {
    trigger: "ground",
    response:
      "Grounding resistance exceeds recommended engineering threshold for critical installations.",
  },
  {
    trigger: "harmonic",
    response:
      "High THDi detected. Consider harmonic filters or K-rated transformer configuration.",
  },
  {
    trigger: "protection",
    response:
      "Protection coordination review recommended between upstream breaker and feeder protection.",
  },
]

export default function AICopilotPage() {

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Welcome to the AI Engineering Copilot. Ask about electrical engineering, audits, protections, cable sizing, HTA/BT systems or compliance.",
    },
  ])

  const [input, setInput] = useState("")

  function generateResponse(question: string) {

    const lower = question.toLowerCase()

    for (const item of aiResponses) {

      if (lower.includes(item.trigger)) {
        return item.response
      }
    }

    return "Engineering analysis completed. Additional technical validation and IEC compliance review recommended."
  }

  function sendMessage(customText?: string) {

    const finalMessage = customText || input

    if (!finalMessage.trim()) return

    const userMessage = {
      role: "user",
      content: finalMessage,
    }

    const aiMessage = {
      role: "assistant",
      content: generateResponse(finalMessage),
    }

    setMessages((prev) => [
      ...prev,
      userMessage,
      aiMessage,
    ])

    setInput("")
  }

  return (
    <DashboardLayout>

      <div className="space-y-10">

        <div className="
          relative overflow-hidden rounded-[34px]
          border border-slate-200
          bg-gradient-to-br
          from-slate-950
          via-violet-950
          to-blue-950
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
              <BrainCircuit className="h-4 w-4" />
              AI Electrical Engineering Assistant
            </div>

            <h1 className="
              mt-6 text-5xl font-black tracking-tight
            ">
              AI Engineering Copilot
            </h1>

            <p className="
              mt-6 max-w-4xl text-lg leading-8
              text-slate-300
            ">
              Intelligent electrical engineering assistant
              for cable sizing, protection systems,
              HTA/BT networks, audits, compliance,
              power quality and engineering reporting.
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
              bg-violet-600 text-white
            ">
              <BrainCircuit className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-slate-500
            ">
              AI Status
            </p>

            <h2 className="
              mt-3 text-4xl font-black text-slate-950
            ">
              ACTIVE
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
              <ShieldCheck className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-slate-500
            ">
              IEC Validation
            </p>

            <h2 className="
              mt-3 text-4xl font-black text-slate-950
            ">
              READY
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
              <Activity className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-slate-500
            ">
              Engineering Models
            </p>

            <h2 className="
              mt-3 text-4xl font-black text-slate-950
            ">
              MULTI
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
              bg-blue-600 text-white
            ">
              <Zap className="h-7 w-7" />
            </div>

            <p className="
              mt-6 text-sm font-bold uppercase
              tracking-wide text-slate-500
            ">
              Engineering Workflows
            </p>

            <h2 className="
              mt-3 text-4xl font-black text-slate-950
            ">
              ONLINE
            </h2>

          </div>

        </div>

        <div className="grid gap-6 xl:grid-cols-[0.8fr_1.4fr]">

          <div className="
            rounded-[30px]
            border border-slate-200
            bg-white p-8 shadow-sm
          ">

            <p className="
              text-sm font-bold uppercase
              tracking-wide text-violet-500
            ">
              AI Suggestions
            </p>

            <h2 className="
              mt-2 text-3xl font-black text-slate-950
            ">
              Quick Engineering Actions
            </h2>

            <div className="mt-8 space-y-4">

              {
                quickSuggestions.map((item) => (

                  <button
                    key={item}
                    onClick={() => sendMessage(item)}
                    className="
                      w-full rounded-2xl border
                      border-slate-200 bg-slate-50
                      px-5 py-4 text-left text-sm
                      font-semibold text-slate-700
                      transition-all hover:border-violet-300
                      hover:bg-violet-50
                    "
                  >
                    {item}
                  </button>
                ))
              }

            </div>

            <div className="
              mt-10 rounded-[28px]
              bg-gradient-to-br
              from-blue-600
              to-violet-600
              p-6 text-white
            ">

              <div className="
                flex h-12 w-12 items-center
                justify-center rounded-2xl
                bg-white/15
              ">
                <Cable className="h-6 w-6" />
              </div>

              <h3 className="
                mt-6 text-2xl font-black
              ">
                Engineering Knowledge
              </h3>

              <p className="
                mt-4 text-sm leading-7 text-white/85
              ">
                AI assistant specialized in
                electrical engineering workflows,
                compliance validation and
                intelligent technical recommendations.
              </p>

            </div>

          </div>

          <div className="
            flex h-[780px] flex-col overflow-hidden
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
                  tracking-wide text-violet-500
                ">
                  AI Conversation
                </p>

                <h2 className="
                  mt-2 text-3xl font-black text-slate-950
                ">
                  Engineering Copilot Workspace
                </h2>

              </div>

              <div className="
                rounded-full bg-emerald-100
                px-4 py-2 text-sm font-bold
                text-emerald-700
              ">
                ONLINE
              </div>

            </div>

            <div className="
              flex-1 space-y-5 overflow-auto
              bg-slate-50 p-8
            ">

              {
                messages.map((message, index) => (

                  <motion.div
                    key={index}
                    initial={{
                      opacity: 0,
                      y: 10,
                    }}
                    animate={{
                      opacity: 1,
                      y: 0,
                    }}
                    className={`
                      max-w-[85%] rounded-[24px]
                      px-6 py-5 text-sm
                      leading-7 shadow-sm
                      ${
                        message.role === "assistant"
                          ? "bg-white text-slate-700"
                          : "ml-auto bg-violet-600 text-white"
                      }
                    `}
                  >
                    {message.content}
                  </motion.div>
                ))
              }

            </div>

            <div className="
              border-t border-slate-100
              bg-white p-6
            ">

              <div className="
                flex items-center gap-4
              ">

                <input
                  value={input}
                  onChange={(event) =>
                    setInput(event.target.value)
                  }
                  placeholder="Ask the AI Engineering Copilot..."
                  className="
                    h-14 flex-1 rounded-2xl
                    border border-slate-200
                    bg-slate-50 px-5 text-sm
                    font-medium text-slate-700
                    outline-none transition-all
                    focus:border-violet-400
                    focus:bg-white
                  "
                />

                <button
                  onClick={() => sendMessage()}
                  className="
                    flex h-14 w-14 items-center
                    justify-center rounded-2xl
                    bg-violet-600 text-white
                    transition-all hover:scale-105
                  "
                >
                  <Send className="h-5 w-5" />
                </button>

              </div>

            </div>

          </div>

        </div>

      </div>

    </DashboardLayout>
  )
}
