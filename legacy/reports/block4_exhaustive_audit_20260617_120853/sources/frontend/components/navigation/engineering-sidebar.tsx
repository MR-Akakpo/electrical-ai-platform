"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"

import { LanguageSelector } from "@/components/navigation/language-selector"
import { useLanguage } from "@/context/language-context"

import {
  Cable,
  ShieldCheck,
  Zap,
  Activity,
  Flame,
  Earth,
  SunMedium,
  Cpu,
  BatteryCharging,
  FileSearch,
  FileText,
  FolderKanban,
  LayoutDashboard,
  BrainCircuit,
  Network,
} from "lucide-react"

const navigationItems = [
  { fr: "Tableau de bord", en: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { fr: "Centre ingénierie", en: "Engineering Hub", href: "/engineering", icon: FolderKanban },
  { fr: "Copilote IA", en: "AI Copilot", href: "/engineering/ai-copilot", icon: BrainCircuit },
  { fr: "Centre rapports", en: "Report Center", href: "/engineering/report-center", icon: FileText },
  { fr: "Réseau HTA/BT", en: "HTA/BT Network", href: "/engineering/network-workspace", icon: Network },
  { fr: "Dimensionnement câbles", en: "Cable Sizing", href: "/engineering/cables", icon: Cable },
  { fr: "Protections", en: "Protection", href: "/engineering/protection", icon: ShieldCheck },
  { fr: "Court-circuit", en: "Short Circuit", href: "/engineering/short-circuit", icon: Zap },
  { fr: "Load Flow", en: "Load Flow", href: "/engineering/load-flow", icon: Activity },
  { fr: "Arc Flash", en: "Arc Flash", href: "/engineering/arc-flash", icon: Flame },
  { fr: "Mise à la terre", en: "Earthing", href: "/engineering/earthing", icon: Earth },
  { fr: "Moteurs", en: "Motors", href: "/engineering/motors", icon: Cpu },
  { fr: "Énergie réactive", en: "Reactive Power", href: "/engineering/reactive-power", icon: BatteryCharging },
  { fr: "Solaire PV", en: "Solar PV", href: "/engineering/solar-pv", icon: SunMedium },
  { fr: "Audit technique", en: "Technical Audit", href: "/engineering/audit", icon: FileSearch },
  { fr: "Audit intelligent", en: "Audit Intelligence", href: "/engineering/audit-intelligence", icon: FileSearch },
  { fr: "Espace projet", en: "Workspace", href: "/engineering/workspace", icon: FolderKanban },
]

export function EngineeringSidebar() {
  const pathname = usePathname()
  const { language, t } = useLanguage()

  return (
    <aside className="sticky top-0 h-screen w-[290px] overflow-y-auto border-r border-slate-200 bg-white/90 backdrop-blur-xl">
      <div className="px-6 py-6 border-b border-slate-200">
        <h1 className="text-xl font-black text-slate-950">
          Electrical AI
        </h1>

        <p className="text-sm text-slate-500 mt-1">
          {t("engineering.platform")}
        </p>

        <div className="mt-4">
          <LanguageSelector />
        </div>
      </div>

      <nav className="p-4 space-y-1">
        {navigationItems.map((item) => {
          const Icon = item.icon

          const isActive =
            pathname === item.href ||
            pathname.startsWith(`${item.href}/`)

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`
                flex items-center gap-3 rounded-2xl px-4 py-3 text-sm font-bold transition-all
                ${
                  isActive
                    ? "bg-slate-950 text-white shadow-lg"
                    : "text-slate-700 hover:bg-slate-100"
                }
              `}
            >
              <Icon className="h-5 w-5" />
              <span>{language === "fr" ? item.fr : item.en}</span>
            </Link>
          )
        })}
      </nav>
    </aside>
  )
}
