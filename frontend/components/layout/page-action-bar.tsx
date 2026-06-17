"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { ArrowLeft, LayoutDashboard, FileText, BrainCircuit, Menu } from "lucide-react"

export function PageActionBar() {
  const pathname = usePathname()

  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-3xl border border-slate-200 bg-white/90 px-5 py-4 shadow-sm backdrop-blur">
      <div className="flex flex-wrap items-center gap-3">
        <Link href="/dashboard" className="inline-flex items-center gap-2 rounded-2xl bg-slate-950 px-4 py-2 text-sm font-bold text-white">
          <LayoutDashboard className="h-4 w-4" />
          Dashboard
        </Link>

        <Link href="/engineering" className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-2 text-sm font-bold text-slate-700">
          <Menu className="h-4 w-4" />
          Menu ingénierie
        </Link>

        {pathname !== "/dashboard" && (
          <button
            onClick={() => history.back()}
            className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-2 text-sm font-bold text-slate-700"
          >
            <ArrowLeft className="h-4 w-4" />
            Retour
          </button>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Link href="/engineering/report-center" className="inline-flex items-center gap-2 rounded-2xl bg-blue-600 px-4 py-2 text-sm font-bold text-white">
          <FileText className="h-4 w-4" />
          Rapports / Exports
        </Link>

        <Link href="/engineering/ai-copilot" className="inline-flex items-center gap-2 rounded-2xl bg-violet-600 px-4 py-2 text-sm font-bold text-white">
          <BrainCircuit className="h-4 w-4" />
          Copilote IA
        </Link>
      </div>
    </div>
  )
}
