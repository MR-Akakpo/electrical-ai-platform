"use client"

import { motion } from "framer-motion"

import {

  Activity,
  Cable,
  ShieldCheck,
  Zap

} from "lucide-react"


const cards = [

  {
    title: "System Load",
    value: "90 kW",
    icon: <Zap size={22} />,
    glow: "from-cyan-500/20 to-blue-500/20"
  },

  {
    title: "Cable Section",
    value: "35 mm²",
    icon: <Cable size={22} />,
    glow: "from-purple-500/20 to-cyan-500/20"
  },

  {
    title: "IEC Compliance",
    value: "VALID",
    icon: <ShieldCheck size={22} />,
    glow: "from-green-500/20 to-emerald-500/20"
  },

  {
    title: "Network Status",
    value: "STABLE",
    icon: <Activity size={22} />,
    glow: "from-orange-500/20 to-red-500/20"
  }
]


export default function KpiCards() {

  return (

    <div className="
      grid
      grid-cols-1
      md:grid-cols-2
      xl:grid-cols-4
      gap-6
      mb-10
    ">

      {

        cards.map((card, index) => (

          <motion.div

            key={card.title}

            initial={{
              opacity: 0,
              y: 30
            }}

            animate={{
              opacity: 1,
              y: 0
            }}

            transition={{
              delay: index * 0.1
            }}

            whileHover={{
              y: -4
            }}

            className={`
              relative
              overflow-hidden
              rounded-3xl
              border
              border-white/10
              bg-white/5
              backdrop-blur-xl
              p-6
            `}
          >

            <div className={`
              absolute
              inset-0
              bg-gradient-to-br
              ${card.glow}
              opacity-40
            `} />

            <div className="
              relative
              z-10
            ">

              <div className="
                flex
                items-center
                justify-between
                mb-6
              ">

                <div className="
                  h-12
                  w-12
                  rounded-2xl
                  bg-black/30
                  flex
                  items-center
                  justify-center
                  text-cyan-400
                ">

                  {card.icon}

                </div>

              </div>

              <p className="
                text-gray-400
                text-sm
                mb-2
              ">

                {card.title}

              </p>

              <h2 className="
                text-3xl
                font-black
              ">

                {card.value}

              </h2>

            </div>

          </motion.div>
        ))
      }

    </div>
  )
}