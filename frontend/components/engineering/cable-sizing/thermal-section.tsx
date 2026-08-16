type ThermalSectionProps = {
  formData: unknown
  setFormData?: unknown
  language: string
  result?: unknown
}

type DataRecord = Record<string, unknown>

function asRecord(value: unknown): DataRecord {
  return value && typeof value === "object" ? (value as DataRecord) : {}
}

function firstRecord(...values: unknown[]): DataRecord {
  for (const value of values) {
    const record = asRecord(value)
    if (Object.keys(record).length > 0) return record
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

function formatValue(value: number | null, unit = "") {
  if (value === null) return "—"
  const rounded = Math.abs(value) >= 100 ? value.toFixed(0) : value.toFixed(2).replace(/\.?0+$/, "")
  return unit ? `${rounded} ${unit}` : rounded
}

function MetricCard({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <p className="text-[11px] font-black uppercase tracking-[0.16em] text-slate-500">
        {label}
      </p>
      <p className="mt-3 text-2xl font-black text-slate-950">{value}</p>
      {detail && <p className="mt-2 text-xs font-semibold text-slate-500">{detail}</p>}
    </div>
  )
}

export function ThermalSection({ language, result }: ThermalSectionProps) {
  const isFr = language === "fr"
  const resultRecord = asRecord(result)
  const hasResult = Object.keys(resultRecord).length > 0

  const selectedCable = hasResult
    ? firstRecord(
        resultRecord.selected_cable,
        resultRecord.cable,
        resultRecord.selectedCable,
        firstRecord(resultRecord.optimized_cable).selected,
      )
    : {}

  const factors = hasResult
    ? firstRecord(
        selectedCable.correction_factors,
        selectedCable.factors,
        resultRecord.correction_factors,
      )
    : {}

  const ib = hasResult
    ? numberFrom(
        selectedCable.required_current_a,
        selectedCable.design_current_a,
        resultRecord.required_current_a,
        resultRecord.design_current_a,
        resultRecord.current,
      )
    : null

  const iz = hasResult
    ? numberFrom(
        selectedCable.corrected_ampacity_total_a,
        selectedCable.iz_total_a,
        selectedCable.corrected_ampacity_a,
        resultRecord.corrected_ampacity_total_a,
      )
    : null

  const margin = hasResult
    ? numberFrom(
        selectedCable.ampacity_margin_percent,
        selectedCable.thermal_margin_percent,
        resultRecord.ampacity_margin_percent,
      )
    : null

  const kFactor = hasResult
    ? numberFrom(
        selectedCable.global_correction_factor,
        resultRecord.global_correction_factor,
        factors.K,
        factors.k,
        factors.k_final,
      )
    : null

  // H1.10ZZH_V1D_RESTORE_THERMAL_SECTION_CANONICAL_VALUES_UI_ONLY START
  const h110zzhCanonicalMargin =
    typeof ib === "number" && Number.isFinite(ib) && ib > 0 && typeof iz === "number" && Number.isFinite(iz)
      ? ((iz - ib) / ib) * 100
      : margin

  const h110zzhThermalCompliant =
    typeof ib === "number" && Number.isFinite(ib) && ib > 0 && typeof iz === "number" && Number.isFinite(iz)
      ? iz >= ib
      : null

  const thermalStatus =
    h110zzhThermalCompliant === null
      ? isFr
        ? "Après calcul"
        : "After calculation"
      : h110zzhThermalCompliant
        ? isFr
          ? "Conforme"
          : "Compliant"
        : isFr
          ? "Non conforme"
          : "Non-compliant"
  // H1.10ZZH_V1D_RESTORE_THERMAL_SECTION_CANONICAL_VALUES_UI_ONLY END

  return (
    <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.18em] text-orange-600">
            {isFr ? "Résultat thermique" : "Thermal result"}
          </p>
          <h2 className="mt-2 text-2xl font-black tracking-tight text-slate-950">
            {isFr ? "Capacité admissible du câble" : "Cable ampacity"}
          </h2>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
            {isFr
              ? "Synthèse calculée après dimensionnement : courant retenu, capacité admissible corrigée, marge et facteur global de correction."
              : "Calculated sizing summary: design current, corrected ampacity, margin and global correction factor."}
          </p>
        </div>
        <span className="inline-flex w-fit rounded-full bg-slate-950 px-4 py-2 text-xs font-black text-white">
          {thermalStatus}
        </span>
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label={isFr ? "Ib retenu" : "Design current"}
          value={formatValue(ib, "A")}
          detail={isFr ? "Disponible après calcul" : "Available after calculation"}
        />
        <MetricCard
          label={isFr ? "Iz corrigé" : "Corrected Iz"}
          value={formatValue(iz, "A")}
          detail={isFr ? "Capacité admissible corrigée" : "Corrected ampacity"}
        />
        <MetricCard
          label={isFr ? "Marge thermique" : "Thermal margin"}
          value={formatValue(h110zzhCanonicalMargin, "%")}
          detail={isFr ? "Écart disponible sur l’ampacité" : "Available ampacity margin"}
        />
        <MetricCard
          label={isFr ? "Facteur K global" : "Global K factor"}
          value={formatValue(kFactor)}
          detail={isFr ? "Produit des corrections applicables" : "Applied correction product"}
        />
      </div>
    </section>
  )
}
