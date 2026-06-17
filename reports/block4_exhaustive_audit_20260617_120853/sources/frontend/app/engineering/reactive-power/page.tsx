import { DashboardLayout } from "@/components/layout/dashboard-layout"

export default function Page() {
  return (
    <DashboardLayout>
      <div className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">
          Engineering Module
        </p>

        <h1 className="mt-3 text-3xl font-black text-slate-950">
          Reactive Power Compensation
        </h1>

        <p className="mt-4 max-w-3xl text-slate-600">
          Module en cours d’industrialisation frontend premium. Le backend est déjà prêt,
          l’interface avancée sera connectée progressivement.
        </p>
      </div>
    </DashboardLayout>
  )
}
