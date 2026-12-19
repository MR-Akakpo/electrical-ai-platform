type ProtectionThermalFaultCardProps = {
  engineering?: unknown
}

type DataRecord = Record<string, unknown>

function asRecord(value: unknown): DataRecord {
  return value && typeof value === "object" ? (value as DataRecord) : {}
}

function firstRecord(...values: unknown[]): DataRecord {
  for (const value of values) {
    const candidate = asRecord(value)
    if (Object.keys(candidate).length > 0) return candidate
  }
  return {}
}

function numberFrom(...values: unknown[]): number | null {
  for (const value of values) {
    if (typeof value === "number" && Number.isFinite(value)) return value
    if (typeof value === "string" && value.trim() !== "") {
      const parsed = Number(value)
      if (Number.isFinite(parsed)) return parsed
    }
  }
  return null
}

function stringFrom(...values: unknown[]): string | null {
  for (const value of values) {
    if (typeof value === "string" && value.trim() !== "") return value
  }
  return null
}

function formatValue(value: number | null, unit = "") {
  if (value === null) return "—"
  const rounded = Math.abs(value) >= 100 ? value.toFixed(0) : value.toFixed(3).replace(/\.?0+$/, "")
  return unit ? `${rounded} ${unit}` : rounded
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-amber-100 bg-white/80 p-4">
      <p className="text-[11px] font-black uppercase tracking-[0.16em] text-amber-700">
        {label}
      </p>
      <p className="mt-3 text-lg font-black text-slate-950">{value}</p>
    </div>
  )
}

export function ProtectionThermalFaultCard({ engineering }: ProtectionThermalFaultCardProps) {
  const root = asRecord(engineering)
  const selectedCable = firstRecord(
    root.selected_cable,
    root.cable,
    root.cable_result,
    root.selectedCable,
  )
  const decision = firstRecord(root.decision, root.protection_decision)

  const iccMax = numberFrom(
    selectedCable.thermal_fault_current_ka,
    selectedCable.effective_fault_current_ka,
    root.fault_current_ka,
    root.icc_ka,
  )
  const iccMin = numberFrom(
    selectedCable.effective_fault_current_min_ka,
    selectedCable.fault_current_min_ka,
    root.fault_current_min_ka,
    root.icc_min_ka,
  )
  const duration = numberFrom(
    selectedCable.effective_fault_duration_s,
    selectedCable.fault_duration_s,
    root.effective_fault_duration_s,
    root.fault_duration_s,
  )
  const withstand = numberFrom(
    selectedCable.short_circuit_withstand_ka,
    selectedCable.thermal_withstand_ka,
    root.short_circuit_withstand_ka,
  )
  const source = stringFrom(
    asRecord(selectedCable.fault_duration_determination).source,
    asRecord(root.fault_duration_determination).source,
    decision.fault_duration_source,
  )

  return (
    <section className="rounded-[30px] border border-amber-200 bg-gradient-to-br from-amber-50 via-white to-orange-50 p-6 shadow-sm lg:p-8">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.2em] text-amber-700">
            Protection du câble
          </p>
          <h2 className="mt-3 text-2xl font-black text-slate-950">
            Court-circuit thermique câble
          </h2>
          <p className="mt-2 max-w-4xl text-sm leading-6 text-slate-600">
            Vérification associée au défaut, à la durée de coupure et à la tenue thermique du câble.
          </p>
        </div>
        <span className="inline-flex w-fit rounded-full bg-amber-700 px-4 py-2 text-xs font-black text-white">
          Vérification protection
        </span>
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <Detail label="Icc retenu" value={formatValue(iccMax, "kA")} />
        <Detail label="Icc minimale" value={formatValue(iccMin, "kA")} />
        <Detail label="Durée de coupure" value={formatValue(duration, "s")} />
        <Detail label="Tenue admissible" value={formatValue(withstand, "kA")} />
        <Detail label="Origine durée" value={source || "—"} />
      </div>
    </section>
  )
}
