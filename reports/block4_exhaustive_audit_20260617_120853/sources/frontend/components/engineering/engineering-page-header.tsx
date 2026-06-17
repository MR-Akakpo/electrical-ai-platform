import { ReactNode } from "react"

interface EngineeringPageHeaderProps {
  eyebrow: string
  title: string
  description: string
  actions?: ReactNode
}

export function EngineeringPageHeader({
  eyebrow,
  title,
  description,
  actions,
}: EngineeringPageHeaderProps) {
  return (
    <div className="relative overflow-hidden rounded-3xl border border-slate-200 bg-gradient-to-br from-slate-950 via-blue-950 to-slate-900 p-8 text-white shadow-2xl">
      <div className="absolute right-0 top-0 h-48 w-48 rounded-full bg-blue-500/20 blur-3xl" />
      <div className="absolute bottom-0 left-0 h-40 w-40 rounded-full bg-cyan-400/10 blur-3xl" />

      <div className="relative z-10 flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.25em] text-blue-300">
            {eyebrow}
          </p>

          <h1 className="mt-3 max-w-4xl text-4xl font-black tracking-tight">
            {title}
          </h1>

          <p className="mt-4 max-w-3xl text-base leading-7 text-slate-300">
            {description}
          </p>
        </div>

        {actions && (
          <div className="flex shrink-0 gap-3">
            {actions}
          </div>
        )}
      </div>
    </div>
  )
}
