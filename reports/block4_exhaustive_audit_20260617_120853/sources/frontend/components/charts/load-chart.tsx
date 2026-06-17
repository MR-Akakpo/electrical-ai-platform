"use client"

import {

  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  BarChart,
  Bar

} from "recharts"

import { motion } from "framer-motion"

import {

  useCableStore

} from "@/store/cable-store"


export default function LoadChart() {

  const {

    result

  } = useCableStore()


  const data = result
    ? [

        {
          name: "Current",
          value: result.current
        },

        {
          name: "Breaker",
          value:
            result.optimized_cable
              .recommended_breaker_a
        },

        {
          name: "Ampacity",
          value:
            result.optimized_cable
              .corrected_ampacity
        },

        {
          name: "Voltage Drop",
          value:
            result.optimized_cable
              .voltage_drop
              .voltage_drop_percent
        }
      ]

    : []


  return (

    <motion.div

      initial={{
        opacity: 0,
        y: 30
      }}

      animate={{
        opacity: 1,
        y: 0
      }}

      className="
        rounded-3xl
        border
        border-cyan-500/10
        bg-white/5
        backdrop-blur-xl
        p-6
      "
    >

      <div className="mb-6">

        <h2 className="
          text-2xl
          font-bold
        ">

          IEC Analytics
        </h2>

        <p className="
          text-gray-400
          mt-2
        ">

          Real-time engineering calculations
        </p>

      </div>


      <div className="h-[350px]">

        <ResponsiveContainer
          width="100%"
          height="100%"
        >

          <BarChart data={data}>

            <CartesianGrid
              strokeDasharray="3 3"
              stroke="#1f2937"
            />

            <XAxis
              dataKey="name"
              stroke="#9ca3af"
            />

            <YAxis
              stroke="#9ca3af"
            />

            <Tooltip />

            <Bar
              dataKey="value"
              radius={[10, 10, 0, 0]}
              fill="#22d3ee"
            />

          </BarChart>

        </ResponsiveContainer>

      </div>

    </motion.div>
  )
}