from pathlib import Path
import shutil

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
backup = Path("components/engineering/cable-sizing/electrical-input-section.backup_before_bloc1_relayout.tsx")
shutil.copyfile(p, backup)

content = r'''"use client"

import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"

export function ElectricalInputSection({ formData, setFormData, language }: any) {
  const updateField = (field: string, value: any) => {
    setFormData({ ...formData, [field]: value })
  }

  const isAC = formData.current_type === "AC"
  const isDC = formData.current_type === "DC"

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-8">
        <div className="mb-4 text-sm font-black uppercase tracking-[0.18em] text-blue-600">
          ELECTRICAL ENGINEERING
        </div>

        <h2 className="text-3xl font-black text-slate-950">
          {language === "fr" ? "Paramètres électriques" : "Electrical parameters"}
        </h2>

        <p className="mt-4 max-w-4xl text-sm leading-6 text-slate-600">
          {language === "fr"
            ? "Définition des grandeurs électriques de base utilisées pour calculer le courant d’emploi Ib, la puissance apparente et les contraintes de dimensionnement."
            : "Definition of the base electrical quantities used to calculate design current Ib, apparent power and sizing constraints."}
        </p>
      </div>

      <div className="space-y-8">
        {/* SOURCE ET RÉSEAU */}
        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-blue-600">
              {language === "fr" ? "Source et réseau" : "Source and network"}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Type de courant" : "Current type"}
              </label>
              <select
                value={formData.current_type}
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    current_type: e.target.value,
                    system_type: e.target.value === "DC" ? "dc" : (formData.system_type === "dc" ? "three_phase" : formData.system_type),
                    voltage_v: e.target.value === "DC" ? 48 : formData.voltage_v,
                  })
                }
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
              >
                <option value="AC">AC</option>
                <option value="DC">DC</option>
              </select>
            </div>

            {isAC && (
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">
                  {language === "fr" ? "Système" : "System"}
                </label>
                <select
                  value={formData.system_type}
                  onChange={(e) => updateField("system_type", e.target.value)}
                  className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
                >
                  <option value="three_phase">{language === "fr" ? "Triphasé" : "Three-phase"}</option>
                  <option value="single_phase">{language === "fr" ? "Monophasé" : "Single-phase"}</option>
                </select>
              </div>
            )}

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Tension" : "Voltage"}
              </label>
              <ValidatedNumberInput
                label={language === "fr" ? "Tension" : "Voltage"}
                unit="V"
                value={formData.voltage_v}
                min={1}
                max={500000}
                step={1}
                field="voltage_v"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
            </div>
          </div>
        </section>

        {/* MODE D’ENTRÉE */}
        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-blue-600">
              {language === "fr" ? "Grandeur saisie" : "Input quantity"}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Mode d'entrée" : "Input mode"}
              </label>
              <select
                value={formData.input_mode}
                onChange={(e) => updateField("input_mode", e.target.value)}
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
              >
                <option value="kw">{language === "fr" ? "Puissance active absorbée (kW)" : "Absorbed active power (kW)"}</option>
                <option value="useful_kw">{language === "fr" ? "Puissance utile moteur (kW)" : "Useful motor power (kW)"}</option>
                <option value="kva">{language === "fr" ? "Puissance apparente (kVA)" : "Apparent power (kVA)"}</option>
                <option value="current_a">{language === "fr" ? "Courant connu (A)" : "Known current (A)"}</option>
              </select>
            </div>

            {(formData.input_mode === "kw" || formData.input_mode === "useful_kw") && (
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">
                  {formData.input_mode === "useful_kw"
                    ? language === "fr" ? "Puissance utile" : "Useful power"
                    : language === "fr" ? "Puissance active absorbée" : "Absorbed active power"}
                </label>
                <ValidatedNumberInput
                  label="Power"
                  unit="kW"
                  value={formData.power_kw}
                  min={0}
                  max={100000}
                  step={0.1}
                  field="power_kw"
                  formData={formData}
                  setFormData={setFormData}
                  language={language}
                />
              </div>
            )}

            {formData.input_mode === "kva" && (
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">
                  {language === "fr" ? "Puissance apparente" : "Apparent power"}
                </label>
                <ValidatedNumberInput
                  label="S"
                  unit="kVA"
                  value={formData.power_kva}
                  min={0}
                  max={100000}
                  step={0.1}
                  field="power_kva"
                  formData={formData}
                  setFormData={setFormData}
                  language={language}
                />
              </div>
            )}

            {formData.input_mode === "current_a" && (
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">
                  {language === "fr" ? "Courant connu" : "Known current"}
                </label>
                <ValidatedNumberInput
                  label="I"
                  unit="A"
                  value={formData.current_a}
                  min={0}
                  max={100000}
                  step={0.1}
                  field="current_a"
                  formData={formData}
                  setFormData={setFormData}
                  language={language}
                />
              </div>
            )}
          </div>
        </section>

        {/* PARAMÈTRES DE CONVERSION */}
        {isAC && formData.input_mode !== "current_a" && (
          <section>
            <div className="mb-4 flex items-center gap-3">
              <div className="text-xs font-black uppercase tracking-[0.22em] text-blue-600">
                {language === "fr" ? "Conversion de puissance" : "Power conversion"}
              </div>
              <div className="h-px flex-1 bg-slate-200" />
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">
                  {language === "fr" ? "Facteur de puissance" : "Power factor"}
                </label>
                <ValidatedNumberInput
                  label="cosφ"
                  value={formData.power_factor}
                  min={0.1}
                  max={1}
                  step={0.01}
                  field="power_factor"
                  formData={formData}
                  setFormData={setFormData}
                  language={language}
                />
              </div>

              {formData.input_mode === "useful_kw" && (
                <div className="space-y-2">
                  <label className="text-sm font-bold text-slate-700">
                    {language === "fr" ? "Rendement de la charge" : "Load efficiency"}
                  </label>
                  <ValidatedNumberInput
                    label="η"
                    value={formData.efficiency}
                    min={0.1}
                    max={1}
                    step={0.01}
                    field="efficiency"
                    formData={formData}
                    setFormData={setFormData}
                    language={language}
                  />
                  <p className="text-xs text-slate-500">
                    {language === "fr"
                      ? "Utilisé uniquement pour convertir Pu utile en Puissance absorbée."
                      : "Only used to convert useful power into absorbed power."}
                  </p>
                </div>
              )}
            </div>
          </section>
        )}
      </div>
    </div>
  )
}
'''

p.write_text(content, encoding="utf-8")

print("BLOC1_ELECTRICAL_INPUT_RELAYOUT_OK")
print("Backup:", backup)
