from pathlib import Path

p = Path("components/engineering/cable-sizing/export-modal.tsx")

p.write_text(r'''"use client"

type ExportModalProps = {
  open: boolean
  onClose: () => void
  results: any
  formData: any
}

export function ExportModal({
  open,
  onClose,
  results,
  formData,
}: ExportModalProps) {
  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl">
        <h2 className="text-xl font-black text-slate-950">Export du calcul</h2>
        <p className="mt-2 text-sm text-slate-600">
          Résumé prêt pour export rapport.
        </p>

        <div className="mt-4 rounded-2xl bg-slate-50 p-4 text-sm text-slate-700">
          <p><b>Solution :</b> {results?.selected_cable?.solution_label || "-"}</p>
          <p><b>Section :</b> {results?.selected_cable?.section_mm2 ?? "-"} mm²</p>
          <p><b>Icc amont :</b> {results?.effective_icc_amont_ka ?? results?.icc_amont_input_ka ?? "-"} kA</p>
          <p><b>Icc aval A50 :</b> {results?.short_circuit_schneider_a50?.icc_aval_ka ?? "-"} kA</p>
          <p><b>Mode :</b> {results?.icc_amont_calculation?.mode ?? "-"}</p>
        </div>

        <button
          onClick={onClose}
          className="mt-5 rounded-xl bg-slate-950 px-5 py-2 text-sm font-bold text-white"
        >
          Fermer
        </button>
      </div>
    </div>
  )
}
''', encoding="utf-8")

print("EXPORT_MODAL_PROPS_FIXED_OK")
