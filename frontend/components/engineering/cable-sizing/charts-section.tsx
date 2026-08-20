"use client"

import type {
  CableOption,
  CableSizingResult,
} from "@/types/cable-sizing-ui"

type Props = {
  results: CableSizingResult
}

function finiteNumber(
  value: unknown
): number | null {
  if (
    value === null ||
    value === undefined ||
    value === ""
  ) {
    return null
  }

  const parsed = Number(value)

  return Number.isFinite(parsed)
    ? parsed
    : null
}

function formatValue(
  value: number | null,
  decimals = 1,
): string {
  if (value === null) {
    return "\u2014"
  }

  if (Number.isInteger(value)) {
    return String(value)
  }

  return value
    .toFixed(decimals)
    .replace(/\.?0+$/, "")
}

export function ChartsSection({
  results,
}: Props) {
  const selected =
    results?.selected_cable ||
    results?.optimized_cable?.selected ||
    null

  const evaluated =
    Array.isArray(
      results?.evaluated_options
    )
      ? results.evaluated_options
      : []

  const designCurrent =
    finiteNumber(
      results?.required_current_with_margin_a
    ) || 0


  const selectedSection =
    finiteNumber(
      selected?.section_mm2
    )

  return (
    <section className="rounded-[28px] border border-slate-200 bg-white p-6 shadow-sm">
      <p className="text-xs font-black uppercase tracking-[0.16em] text-violet-600">
        Analyse comparative
      </p>

      <h2 className="mt-2 text-2xl font-black text-slate-950">
        Analyse des options de c&acirc;bles
      </h2>

      <p className="mt-3 text-sm leading-6 text-slate-600">
        Comparaison des sections &eacute;valu&eacute;es selon
        l&apos;intensit&eacute; admissible corrig&eacute;e, la marge thermique
        et la chute de tension.
      </p>

      <div className="mt-6 grid gap-4 xl:grid-cols-2">
        {evaluated
          .slice(0, 12)
          .map(
            (
              item: CableOption,
              index: number
            ) => {
              const iz =
                finiteNumber(
                  item.corrected_ampacity_a
                ) || 0

              const utilization =
                designCurrent > 0 &&
                iz > 0
                  ? (
                      designCurrent /
                      iz
                    ) * 100
                  : null

              const thermalMargin =
                designCurrent > 0 &&
                iz > 0
                  ? (
                      (
                        iz -
                        designCurrent
                      ) /
                      designCurrent
                    ) * 100
                  : null

              const voltageDrop =
                finiteNumber(
                  item.voltage_drop_percent
                )

              const width =
                utilization === null
                  ? 0
                  : Math.min(
                      100,
                      Math.max(
                        0,
                        utilization
                      )
                    )

              const compliant =
                item.compliant === true


              const itemSection =
                finiteNumber(
                  item.section_mm2
                )

              const isSelected =
                selectedSection !== null &&
                itemSection !== null &&
                Math.abs(
                  selectedSection -
                  itemSection
                ) < 1e-9

              return (
                <div
                  key={`${item.section_mm2}-${index}`}
                  className={`rounded-2xl border p-4 ${
                    isSelected
                      ? "border-blue-300 bg-blue-50/80 ring-1 ring-blue-200"
                      : compliant
                        ? "border-emerald-200 bg-emerald-50/70"
                        : "border-rose-200 bg-rose-50/70"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <div className="font-black text-slate-950">
                        {item.section_mm2} mm&sup2;
                      </div>

                      {isSelected && (
                        <span className="rounded-full border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-black uppercase tracking-wide text-blue-700">
                          Retenue
                        </span>
                      )}
                    </div>

                    <div className="text-sm font-bold text-slate-700">
                      Iz corrig&eacute; :{" "}
                      {formatValue(
                        finiteNumber(
                          item.corrected_ampacity_a
                        ),
                        1
                      )}{" "}
                      A
                    </div>
                  </div>

                  <div className="mt-3 h-3 overflow-hidden rounded-full bg-white">
                    <div
                      className={`h-full rounded-full ${
                        isSelected
                          ? "bg-blue-600"
                          : compliant
                            ? "bg-emerald-500"
                            : "bg-rose-500"
                      }`}
                      style={{
                        width:
                          `${width}%`,
                      }}
                    />
                  </div>

                  <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs font-semibold text-slate-600">
                    <span>
                      Utilisation thermique :{" "}
                      {formatValue(
                        utilization,
                        1
                      )} %
                    </span>

                    <span>
                      Marge thermique :{" "}
                      {formatValue(
                        thermalMargin,
                        1
                      )} %
                    </span>

                    <span>
                      {"\u0394U"} :{" "}
                      {formatValue(
                        voltageDrop,
                        2
                      )} %
                    </span>
                  </div>
                </div>
              )
            }
          )}
      </div>

      {evaluated.length === 0 && (
        <div className="mt-6 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
          Aucune matrice comparative n&apos;est disponible pour ce calcul.
        </div>
      )}

      {selected &&
        !evaluated.some(
          (item: CableOption) =>
            selectedSection !== null &&
            finiteNumber(item.section_mm2) !== null &&
            Math.abs(
              selectedSection -
              Number(item.section_mm2)
            ) < 1e-9
        ) && (
        <div className="mt-6 rounded-2xl border border-emerald-200 bg-emerald-50 p-5">
          <div className="text-xs font-black uppercase tracking-wide text-emerald-700">
            Solution retenue
          </div>

          <h3 className="mt-1 text-xl font-black text-emerald-950">
            Section s&eacute;lectionn&eacute;e :{" "}
            {selected.section_mm2} mm&sup2;
          </h3>
        </div>
      )}
    </section>
  )
}
