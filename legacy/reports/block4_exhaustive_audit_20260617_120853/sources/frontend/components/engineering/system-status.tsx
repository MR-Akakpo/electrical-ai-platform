"use client"

import { motion } from "framer-motion"

import {

  Activity,
  BrainCircuit,
  ShieldCheck,
  Wifi

} from "lucide-react"


const systems = [

  {
    title: "AI Engine",
    status: "ONLINE",
    icon: <BrainCircuit size={18} />,
    color: "bg-green-400"
  },

  {
    title: "IEC Validation",
    status: "ACTIVE",
    icon: <ShieldCheck size={18} />,
    color: "bg-cyan-400"
  },

  {
    title: "System Monitoring",
    status: "RUNNING",
    icon: <Activity size={18} />,
    color: "bg-orange-400"
  },

  {
    title: "Network",
    status: "CONNECTED",
    icon: <Wifi size={18} />,
    color: "bg-purple-400"
  }
]


export default function SystemStatus() {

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

          System Intelligence

        </h2>

        <p className="
          text-gray-400
          mt-2
        ">

          Real-time platform monitoring

        </p>

      </div>


      <div className="
        space-y-4
      ">

        {

          systems.map((system) => (

            <div

              key={system.title}

              className="
                flex
                items-center
                justify-between
                p-4
                rounded-2xl
                bg-black/30
                border
                border-white/10
              "
            >

              <div className="
                flex
                items-center
                gap-4
              ">

                <div className="
                  h-10
                  w-10
                  rounded-xl
                  bg-white/5
                  flex
                  items-center
                  justify-center
                  text-cyan-400
                ">

                  {system.icon}

                </div>

                <div>

                  <p className="
                    font-medium
                  ">

                    {system.title}

                  </p>

                  <p className="
                    text-sm
                    text-gray-400
                  ">

                    Operational

                  </p>

                </div>

              </div>


              <div className="
                flex
                items-center
                gap-3
              ">

                <div className={`
                  h-3
                  w-3
                  rounded-full
                  animate-pulse
                  ${system.color}
                `} />

                <span className="
                  text-sm
                  font-bold
                ">

                  {system.status}

                </span>

              </div>

            </div>
          ))
        }

      </div>

    </motion.div>
  )
}