import { ReactNode } from "react"

interface PremiumMetricCardProps {
  label: string
  value: string | number
  unit?: string
  description?: string
}

export function PremiumMetricCard({
  label,
  value,
  unit,
  description,
}: PremiumMetricCardProps) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-xl">
      <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        {label}
      </p>

      <div className="mt-3 flex items-end gap-2">
        <p className="text-4xl font-black text-slate-950">
          {value}
        </p>

        {unit && (
          <p className="mb-1 text-sm font-semibold text-slate-500">
            {unit}
          </p>
        )}
      </div>

      {description && (
        <p className="mt-3 text-sm leading-6 text-slate-500">
          {description}
        </p>
      )}
    </div>
  )
}

interface PremiumSectionProps {
  title: string
  description?: string
  children: ReactNode
}

export function PremiumSection({
  title,
  description,
  children,
}: PremiumSectionProps) {
  return (
    <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-6">
        <h2 className="text-xl font-bold text-slate-950">
          {title}
        </h2>

        {description && (
          <p className="mt-2 text-sm leading-6 text-slate-500">
            {description}
          </p>
        )}
      </div>

      {children}
    </section>
  )
}
