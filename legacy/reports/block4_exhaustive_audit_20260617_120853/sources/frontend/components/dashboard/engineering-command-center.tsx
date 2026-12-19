"use client"

import { useLanguage } from "@/context/language-context"
import { motion } from "framer-motion"
import {
  Activity,
  ShieldCheck,
  Zap,
  FileText,
  BrainCircuit,
  AlertTriangle,
  LineChart,
  Workflow,
} from "lucide-react"

export function EngineeringCommandCenter() {
  const { t, language } = useLanguage()

  const kpis = [
    {
      title: language === "fr" ? "Études engineering" : "Engineering Studies",
      value: "248",
      icon: LineChart,
      description:
        language === "fr"
          ? "Calculs électriques générés"
          : "Electrical calculations generated",
    },
    {
      title: language === "fr" ? "Score conformité" : "Compliance Score",
      value: "96%",
      icon: ShieldCheck,
      description:
        language === "fr"
          ? "Conformité engineering globale"
          : "Global engineering conformity",
    },
    {
      title: language === "fr" ? "Recommandations IA" : "AI Recommendations",
      value: "1,284",
      icon: BrainCircuit,
      description:
        language === "fr"
          ? "Analyses engineering générées"
          : "AI engineering insights generated",
    },
    {
      title: language === "fr" ? "Rapports générés" : "Generated Reports",
      value: "412",
      icon: FileText,
      description:
        language === "fr"
          ? "Exports PDF et DOCX"
          : "PDF and DOCX exports",
    },
  ]

  const activities = [
    {
      title:
        language === "fr"
          ? "Audit poste HTA terminé"
          : "HTA substation audit completed",
      status:
        language === "fr"
          ? "Conformité validée"
          : "Compliance validated",
    },
    {
      title:
        language === "fr"
          ? "Optimisation dimensionnement câble"
          : "Cable sizing optimization",
      status:
        language === "fr"
          ? "Chute de tension réduite"
          : "Voltage drop reduced",
    },
    {
      title:
        language === "fr"
          ? "Analyse coordination protections"
          : "Protection coordination analysis",
      status:
        language === "fr"
          ? "Réglages relais générés"
          : "Relay settings generated",
    },
    {
      title:
        language === "fr"
          ? "Revue engineering data center"
          : "Data center engineering review",
      status:
        language === "fr"
          ? "Alignement Tier III vérifié"
          : "Tier III alignment verified",
    },
  ]

  const workflows = [
    {
      title: language === "fr" ? "Audit intelligent" : "Intelligent Audit",
      icon: ShieldCheck,
      color: "from-emerald-500 to-teal-500",
    },
    {
      title: language === "fr" ? "Ingénierie câbles" : "Cable Engineering",
      icon: Zap,
      color: "from-blue-600 to-cyan-500",
    },
    {
      title: language === "fr" ? "Copilote IA Engineering" : "AI Engineering Copilot",
      icon: BrainCircuit,
      color: "from-violet-600 to-fuchsia-500",
    },
    {
      title: language === "fr" ? "Rapports premium" : "Premium Reporting",
      icon: FileText,
      color: "from-orange-500 to-rose-500",
    },
  ]

  return (
    <div className="space-y-10">
      <div className="relative overflow-hidden rounded-[32px] border border-slate-200 bg-gradient-to-br from-slate-950 via-slate-900 to-blue-950 p-10 text-white shadow-2xl">
        <div className="absolute right-0 top-0 h-72 w-72 rounded-full bg-cyan-500/20 blur-3xl" />
        <div className="absolute bottom-0 left-0 h-72 w-72 rounded-full bg-violet-500/20 blur-3xl" />

        <div className="relative z-10 max-w-4xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 text-xs font-bold uppercase tracking-[0.3em] text-cyan-200 backdrop-blur">
            <Workflow className="h-4 w-4" />
            Electrical AI Engineering Platform
          </div>

          <h1 className="mt-6 text-5xl font-black leading-tight tracking-tight">
            {t("dashboard.title")}
          </h1>

          <p className="mt-6 max-w-3xl text-lg leading-8 text-slate-300">
            {t("dashboard.subtitle")}
          </p>

          <div className="mt-8 flex flex-wrap gap-4">
            <div className="rounded-2xl border border-white/10 bg-white/5 px-5 py-4 backdrop-blur">
              <p className="text-xs uppercase tracking-widest text-cyan-200">
                {t("dashboard.systemStatus")}
              </p>
              <p className="mt-2 text-2xl font-black text-emerald-400">
                {t("dashboard.online")}
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/5 px-5 py-4 backdrop-blur">
              <p className="text-xs uppercase tracking-widest text-cyan-200">
                {t("dashboard.aiEngine")}
              </p>
              <p className="mt-2 text-2xl font-black">
                {t("dashboard.active")}
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/5 px-5 py-4 backdrop-blur">
              <p className="text-xs uppercase tracking-widest text-cyan-200">
                {t("dashboard.complianceEngine")}
              </p>
              <p className="mt-2 text-2xl font-black">
                IEC READY
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-4">
        {kpis.map((item, index) => {
          const Icon = item.icon

          return (
            <motion.div
              key={item.title}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.08 }}
              className="rounded-[28px] border border-slate-200 bg-white p-7 shadow-sm"
            >
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-950 text-white">
                <Icon className="h-7 w-7" />
              </div>

              <p className="mt-6 text-sm font-bold uppercase tracking-wide text-slate-500">
                {item.title}
              </p>

              <h3 className="mt-3 text-5xl font-black tracking-tight text-slate-950">
                {item.value}
              </h3>

              <p className="mt-4 text-sm leading-6 text-slate-500">
                {item.description}
              </p>
            </motion.div>
          )
        })}
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <div className="rounded-[30px] border border-slate-200 bg-white p-8 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-orange-100 text-orange-600">
              <Activity className="h-6 w-6" />
            </div>

            <div>
              <p className="text-sm font-bold uppercase tracking-wide text-orange-500">
                {language === "fr" ? "Activité engineering" : "Live Engineering Activity"}
              </p>

              <h2 className="mt-1 text-3xl font-black text-slate-950">
                {language === "fr" ? "Opérations engineering" : "Engineering Operations"}
              </h2>
            </div>
          </div>

          <div className="mt-8 space-y-5">
            {activities.map((item) => (
              <div key={item.title} className="rounded-2xl border border-slate-100 bg-slate-50 p-5">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <h3 className="text-lg font-bold text-slate-900">
                      {item.title}
                    </h3>
                    <p className="mt-2 text-sm leading-6 text-slate-500">
                      {item.status}
                    </p>
                  </div>

                  <div className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-700">
                    {language === "fr" ? "VALIDÉ" : "VALIDATED"}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-[30px] border border-slate-200 bg-white p-8 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-violet-100 text-violet-600">
              <Workflow className="h-6 w-6" />
            </div>

            <div>
              <p className="text-sm font-bold uppercase tracking-wide text-violet-500">
                {language === "fr" ? "Workflows engineering" : "Engineering Workflows"}
              </p>

              <h2 className="mt-1 text-3xl font-black text-slate-950">
                {language === "fr" ? "Modules intelligents" : "Intelligent Modules"}
              </h2>
            </div>
          </div>

          <div className="mt-8 grid gap-5 md:grid-cols-2">
            {workflows.map((item) => {
              const Icon = item.icon

              return (
                <div
                  key={item.title}
                  className={`rounded-[26px] bg-gradient-to-br ${item.color} p-6 text-white shadow-xl`}
                >
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/15 backdrop-blur">
                    <Icon className="h-6 w-6" />
                  </div>

                  <h3 className="mt-6 text-2xl font-black">
                    {item.title}
                  </h3>

                  <p className="mt-3 text-sm leading-6 text-white/80">
                    {language === "fr"
                      ? "Workflow unifié alimenté par l'analyse électrique intelligente."
                      : "Unified engineering workflow powered by intelligent electrical analysis."}
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      <div className="rounded-[30px] border border-rose-200 bg-gradient-to-r from-rose-50 to-orange-50 p-8 shadow-sm">
        <div className="flex items-start gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-rose-500 text-white">
            <AlertTriangle className="h-7 w-7" />
          </div>

          <div>
            <p className="text-sm font-bold uppercase tracking-wide text-rose-500">
              {language === "fr" ? "Surveillance engineering" : "Engineering Monitoring"}
            </p>

            <h2 className="mt-2 text-3xl font-black text-slate-950">
              {language === "fr" ? "Alertes critiques engineering" : "Critical Engineering Alerts"}
            </h2>

            <div className="mt-6 space-y-4 text-sm leading-7 text-slate-700">
              <p>
                {language === "fr"
                  ? "• Distorsion harmonique détectée au-dessus du seuil recommandé sur un départ UPS."
                  : "• Harmonic distortion detected above recommended threshold on UPS feeder section."}
              </p>

              <p>
                {language === "fr"
                  ? "• Résistance de terre proche de la limite engineering sur un réseau industriel."
                  : "• Grounding resistance approaching engineering limit on industrial feeder network."}
              </p>

              <p>
                {language === "fr"
                  ? "• Optimisation de chute de tension recommandée sur un départ BT longue distance."
                  : "• Voltage drop optimization recommended on long-distance LV distribution feeder."}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
