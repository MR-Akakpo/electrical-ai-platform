"use client"

type StudyScope = "cable_only" | "cable_with_protection"

type Props = {
  value: StudyScope
  onChange: (value: StudyScope) => void
  language: string
}

const options = [
  {
    value: "cable_only" as const,
    titleFr: "Dimensionnement câble seul",
    titleEn: "Cable sizing only",
    descriptionFr:
      "Rapport centré sur la section, la chute de tension, les conditions de pose, les harmoniques, Iz et la marge thermique.",
    descriptionEn:
      "Report focused on section, voltage drop, installation conditions, harmonics, Iz and thermal margin.",
  },
  {
    value: "cable_with_protection" as const,
    titleFr: "Câble + validation protection",
    titleEn: "Cable + protection validation",
    descriptionFr:
      "Ajoute Icc minimale, déclenchement, pouvoir de coupure, durée de coupure et coordination câble/protection dans l’onglet Protection.",
    descriptionEn:
      "Adds minimum fault current, tripping, breaking capacity, clearing time and cable/protection coordination in the Protection tab.",
  },
]

export function StudyScopeSection({ value, onChange, language }: Props) {
  const isFr = language === "fr"

  return (
    <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex flex-col gap-2">
        <p className="text-xs font-black uppercase tracking-[0.18em] text-blue-600">
          {isFr ? "PÉRIMÈTRE DE L’ÉTUDE" : "STUDY SCOPE"}
        </p>
        <h2 className="text-xl font-black tracking-tight text-slate-950">
          {isFr ? "Choix du niveau d’analyse" : "Analysis level"}
        </h2>
        <p className="max-w-4xl text-sm leading-6 text-slate-600">
          {isFr
            ? "Le dimensionnement câble reste autonome. La validation protection peut être ajoutée uniquement lorsque l’étude le nécessite."
            : "Cable sizing remains standalone. Protection validation can be added only when the study requires it."}
        </p>
      </div>

      <div className="mt-5 grid gap-3 lg:grid-cols-2">
        {options.map((option) => {
          const active = value === option.value
          return (
            <button
              key={option.value}
              type="button"
              onClick={() => onChange(option.value)}
              className={[
                "rounded-2xl border p-4 text-left transition",
                active
                  ? "border-blue-600 bg-blue-50 shadow-sm"
                  : "border-slate-200 bg-slate-50 hover:border-blue-200 hover:bg-white",
              ].join(" ")}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-base font-black text-slate-950">
                    {isFr ? option.titleFr : option.titleEn}
                  </p>
                  <p className="mt-2 text-sm leading-6 text-slate-600">
                    {isFr ? option.descriptionFr : option.descriptionEn}
                  </p>
                </div>
                <span
                  className={[
                    "mt-1 inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs font-black",
                    active
                      ? "border-blue-600 bg-blue-600 text-white"
                      : "border-slate-300 bg-white text-slate-400",
                  ].join(" ")}
                >
                  {active ? "✓" : ""}
                </span>
              </div>
            </button>
          )
        })}
      </div>
    </section>
  )
}
