type NormativeRecommendationsSectionProps = {
  result?: unknown
  language?: string
}

type CableNormativeRecommendation = {
  scope?: string
  reference?: string
  context?: string
  applicability?: string
  recommendation?: string
  checks?: unknown
  severity?: string
  requires_action?: boolean
}

function asRecord(value: unknown): Record<string, unknown> | null {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return value as Record<string, unknown>
  }

  return null
}

function asText(value: unknown): string {
  return typeof value === "string" ? value : ""
}

function getChecks(value: unknown): string[] {
  if (!Array.isArray(value)) {
    return []
  }

  return value.filter((item): item is string => typeof item === "string")
}

function getCableRecommendations(result: unknown): CableNormativeRecommendation[] {
  const root = asRecord(result)
  if (!root) {
    return []
  }

  const raw = root.cable_normative_recommendations ?? root.normative_recommendations
  if (!Array.isArray(raw)) {
    return []
  }

  return raw
    .map((item) => asRecord(item))
    .filter((item): item is Record<string, unknown> => Boolean(item))
    .map((item) => ({
      scope: asText(item.scope),
      reference: asText(item.reference),
      context: asText(item.context),
      applicability: asText(item.applicability),
      recommendation: asText(item.recommendation),
      checks: item.checks,
      severity: asText(item.severity),
      requires_action: item.requires_action === true,
    }))
    .filter((item) => !item.scope || item.scope === "cable_sizing")
}

export function NormativeRecommendationsSection({
  result,
  language = "fr",
}: NormativeRecommendationsSectionProps) {
  const isFr = language === "fr"
  const recommendations = getCableRecommendations(result)

  if (recommendations.length === 0) {
    return null
  }

  return (
    <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.18em] text-slate-500">
            {isFr ? "RÉFÉRENTIEL CÂBLE" : "CABLE REFERENCE"}
          </p>
          <h2 className="mt-2 text-2xl font-black tracking-tight text-slate-950">
            {isFr ? "Recommandations de dimensionnement câble" : "Cable sizing recommendations"}
          </h2>
        </div>

        <span className="rounded-full border border-slate-200 bg-slate-50 px-4 py-2 text-xs font-bold text-slate-700">
          {isFr ? "Après calcul" : "After calculation"}
        </span>
      </div>

      <div className="mt-5 grid gap-3">
        {recommendations.map((item, index) => {
          const checks = getChecks(item.checks)
          const requiresAction = item.requires_action === true

          return (
            <article
              key={`${item.reference}-${item.context}-${index}`}
              className="rounded-2xl border border-slate-100 bg-slate-50 p-4"
            >
              <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                <div>
                  <p className="text-[11px] font-black uppercase tracking-[0.14em] text-slate-500">
                    {item.reference || (isFr ? "Référence câble" : "Cable reference")}
                  </p>
                  <h3 className="mt-2 text-sm font-black text-slate-950">
                    {item.context || (isFr ? "Dimensionnement câble BT" : "LV cable sizing")}
                  </h3>
                </div>

                <span className="w-fit rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] font-black uppercase tracking-[0.12em] text-slate-600">
                  {requiresAction ? (isFr ? "À traiter" : "Action required") : (isFr ? "À vérifier" : "To verify")}
                </span>
              </div>

              {item.recommendation ? (
                <p className="mt-3 text-sm font-semibold leading-6 text-slate-800">
                  {item.recommendation}
                </p>
              ) : null}

              {checks.length > 0 ? (
                <div className="mt-4 flex flex-wrap gap-2">
                  {checks.map((check) => (
                    <span
                      key={check}
                      className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-700"
                    >
                      {check}
                    </span>
                  ))}
                </div>
              ) : null}
            </article>
          )
        })}
      </div>
    </section>
  )
}
