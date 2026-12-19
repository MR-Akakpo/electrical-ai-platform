"use client"

import { motion } from "framer-motion"

import {

  Brain,
  CheckCircle2,
  AlertTriangle

} from "lucide-react"

import {

  useCableStore

} from "@/store/cable-store"


export default function AiRecommendations() {

  const {

    result

  } = useCableStore()


  const compliant =
    result?.optimized_cable.validation
      .compliant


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

      <div className="
        flex
        items-center
        gap-3
        mb-6
      ">

        <Brain className="
          text-cyan-400
        " />

        <h2 className="
          text-2xl
          font-bold
        ">

          AI Engineering Analysis
        </h2>

      </div>


      {

        !result && (

          <div className="
            text-gray-400
          ">

            Run an IEC calculation
            to generate AI insights.

          </div>
        )
      }


      {

        result && (

          <div className="
            space-y-5
          ">

            <div className="
              p-5
              rounded-2xl
              bg-black/30
              border
              border-white/10
            ">

              <div className="
                flex
                items-center
                gap-3
                mb-3
              ">

                {

                  compliant
                    ? (
                      <CheckCircle2
                        className="
                          text-green-400
                        "
                      />
                    )

                    : (
                      <AlertTriangle
                        className="
                          text-red-400
                        "
                      />
                    )
                }

                <h3 className="
                  font-bold
                  text-lg
                ">

                  Compliance Status
                </h3>

              </div>

              <p className="
                text-gray-300
              ">

                {

                  compliant

                    ? "The cable sizing is compliant with IEC constraints."

                    : "The installation requires optimization."
                }

              </p>

            </div>


            <div className="
              p-5
              rounded-2xl
              bg-black/30
              border
              border-white/10
            ">

              <h3 className="
                font-bold
                mb-3
              ">

                Engineering Recommendations
              </h3>

              <ul className="
                space-y-3
                text-gray-300
              ">

                {

                  result
                    .optimized_cable
                    .recommendations
                    .map(

                      (
                        recommendation,
                        index
                      ) => (

                        <li
                          key={index}
                          className="
                            flex
                            items-start
                            gap-3
                          "
                        >

                          <div className="
                            h-2
                            w-2
                            rounded-full
                            bg-cyan-400
                            mt-2
                          " />

                          {recommendation}

                        </li>
                      )
                    )
                }

              </ul>

            </div>

          </div>
        )
      }

    </motion.div>
  )
}