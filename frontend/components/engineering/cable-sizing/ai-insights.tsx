"use client"

import type {
  CableSizingFormData,
  CableSizingResult,
} from "@/types/cable-sizing-ui"

type Props = {
  formData: CableSizingFormData
  results: CableSizingResult
}

type RefStatus =
  | "Applicable"
  | "\u00c0 confirmer selon projet"
  | "Non utilis\u00e9 dans ce calcul"

type EngineeringReference = {
  domain: string
  code: string
  title: string
  status: RefStatus
  reason: string
}

function numberOrNull(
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

function metric(
  value: number | null,
  suffix = "",
): string | null {
  if (value === null) {
    return null
  }

  const rendered =
    Number.isInteger(value)
      ? String(value)
      : value
          .toFixed(2)
          .replace(/\.?0+$/, "")

  return `${rendered}${suffix}`
}

function buildReferences(
  formData: CableSizingFormData,
  results: CableSizingResult,
): EngineeringReference[] {
  const refs: EngineeringReference[] = []

  refs.push({
    domain: "Dimensionnement BT",
    code: "IEC 60364 / NF C 15-100",
    title:
      "Installations \u00e9lectriques basse tension",
    status: "Applicable",
    reason:
      "R\u00e9f\u00e9rence g\u00e9n\u00e9rale pour le dimensionnement des canalisations, les conditions d'installation, le conducteur neutre et les v\u00e9rifications associ\u00e9es au circuit.",
  })

  refs.push({
    domain: "Canalisations",
    code: "IEC 60364-5-52",
    title:
      "Choix et mise en oeuvre des canalisations \u00e9lectriques",
    status: "Applicable",
    reason:
      "R\u00e9f\u00e9rence de dimensionnement pour la section, le mode de pose, l'intensit\u00e9 admissible, les facteurs de correction et la chute de tension.",
  })

  if (
    ["xlpe", "epr", "hepr"].includes(
      String(
        formData?.insulation_type || ""
      ).toLowerCase()
    )
  ) {
    refs.push({
      domain:
        "C\u00e2bles d'\u00e9nergie",
      code: "IEC 60502",
      title:
        "C\u00e2bles \u00e0 isolation extrud\u00e9e",
      status:
        "\u00c0 confirmer selon projet",
      reason:
        "Une isolation extrud\u00e9e est renseign\u00e9e. La r\u00e9f\u00e9rence pr\u00e9cise d\u00e9pend de la tension assign\u00e9e, de la construction du c\u00e2ble, des conditions d'installation et des donn\u00e9es fabricant.",
    })
  }

  if (
    [
      "buried",
      "underground",
      "direct_buried",
    ].includes(
      String(
        formData?.installation_method || ""
      ).toLowerCase()
    )
  ) {
    refs.push({
      domain:
        "Calcul thermique avanc\u00e9",
      code: "IEC 60287",
      title:
        "Calcul du courant admissible des c\u00e2bles",
      status:
        "\u00c0 confirmer selon projet",
      reason:
        "Une pose enterr\u00e9e est renseign\u00e9e : r\u00e9sistivit\u00e9 thermique du sol, profondeur, espacement, temp\u00e9rature du sol et conditions r\u00e9elles de dissipation doivent \u00eatre confirm\u00e9s.",
    })
  }

  const harmonicAnalysis =
    results?.harmonic_analysis

  const harmonicMode = String(
    harmonicAnalysis?.mode ||
      formData?.harmonic_data_mode ||
      ""
  ).toLowerCase()

  const thdi = numberOrNull(
    formData?.thdi_percent
  )

  const thdv = numberOrNull(
    formData?.thdv_percent
  )

  const dominantOrder = numberOrNull(
    harmonicAnalysis?.dominant_harmonic_order
  )

  const dominantAmplitude = numberOrNull(
    harmonicAnalysis?.dominant_harmonic_percent
  )

  const dominantFrequency = numberOrNull(
    harmonicAnalysis?.dominant_harmonic_frequency_hz
  )

  if (
    harmonicMode === "measured" ||
    harmonicMode === "engine_estimate" ||
    harmonicMode === "estimated" ||
    (thdi !== null && thdi > 0) ||
    (thdv !== null && thdv > 0)
  ) {
    const parts: string[] = []

    const thdiText = metric(
      thdi,
      " %"
    )

    const thdvText = metric(
      thdv,
      " %"
    )

    if (thdiText) {
      parts.push(
        `THDi ${thdiText}`
      )
    }

    if (thdvText) {
      parts.push(
        `THDv ${thdvText}`
      )
    }

    if (dominantOrder !== null) {
      let dominantText =
        `H${dominantOrder}`

      const amplitudeText =
        metric(
          dominantAmplitude,
          " %"
        )

      const frequencyText =
        metric(
          dominantFrequency,
          " Hz"
        )

      if (amplitudeText) {
        dominantText +=
          ` \u00e0 ${amplitudeText}`
      }

      if (frequencyText) {
        dominantText +=
          ` (${frequencyText})`
      }

      parts.push(
        `composante dominante ${dominantText}`
      )
    }

    const summary =
      parts.length > 0
        ? parts.join(" \u00b7 ")
        : "analyse harmonique estimative"

    refs.push({
      domain: "Harmoniques",
      code:
        "IEC 61000 / IEC 60364-5-52",
      title:
        "Qualit\u00e9 de l'\u00e9nergie et \u00e9chauffement harmonique",
      status:
        "\u00c0 confirmer selon projet",
      reason:
        `${summary}. V\u00e9rifier l'incidence des harmoniques sur l'\u00e9chauffement des conducteurs, le facteur de correction applicable et, en pr\u00e9sence d'un neutre, le courant associ\u00e9 aux composantes homopolaires.`,
    })
  }

  if (
    String(
      formData?.current_type || ""
    ).toUpperCase() === "DC"
  ) {
    refs.push({
      domain: "Courant continu",
      code: "IEC 60364",
      title:
        "Canalisations en courant continu",
      status:
        "\u00c0 confirmer selon projet",
      reason:
        "Circuit DC d\u00e9tect\u00e9 : confirmer polarit\u00e9, tension assign\u00e9e, longueur, chute de tension, mode de pose, temp\u00e9rature et section des conducteurs positif et n\u00e9gatif.",
    })
  }

  return refs
}

function badgeClass(
  status: RefStatus
) {
  if (status === "Applicable") {
    return "bg-emerald-100 text-emerald-700"
  }

  if (
    status ===
    "\u00c0 confirmer selon projet"
  ) {
    return "bg-amber-100 text-amber-700"
  }

  return "bg-slate-100 text-slate-700"
}

export function AIInsights({
  formData,
  results,
}: Props) {
  const references =
    buildReferences(
      formData,
      results
    )

  const cableOnly =
    results?.study_scope !==
    "cable_with_protection"

  const scopeLabel =
    cableOnly
      ? "Dimensionnement c\u00e2ble uniquement"
      : "Volet c\u00e2ble de l'\u00e9tude combin\u00e9e"

  return (
    <section className="rounded-[28px] border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.16em] text-blue-600">
            R&eacute;f&eacute;rences d&apos;ing&eacute;nierie
          </p>

          <h2 className="mt-2 text-2xl font-black text-slate-950">
            R&eacute;f&eacute;rences techniques du dimensionnement c&acirc;ble
          </h2>
        </div>

        <span className="rounded-full border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-bold text-blue-700">
          {scopeLabel}
        </span>
      </div>

      <p className="mt-3 max-w-5xl text-sm leading-6 text-slate-600">
        R&eacute;f&eacute;rences orient&eacute;es selon les donn&eacute;es et
        les hypoth&egrave;ses de dimensionnement. Elles compl&egrave;tent la
        note de calcul sans se substituer aux prescriptions du projet, aux
        conditions r&eacute;elles de pose ni aux fiches fabricant.
      </p>

      <div className="mt-6 overflow-x-auto">
        <table className="w-full min-w-[880px] text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
              <th className="py-3 pr-4">
                Domaine
              </th>

              <th className="py-3 pr-4">
                R&eacute;f&eacute;rence
              </th>

              <th className="py-3 pr-4">
                Statut
              </th>

              <th className="py-3">
                Justification
              </th>
            </tr>
          </thead>

          <tbody>
            {references.map(
              (ref, index) => (
                <tr
                  key={`${ref.code}-${index}`}
                  className="border-b border-slate-100 align-top"
                >
                  <td className="py-4 pr-4 font-black text-slate-900">
                    {ref.domain}
                  </td>

                  <td className="py-4 pr-4">
                    <p className="font-black text-blue-700">
                      {ref.code}
                    </p>

                    <p className="mt-1 text-xs leading-5 text-slate-500">
                      {ref.title}
                    </p>
                  </td>

                  <td className="py-4 pr-4">
                    <span
                      className={`inline-flex rounded-full px-3 py-1 text-xs font-black ${badgeClass(
                        ref.status
                      )}`}
                    >
                      {ref.status}
                    </span>
                  </td>

                  <td className="py-4 leading-6 text-slate-700">
                    {ref.reason}
                  </td>
                </tr>
              )
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
