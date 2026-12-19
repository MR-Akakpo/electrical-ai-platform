import Link from "next/link"

import {
  Cable,
  ShieldCheck,
  Zap,
  Activity,
  Flame,
  Earth,
  Cpu,
  SunMedium,
  FileSearch,
  FileText,
  FolderKanban,
  BatteryCharging,
} from "lucide-react"

import { DashboardLayout } from "@/components/layout/dashboard-layout"

import {
  EngineeringPageHeader,
} from "@/components/engineering/engineering-page-header"

import {
  PremiumMetricCard,
} from "@/components/engineering/premium-blocks"

const modules = [
  {
    title: "Cable Sizing",
    href: "/engineering/cables",
    description:
      "IEC cable sizing, ampacity, voltage drop and short-circuit withstand.",
    icon: Cable,
    color: "from-blue-600 to-cyan-500",
  },
  {
    title: "Protection Coordination",
    href: "/engineering/protection",
    description:
      "Breaker selection, selectivity and protection engineering.",
    icon: ShieldCheck,
    color: "from-emerald-600 to-teal-500",
  },
  {
    title: "Short Circuit",
    href: "/engineering/short-circuit",
    description:
      "IEC 60909 short-circuit calculations and withstand verification.",
    icon: Zap,
    color: "from-amber-500 to-orange-500",
  },
  {
    title: "Load Flow",
    href: "/engineering/load-flow",
    description:
      "Power balance, load analysis and network capacity verification.",
    icon: Activity,
    color: "from-indigo-600 to-blue-500",
  },
  {
    title: "Arc Flash",
    href: "/engineering/arc-flash",
    description:
      "Arc flash risk analysis and electrical safety recommendations.",
    icon: Flame,
    color: "from-rose-600 to-red-500",
  },
  {
    title: "Earthing",
    href: "/engineering/earthing",
    description:
      "TT, TN-S, TN-C, IT grounding systems and bonding studies.",
    icon: Earth,
    color: "from-lime-600 to-green-500",
  },
  {
    title: "Motors",
    href: "/engineering/motors",
    description:
      "Motor sizing, protections, VFDs and starting studies.",
    icon: Cpu,
    color: "from-violet-600 to-fuchsia-500",
  },
  {
    title: "Reactive Power",
    href: "/engineering/reactive-power",
    description:
      "Power factor correction and capacitor bank studies.",
    icon: BatteryCharging,
    color: "from-sky-600 to-cyan-500",
  },
  {
    title: "Solar PV",
    href: "/engineering/solar-pv",
    description:
      "Advanced photovoltaic and BESS engineering calculations.",
    icon: SunMedium,
    color: "from-yellow-500 to-amber-500",
  },
  {
    title: "Technical Audit",
    href: "/engineering/audit",
    description:
      "Advanced electrical technical audit and compliance scoring.",
    icon: FileSearch,
    color: "from-slate-700 to-slate-900",
  },
  {
    title: "Reports",
    href: "/engineering/reports",
    description:
      "Premium PDF/DOCX engineering reporting system.",
    icon: FileText,
    color: "from-blue-700 to-indigo-700",
  },
  {
    title: "Workspace",
    href: "/engineering/workspace",
    description:
      "Projects, studies, validations and engineering history.",
    icon: FolderKanban,
    color: "from-purple-700 to-indigo-700",
  },
]

export default function EngineeringPage() {
  return (
    <DashboardLayout>

      <EngineeringPageHeader
        eyebrow="Electrical AI Platform"
        title="Enterprise Engineering Suite"
        description="
        Advanced electrical engineering platform for studies,
        protection, auditing, sizing, power quality, critical power
        infrastructure and premium reporting.
        "
      />

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">

        <PremiumMetricCard
          label="Engineering Modules"
          value="12"
          description="Integrated electrical engineering modules."
        />

        <PremiumMetricCard
          label="Standards"
          value="IEC"
          description="Multi-standard engineering architecture."
        />

        <PremiumMetricCard
          label="Reports"
          value="PDF/DOCX"
          description="Premium export and technical reporting engine."
        />

        <PremiumMetricCard
          label="Platform Status"
          value="ONLINE"
          description="Moteur de calcul engineering services operational."
        />

      </div>

      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">

        {modules.map((module) => {

          const Icon = module.icon

          return (
            <Link
              key={module.href}
              href={module.href}
              className="group"
            >
              <div className="relative overflow-hidden rounded-3xl border border-slate-200 bg-white p-7 shadow-sm transition-all duration-300 hover:-translate-y-2 hover:shadow-2xl">

                <div
                  className={`
                    absolute inset-0 opacity-0 transition-opacity duration-300 group-hover:opacity-100
                    bg-gradient-to-br ${module.color}
                  `}
                />

                <div className="relative z-10">

                  <div className="flex items-center justify-between">

                    <div className="rounded-2xl bg-slate-100 p-4 transition-all duration-300 group-hover:bg-white/20">
                      <Icon className="h-7 w-7 text-slate-900 group-hover:text-white" />
                    </div>

                    <div className="rounded-full border border-slate-200 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-slate-500 group-hover:border-white/30 group-hover:text-white">
                      Module
                    </div>

                  </div>

                  <div className="mt-8">

                    <h2 className="text-2xl font-black tracking-tight text-slate-950 transition-colors duration-300 group-hover:text-white">
                      {module.title}
                    </h2>

                    <p className="mt-4 text-sm leading-7 text-slate-600 transition-colors duration-300 group-hover:text-slate-100">
                      {module.description}
                    </p>

                  </div>

                </div>

              </div>
            </Link>
          )
        })}

      </div>

    </DashboardLayout>
  )
}
