"use client"

import type {
  CableSizingFormData,
  CableSizingResult,
} from "@/types/cable-sizing-ui"

type ExportModalProps = {
  open: boolean
  onClose: () => void
  results: CableSizingResult | null
  formData: CableSizingFormData
}

export function ExportModal({
  open,
  onClose,
  results,
}: ExportModalProps) {
  if (!open) return null

  const qualification =
    results?.protection_engineering
      ?.engineering_qualification

  const status =
    qualification?.title ||
    results?.protection_engineering?.decision?.status ||
    "Non évalué"

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="max-h-[90vh] w-full max-w-2xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl">
        <h2 className="text-xl font-black text-slate-950">
          Prévisualisation du rapport
        </h2>
        <p className="mt-2 text-sm leading-6 text-slate-600">
          La qualification de protection exportée reprend la décision
          mode de sécurité, ses limites et les actions restant à
          clôturer.
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-2xl bg-slate-50 p-4 text-sm text-slate-700">
            <p>
              <b>Solution :</b>{" "}
              {results?.selected_cable?.solution_label || "-"}
            </p>
            <p>
              <b>Section :</b>{" "}
              {results?.selected_cable?.section_mm2 ?? "-"} mm²
            </p>
            <p>
              <b>Icc amont :</b>{" "}
              {results?.effective_icc_amont_ka ??
                results?.icc_amont_input_ka ??
                "-"}{" "}
              kA
            </p>
            <p>
              <b>Courant aval estimé :</b>{" "}
              {results?.short_circuit_schneider_a50
                ?.icc_aval_ka ?? "-"}{" "}
              kA
            </p>
            <p>
              <b>Mode :</b>{" "}
              {results?.icc_amont_calculation?.mode ?? "-"}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-700">
            <div className="text-xs font-black uppercase tracking-wide text-slate-500">
              Qualification de protection
            </div>
            <div className="mt-2 text-lg font-black text-slate-950">
              {status}
            </div>
            <p className="mt-2">
              <b>Couverture :</b>{" "}
              {qualification?.evidence_completeness_percent ?? 0} %
            </p>
            <p>
              <b>Actions bloquantes :</b>{" "}
              {qualification?.blocking_action_count ?? 0}
            </p>
            <p>
              <b>Validation finale :</b>{" "}
              {qualification?.final_validation_allowed
                ? "AUTORISÉE"
                : "BLOQUÉE"}
            </p>
          </div>
        </div>

        {qualification &&
          qualification.required_actions.length > 0 && (
            <div className="mt-4 rounded-2xl border border-amber-200 bg-amber-50 p-4">
              <div className="text-xs font-black uppercase tracking-wide text-amber-800">
                Actions à faire apparaître dans le rapport
              </div>
              <div className="mt-3 space-y-2 text-sm text-amber-950">
                {qualification.required_actions.map((action) => (
                  <div
                    key={`${action.category}-${action.code}`}
                  >
                    • {action.label}
                  </div>
                ))}
              </div>
            </div>
          )}

        <div className="mt-4 rounded-2xl border border-blue-200 bg-blue-50 p-4 text-xs leading-5 text-blue-950">
          Le rapport ne doit pas utiliser les termes « conforme » ou
          « validé » lorsque la qualification indique une preuve
          constructeur manquante, une revue d’ingénierie ou une
          non-conformité.
        </div>

        <button
          type="button"
          onClick={onClose}
          className="mt-5 rounded-xl bg-slate-950 px-5 py-2 text-sm font-bold text-white"
        >
          Fermer
        </button>
      </div>
    </div>
  )
}
