"use client"

import type { CableSizingFormData, CableSizingResult } from "@/types/cable-sizing-ui"

type Props = {
  formData: CableSizingFormData
  results: CableSizingResult
}

type RefStatus = "Applicable" | "A confirmer selon projet" | "Non utilise dans ce calcul"

type EngineeringReference = {
  domain: string
  code: string
  title: string
  status: RefStatus
  reason: string
}

function buildReferences(
  formData: CableSizingFormData,
  results: CableSizingResult,
): EngineeringReference[] {
  const refs: EngineeringReference[] = []

  refs.push({
    domain: "Module cable BT",
    code: "IEC 60364 / NF C 15-100",
    title: "Installations electriques basse tension",
    status: "Applicable",
    reason: "Reference generale pour les installations BT, la protection des circuits, les regimes de neutre et les verifications de securite.",
  })

  refs.push({
    domain: "Canalisations",
    code: "IEC 60364-5-52",
    title: "Choix et mise en oeuvre des canalisations electriques",
    status: "Applicable",
    reason: "Utilisee pour orienter les criteres de section, mode de pose, courant admissible, facteurs de correction et chute de tension.",
  })

  if (Number(formData?.fault_current_ka || 0) > 0) {
    refs.push({
      domain: "Court-circuit",
      code: "IEC 60909",
      title: "Calcul des courants de court-circuit",
      status: "Applicable",
      reason: "Ik renseigne : verification du pouvoir de coupure et de la tenue thermique au court-circuit.",
    })
  }

  if (results?.selected_cable?.protection || results?.optimized_cable?.selected?.protection) {
    refs.push({
      domain: "Protection BT",
      code: "IEC 60947-2",
      title: "Disjoncteurs basse tension",
      status: "Applicable",
      reason: "Protection selectionnee : verification In, Icu/Ics et compatibilite avec le cable.",
    })
  }

  if (["xlpe", "epr", "hepr"].includes(String(formData?.insulation_type || "").toLowerCase())) {
    refs.push({
      domain: "Cable energie",
      code: "IEC 60502",
      title: "Cables d'energie a isolation extrudee",
      status: "A confirmer selon projet",
      reason: "Isolation extrudee detectee. La norme exacte depend de la tension assignee, de la construction du cable et du fabricant.",
    })
  }

  if (["buried", "underground", "direct_buried"].includes(String(formData?.installation_method || "").toLowerCase())) {
    refs.push({
      domain: "Calcul thermique avance",
      code: "IEC 60287",
      title: "Calcul du courant admissible des cables",
      status: "A confirmer selon projet",
      reason: "Pose enterree detectee : resistivite thermique du sol, profondeur, espacement et temperature du sol doivent etre verifies.",
    })
  }

  if (Number(formData?.thdi_percent || 0) >= 15) {
    refs.push({
      domain: "Harmoniques",
      code: "IEC 61000 / IEC 60364-5-52",
      title: "Compatibilite electromagnetique et echauffement harmonique",
      status: "A confirmer selon projet",
      reason: "THDI significatif : verifier echauffement additionnel, neutre, declassement et besoin de filtrage.",
    })
  }

  if (String(formData?.current_type || "").toUpperCase() === "DC") {
    refs.push({
      domain: "Courant continu",
      code: "IEC 60364 DC / IEC 60947 DC",
      title: "Distribution et protection en courant continu",
      status: "A confirmer selon projet",
      reason: "Circuit DC detecte : verifier coupure DC, polarite, arc DC et appareillage compatible.",
    })
  }

  return refs
}

function badgeClass(status: RefStatus) {
  if (status === "Applicable") return "bg-emerald-100 text-emerald-700"
  if (status === "A confirmer selon projet") return "bg-amber-100 text-amber-700"
  return "bg-slate-100 text-slate-700"
}

export function AIInsights({ formData, results }: Props) {
  const references = buildReferences(formData, results)

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <p className="text-sm font-black uppercase tracking-wide text-blue-600">
        ENGINEERING REFERENCES
      </p>

      <h2 className="mt-3 text-3xl font-black text-slate-950">
        Orientation normative du module cable BT
      </h2>

      <p className="mt-3 max-w-4xl text-slate-600">
        References orientees selon les hypotheses du calcul. Cette section ne remplace pas
        la validation normative finale, les guides constructeurs ni les exigences specifiques du projet.
      </p>

      <div className="mt-8 overflow-x-auto">
        <table className="w-full min-w-[950px] text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <th className="py-3">Domaine</th>
              <th className="py-3">Reference</th>
              <th className="py-3">Statut</th>
              <th className="py-3">Justification</th>
            </tr>
          </thead>

          <tbody>
            {references.map((ref, index) => (
              <tr key={index} className="border-b border-slate-100 align-top">
                <td className="py-4 font-black text-slate-900">{ref.domain}</td>
                <td className="py-4">
                  <p className="font-black text-blue-700">{ref.code}</p>
                  <p className="mt-1 text-xs text-slate-500">{ref.title}</p>
                </td>
                <td className="py-4">
                  <span className={`rounded-full px-3 py-1 text-xs font-black ${badgeClass(ref.status)}`}>
                    {ref.status}
                  </span>
                </td>
                <td className="py-4 leading-6 text-slate-700">{ref.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
