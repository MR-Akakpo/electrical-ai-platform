"use client"

import {

  Bell,
  Cpu,
  Search

} from "lucide-react"

import { motion } from "framer-motion"


export default function TopNavbar() {

  return (

    <motion.div

      initial={{
        opacity: 0,
        y: -20
      }}

      animate={{
        opacity: 1,
        y: 0
      }}

      className="
        mb-10
        flex
        items-center
        justify-between
      "
    >

      <div>

        <h1 className="
          text-4xl
          font-black
          tracking-tight
        ">

          Engineering Dashboard
        </h1>

        <p className="
          text-gray-400
          mt-2
        ">

          AI-Powered Electrical Engineering Platform
        </p>

      </div>


      <div className="
        flex
        items-center
        gap-4
      ">

        <div className="
          flex
          items-center
          gap-3
          bg-white/5
          border
          border-cyan-500/10
          rounded-2xl
          px-4
          py-3
        ">

          <Search size={18} />

          <input
            placeholder="Search..."
            className="
              bg-transparent
              outline-none
              text-sm
            "
          />

        </div>


        <div className="
          h-12
          w-12
          rounded-2xl
          bg-white/5
          border
          border-cyan-500/10
          flex
          items-center
          justify-center
          cursor-pointer
        ">

          <Bell size={18} />

        </div>


        <div className="
          flex
          items-center
          gap-3
          px-4
          py-3
          rounded-2xl
          bg-cyan-500/10
          border
          border-cyan-500/20
        ">

          <Cpu
            size={18}
            className="text-cyan-400"
          />

          <span className="
            text-sm
            font-medium
          ">

            AI Online
          </span>

        </div>

      </div>

    </motion.div>
  )
}