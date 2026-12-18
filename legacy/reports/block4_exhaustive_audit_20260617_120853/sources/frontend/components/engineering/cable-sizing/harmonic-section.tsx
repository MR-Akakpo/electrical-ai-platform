"use client"

import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"

type Props = {
  formData: any
  setFormData: (data: any) => void
  language: string
}

export function HarmonicSection({
  formData,
  setFormData,
  language,
}: Props) {
  const nonLinear =
    formData.load_behavior === "non_linear" ||
    formData.load_behavior === "harmonic_rich" ||
    Number(formData.thdi_percent || 0) > 15

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-8">
        <p className="text-sm font-bold uppercase tracking-wide text-fuchsia-600">
          POWER QUALITY ENGINEERING
        </p>

        <h2 className="mt-3 text-3xl font-black text-slate-950">
          {language === "fr" ? "Analyse harmonique" : "Harmonic Analysis"}
        </h2>

        <p className="mt-3 max-w-3xl text-slate-600">
          {language === "fr"
            ? "Analyse THDi, THDv, facteur K, surcharge du neutre et déclassement thermique lié aux harmoniques."
            : "THDi, THDv, K-factor, neutral overload and harmonic thermal derating analysis."}
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">THDi / ih3 (%)</label>
          <ValidatedNumberInput label="THDi" unit="%" value={formData.thdi_percent} min={0} max={100} step={0.1} field="thdi_percent" formData={formData} setFormData={setFormData} language={language} />
            <p className="text-xs text-slate-500">
              {language === "fr"
                ? "Utilisé directement pour Kn Schneider, neutre chargé et déclassement harmonique."
                : "Directly used for Schneider Kn, loaded neutral and harmonic derating."}
            </p>
        </div>

        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">THDv (%)</label>
          <ValidatedNumberInput label="THDv" unit="%" value={formData.thdv_percent} min={0} max={100} step={0.1} field="thdv_percent" formData={formData} setFormData={setFormData} language={language} />
        </div>
<div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">
            {language === "fr" ? "Harmonique dominante" : "Dominant harmonic"}
          </label>
          <select
            value={formData.dominant_harmonic_order}
            onChange={(e) =>
              setFormData({
                ...formData,
                dominant_harmonic_order: Number(e.target.value),
              })
            }
            className="h-12 w-full rounded-2xl border border-slate-200 px-4 font-semibold"
          >
            <option value={3}>3rd</option>
            <option value={5}>5th</option>
            <option value={7}>7th</option>
            <option value={11}>11th</option>
            <option value={13}>13th</option>
          </select>
        </div>

        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">
            {language === "fr" ? "Surdimensionnement neutre" : "Neutral oversizing"}
          </label>
          <ValidatedNumberInput label={language === "fr" ? "Surdimensionnement neutre" : "Neutral oversizing"} unit="%" value={formData.neutral_oversizing_percent} min={0} max={200} step={1} field="neutral_oversizing_percent" formData={formData} setFormData={setFormData} language={language} />
        </div>

        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">
            {language === "fr" ? "Filtrage harmonique" : "Harmonic filtering"}
          </label>
          <select
            value={formData.harmonic_filter}
            onChange={(e) =>
              setFormData({ ...formData, harmonic_filter: e.target.value })
            }
            className="h-12 w-full rounded-2xl border border-slate-200 px-4 font-semibold"
          >
            <option value="none">{language === "fr" ? "Aucun" : "None"}</option>
            <option value="passive">{language === "fr" ? "Filtre passif" : "Passive filter"}</option>
            <option value="active">{language === "fr" ? "Filtre actif" : "Active filter"}</option>
          </select>
        </div>
      </div>

      <div className={`mt-8 rounded-3xl p-6 ${
        nonLinear
          ? "border border-orange-200 bg-orange-50"
          : "border border-emerald-200 bg-emerald-50"
      }`}>
        <h3 className={`text-xl font-black ${
          nonLinear ? "text-orange-900" : "text-emerald-900"
        }`}>
          {nonLinear
            ? language === "fr"
              ? "Attention : charge non linéaire / harmonique significative"
              : "Warning: non-linear load / significant harmonic content"
            : language === "fr"
              ? "Niveau harmonique acceptable"
              : "Acceptable harmonic level"}
        </h3>

        <p className={`mt-3 text-sm leading-6 ${
          nonLinear ? "text-orange-700" : "text-emerald-700"
        }`}>
          {nonLinear
            ? language === "fr"
              ? "Prévoir vérification du neutre, déclassement thermique, échauffement transformateur et qualité énergie."
              : "Check neutral sizing, thermal derating, transformer heating and power quality."
            : language === "fr"
              ? "Aucun déclassement harmonique majeur n’est identifié à ce stade."
              : "No major harmonic derating is identified at this stage."}
        </p>
      </div>
    </div>
  )
}
