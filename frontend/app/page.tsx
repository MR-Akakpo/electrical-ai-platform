"use client"

import Link from "next/link"

import { motion } from "framer-motion"

import {

  ArrowRight,
  BrainCircuit,
  Cable,
  ShieldCheck,
  Activity

} from "lucide-react"


const features = [

  {
    title: "IEC Cable Sizing",

    description:
      "Advanced AI-powered electrical cable sizing calculations.",

    icon: <Cable size={28} />
  },

  {
    title: "Protection Analysis",

    description:
      "Intelligent protection and breaker coordination.",

    icon: <ShieldCheck size={28} />
  },

  {
    title: "Engineering Analytics",

    description:
      "Real-time monitoring and engineering insights.",

    icon: <Activity size={28} />
  }
]


export default function HomePage() {

  return (

    <main className="
      min-h-screen
      bg-[#020617]
      text-white
      relative
      overflow-hidden
    ">

      <div className="
        absolute
        inset-0
        bg-[radial-gradient(circle_at_top,rgba(34,211,238,0.15),transparent_40%)]
      " />

      <div className="
        absolute
        inset-0
        bg-[linear-gradient(rgba(255,255,255,0.03)_1px,transparent_1px),
        linear-gradient(90deg,rgba(255,255,255,0.03)_1px,transparent_1px)]
        bg-[size:40px_40px]
      " />


      <section className="
        relative
        z-10
        max-w-7xl
        mx-auto
        px-6
        py-32
      ">

        <motion.div

          initial={{
            opacity: 0,
            y: 40
          }}

          animate={{
            opacity: 1,
            y: 0
          }}

          className="
            max-w-4xl
          "
        >

          <div className="
            inline-flex
            items-center
            gap-3
            px-5
            py-3
            rounded-full
            bg-cyan-500/10
            border
            border-cyan-500/20
            mb-8
          ">

            <BrainCircuit
              size={18}
              className="text-cyan-400"
            />

            <span className="
              text-sm
              font-medium
            ">

              AI-Powered Electrical Engineering

            </span>

          </div>


          <h1 className="
            text-6xl
            xl:text-7xl
            font-black
            leading-tight
            tracking-tight
            mb-8
          ">

            Next Generation

            <span className="
              block
              bg-gradient-to-r
              from-cyan-400
              to-blue-500
              bg-clip-text
              text-transparent
            ">

              Electrical Engineering Platform

            </span>

          </h1>


          <p className="
            text-xl
            text-gray-400
            leading-relaxed
            max-w-3xl
            mb-12
          ">

            An intelligent platform combining
            electrical engineering calculations,
            IEC compliance, analytics, AI-powered
            optimization, and real-time technical
            insights.

          </p>


          <div className="
            flex
            flex-wrap
            gap-5
          ">

            <Link
              href="/dashboard"
              className="
                inline-flex
                items-center
                gap-3
                px-8
                py-5
                rounded-2xl
                bg-cyan-500
                hover:bg-cyan-400
                text-black
                font-bold
                transition-all
              "
            >

              Launch Dashboard

              <ArrowRight size={20} />

            </Link>


            <button
              className="
                px-8
                py-5
                rounded-2xl
                border
                border-white/10
                bg-white/5
                hover:bg-white/10
                transition-all
              "
            >

              Explore Features

            </button>

          </div>

        </motion.div>


        <div className="
          grid
          grid-cols-1
          md:grid-cols-3
          gap-8
          mt-28
        ">

          {

            features.map((feature) => (

              <motion.div

                key={feature.title}

                initial={{
                  opacity: 0,
                  y: 30
                }}

                animate={{
                  opacity: 1,
                  y: 0
                }}

                whileHover={{
                  y: -6
                }}

                className="
                  rounded-3xl
                  border
                  border-cyan-500/10
                  bg-white/5
                  backdrop-blur-xl
                  p-8
                "
              >

                <div className="
                  h-14
                  w-14
                  rounded-2xl
                  bg-cyan-500/10
                  flex
                  items-center
                  justify-center
                  text-cyan-400
                  mb-6
                ">

                  {feature.icon}

                </div>

                <h2 className="
                  text-2xl
                  font-bold
                  mb-4
                ">

                  {feature.title}

                </h2>

                <p className="
                  text-gray-400
                  leading-relaxed
                ">

                  {feature.description}

                </p>

              </motion.div>
            ))
          }

        </div>

      </section>

    </main>
  )
}