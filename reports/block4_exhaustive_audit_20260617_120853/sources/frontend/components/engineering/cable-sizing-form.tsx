"use client"

import { useState } from "react"

import { motion } from "framer-motion"

import {

  CableSizingRequest

} from "@/types/cable"

import {

  calculateCableSizing

} from "@/services/api/cable"

import {

  Zap,
  Cable,
  ShieldCheck

} from "lucide-react"

import {

  useCableStore

} from "@/store/cable-store"


export default function CableSizingForm() {

  const [loading, setLoading] =
    useState(false)

  const {

    result,

    setResult

  } = useCableStore()


  const [formData, setFormData] =
    useState<CableSizingRequest>({

      power_kw: 90,

      voltage: 400,

      power_factor: 0.9,

      phase: "three",

      length_m: 120,

      temperature_factor: 0.91,

      grouping_factor: 0.8,

      installation_method: "C",

      material: "copper"
    })


  async function handleSubmit(
    e: React.FormEvent
  ) {

    e.preventDefault()

    try {

      setLoading(true)

      const response =
        await calculateCableSizing(
          formData
        )

      setResult(response)

    } catch (error) {

      console.error(error)

    } finally {

      setLoading(false)
    }
  }


  function updateField(

    field: string,

    value: string | number
  ) {

    setFormData((prev) => ({

      ...prev,

      [field]: value
    }))
  }


  return (

    <div className="text-white">

      <div className="
        grid
        grid-cols-1
        lg:grid-cols-2
        gap-8
      ">

        <motion.div

          initial={{
            opacity: 0,
            x: -40
          }}

          animate={{
            opacity: 1,
            x: 0
          }}

          className="
            bg-white/5
            border
            border-cyan-500/20
            rounded-3xl
            p-8
            backdrop-blur-xl
          "
        >

          <div className="
            flex
            items-center
            gap-3
            mb-8
          ">

            <Zap className="
              text-cyan-400
            " />

            <h1 className="
              text-3xl
              font-bold
            ">

              Cable Sizing AI

            </h1>

          </div>


          <form
            onSubmit={handleSubmit}
            className="space-y-5"
          >

            <input
              type="number"
              placeholder="Power (kW)"
              value={formData.power_kw}
              onChange={(e) =>
                updateField(
                  "power_kw",
                  Number(e.target.value)
                )
              }
              className="
                w-full
                bg-black/40
                border
                border-white/10
                rounded-xl
                p-4
              "
            />

            <input
              type="number"
              placeholder="Voltage"
              value={formData.voltage}
              onChange={(e) =>
                updateField(
                  "voltage",
                  Number(e.target.value)
                )
              }
              className="
                w-full
                bg-black/40
                border
                border-white/10
                rounded-xl
                p-4
              "
            />

            <input
              type="number"
              step="0.01"
              placeholder="Power Factor"
              value={formData.power_factor}
              onChange={(e) =>
                updateField(
                  "power_factor",
                  Number(e.target.value)
                )
              }
              className="
                w-full
                bg-black/40
                border
                border-white/10
                rounded-xl
                p-4
              "
            />

            <input
              type="number"
              placeholder="Length (m)"
              value={formData.length_m}
              onChange={(e) =>
                updateField(
                  "length_m",
                  Number(e.target.value)
                )
              }
              className="
                w-full
                bg-black/40
                border
                border-white/10
                rounded-xl
                p-4
              "
            />

            <button
              type="submit"
              className="
                w-full
                bg-cyan-500
                hover:bg-cyan-400
                text-black
                font-bold
                p-4
                rounded-xl
                transition-all
              "
            >

              {

                loading

                  ? "Calculating..."

                  : "Run IEC Calculation"
              }

            </button>

          </form>

        </motion.div>


        <motion.div

          initial={{
            opacity: 0,
            x: 40
          }}

          animate={{
            opacity: 1,
            x: 0
          }}

          className="
            bg-white/5
            border
            border-cyan-500/20
            rounded-3xl
            p-8
            backdrop-blur-xl
          "
        >

          <div className="
            flex
            items-center
            gap-3
            mb-8
          ">

            <Cable className="
              text-cyan-400
            " />

            <h2 className="
              text-3xl
              font-bold
            ">

              Engineering Results

            </h2>

          </div>


          {

            result && (

              <div className="
                space-y-6
              ">

                <ResultCard
                  title="Current"
                  value={`${result.current} A`}
                />

                <ResultCard
                  title="Cable Section"
                  value={`${result.optimized_cable.section_mm2} mm²`}
                />

                <ResultCard
                  title="Recommended Breaker"
                  value={`${result.optimized_cable.recommended_breaker_a} A`}
                />

                <ResultCard
                  title="Voltage Drop"
                  value={`${result.optimized_cable.voltage_drop.voltage_drop_percent} %`}
                />

                <ResultCard
                  title="Short Circuit Capacity"
                  value={`${result.optimized_cable.short_circuit_capacity_a} A`}
                />


                <div className={`
                  rounded-2xl
                  p-6
                  border
                  ${

                    result.optimized_cable
                      .validation.compliant

                      ? "bg-green-500/20 border-green-500/30"

                      : "bg-red-500/20 border-red-500/30"
                  }
                `}>

                  <div className="
                    flex
                    items-center
                    gap-4
                  ">

                    <ShieldCheck />

                    <div>

                      <p className="
                        font-bold
                      ">

                        {

                          result.optimized_cable
                            .validation
                            .compliant

                            ? "IEC COMPLIANT"

                            : "NON COMPLIANT"
                        }

                      </p>

                      <p className="
                        text-sm
                        text-gray-300
                      ">

                        Engineering validation status

                      </p>

                    </div>

                  </div>

                </div>

              </div>
            )
          }

        </motion.div>

      </div>

    </div>
  )
}


function ResultCard({

  title,

  value

}: {

  title: string

  value: string
}) {

  return (

    <div className="
      bg-black/30
      rounded-2xl
      p-6
      border
      border-white/10
    ">

      <p className="
        text-gray-400
        mb-2
      ">

        {title}

      </p>

      <p className="
        text-4xl
        font-black
      ">

        {value}

      </p>

    </div>
  )
}