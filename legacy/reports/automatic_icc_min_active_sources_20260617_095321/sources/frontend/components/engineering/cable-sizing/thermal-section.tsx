"use client"

import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"

type Props = {
  formData: any
  setFormData: (data: any) => void
  language: string
}

export function ThermalSection({
  formData,
  setFormData,
  language,
}: Props) {
  const temp = Number(formData.ambient_temperature_c || 30)
  const grouped = Number(formData.grouped_circuits || 1)

  const tempWarning = temp > 40
  const groupingWarning = grouped > 3

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-8">
        <p className="text-sm font-bold uppercase tracking-wide text-amber-600">
          IEC THERMAL ENGINEERING
        </p>

        <h2 className="mt-3 text-3xl font-black text-slate-950">
          {language === "fr" ? "Validation thermique" : "Thermal Validation"}
        </h2>

        <p className="mt-3 max-w-3xl text-slate-600">
          {language === "fr"
            ? "Contraintes thermiques IEC : température, groupement, tenue court-circuit et capacité admissible."
            : "IEC thermal constraints: temperature, grouping, short-circuit withstand and ampacity."}
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">
            {language === "fr" ? "Température ambiante" : "Ambient temperature"}
          </label>
          <ValidatedNumberInput label={language === "fr" ? "Température ambiante" : "Ambient temperature"} unit="°C" value={formData.ambient_temperature_c} min={-40} max={90} step={1} field="ambient_temperature_c" formData={formData} setFormData={setFormData} language={language} />
        </div>

        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">
            {language === "fr" ? "Circuits groupés" : "Grouped circuits"}
          </label>
          <ValidatedNumberInput label={language === "fr" ? "Circuits groupés" : "Grouped circuits"} unit="circuits" value={formData.grouped_circuits} min={1} max={50} step={1} field="grouped_circuits" formData={formData} setFormData={setFormData} language={language} />
        </div>

        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">
            {language === "fr" ? "Défaut thermique" : "Thermal fault"}
          </label>
          <ValidatedNumberInput label={language === "fr" ? "Défaut thermique" : "Thermal fault"} unit="kA" value={formData.fault_current_ka} min={0} max={200} step={0.1} field="fault_current_ka" formData={formData} setFormData={setFormData} language={language} />
        </div>

        <div className="space-y-2">
          <label className="text-sm font-bold text-slate-700">
            {language === "fr" ? "Durée défaut" : "Fault duration"}
          </label>
          <ValidatedNumberInput label={language === "fr" ? "Durée défaut" : "Fault duration"} unit="s" value={formData.fault_duration_s} min={0.01} max={10} step={0.01} field="fault_duration_s" formData={formData} setFormData={setFormData} language={language} />
        </div>
      </div>

      <div className="mt-8 grid gap-5 md:grid-cols-3">
        <div className={`rounded-3xl p-6 ${
          tempWarning ? "bg-orange-50 border border-orange-200" : "bg-emerald-50 border border-emerald-200"
        }`}>
          <p className="text-sm font-bold uppercase text-slate-500">
            {language === "fr" ? "Température" : "Temperature"}
          </p>
          <h3 className="mt-3 text-3xl font-black">
            {temp} °C
          </h3>
          <p className="mt-3 text-sm text-slate-600">
            {tempWarning
              ? language === "fr" ? "Correction thermique requise." : "Thermal correction required."
              : language === "fr" ? "Condition thermique acceptable." : "Acceptable thermal condition."}
          </p>
        </div>

        <div className={`rounded-3xl p-6 ${
          groupingWarning ? "bg-orange-50 border border-orange-200" : "bg-emerald-50 border border-emerald-200"
        }`}>
          <p className="text-sm font-bold uppercase text-slate-500">
            {language === "fr" ? "Groupement" : "Grouping"}
          </p>
          <h3 className="mt-3 text-3xl font-black">
            {grouped}
          </h3>
          <p className="mt-3 text-sm text-slate-600">
            {groupingWarning
              ? language === "fr" ? "Déclassement de groupement à vérifier." : "Grouping derating must be checked."
              : language === "fr" ? "Groupement acceptable." : "Acceptable grouping."}
          </p>
        </div>

        <div className="rounded-3xl border border-blue-200 bg-blue-50 p-6">
          <p className="text-sm font-bold uppercase text-blue-700">
            IEC
          </p>
          <h3 className="mt-3 text-3xl font-black text-blue-950">
            60364-5-52
          </h3>
          <p className="mt-3 text-sm text-blue-700">
            {language === "fr"
              ? "Référence indicative pour capacité et pose BT."
              : "Reference for LV ampacity and installation methods."}
          </p>
        </div>
      </div>
    </div>
  )
}

