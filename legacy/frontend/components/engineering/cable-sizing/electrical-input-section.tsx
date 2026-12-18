"use client"

import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"
import type { CableSizingFormData, Language, SetCableSizingFormData } from "@/types/cable-sizing-ui"
// H1.10ZZP_V2P_DU_LIMIT_ELECTRICAL_HELPERS START
const H110ZZP_V2P_DU_LIMIT_MIN = 0.5
const H110ZZP_V2P_DU_LIMIT_MAX = 8.0
const H110ZZP_V2P_DU_LIMIT_DEFAULT = 5.0
const H110ZZP_V2P_DU_LIMIT_STEP = 0.1

function h110zzpV2pNormalizeDuLimit(value: unknown): number {
  const parsed = Number(value)
  if (!Number.isFinite(parsed)) return H110ZZP_V2P_DU_LIMIT_DEFAULT
  const clamped = Math.min(H110ZZP_V2P_DU_LIMIT_MAX, Math.max(H110ZZP_V2P_DU_LIMIT_MIN, parsed))
  return Math.round(clamped * 10) / 10
}
// H1.10ZZP_V2P_DU_LIMIT_ELECTRICAL_HELPERS END


type Props = {
  formData: CableSizingFormData
  setFormData: SetCableSizingFormData
  language: Language
}

export function ElectricalInputSection({ formData, setFormData, language }: Props) {
  const updateField = <K extends keyof CableSizingFormData>(
    field: K,
    value: CableSizingFormData[K],
  ) => {
    setFormData({ ...formData, [field]: value })
  }

  const isAC = formData.current_type === "AC"
  const isDC = formData.current_type === "DC"

  const h110wCircuitSystemValue =
    formData.system_type === "single_phase"
      ? "single_phase_neutral"
      : formData.system_type === "three_phase" && formData.neutral_present === false
        ? "three_phase_no_neutral"
        : formData.system_type === "three_phase"
          ? "three_phase_neutral"
          : ""

  const h110wApplyCircuitSystem = (value: string) => {
    if (value === "single_phase_neutral") {
      setFormData((prev) => ({
        ...prev,
        current_type: "AC" as typeof prev.current_type,
        system_type: "single_phase" as typeof prev.system_type,
        neutral_present: true,
      }))
      return
    }
    if (value === "three_phase_no_neutral") {
      setFormData((prev) => ({
        ...prev,
        current_type: "AC" as typeof prev.current_type,
        system_type: "three_phase" as typeof prev.system_type,
        neutral_present: false,
      }))
      return
    }
    if (value === "three_phase_neutral") {
      setFormData((prev) => ({
        ...prev,
        current_type: "AC" as typeof prev.current_type,
        system_type: "three_phase" as typeof prev.system_type,
        neutral_present: true,
      }))
    }
  }


  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="mb-5">
        <div className="mb-2 text-xs font-black uppercase tracking-[0.18em] text-blue-600">
          {language === "fr" ? "PARAM?TRES ?LECTRIQUES" : "ELECTRICAL ENGINEERING"}
        </div>

        <h2 className="text-2xl font-black tracking-tight text-slate-950">
          {language === "fr" ? "Paramètres électriques" : "Electrical parameters"}
        </h2>

        <p className="mt-2 max-w-4xl text-sm leading-6 text-slate-600">
          {language === "fr"
            ? "Définition des grandeurs électriques de base utilisées pour calculer le courant d’emploi Ib, la puissance apparente et les contraintes de dimensionnement."
            : "Definition of the base electrical quantities used to calculate design current Ib, apparent power and sizing constraints."}
        </p>
      </div>

      <div className="space-y-5">
        {/* SOURCE ET RÉSEAU */}
        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-blue-600">
              {language === "fr" ? "Source et réseau" : "Source and network"}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      {/* H1.10ZZP_V2P_DU_LIMIT_ELECTRICAL_FIELD START */}
      <div className="space-y-2">
        <label htmlFor="max_voltage_drop_percent" className="text-sm font-semibold text-slate-800">
          {language === "fr" ? "Limite admissible de chute de tension (%)" : "Allowed voltage drop limit (%)"}
        </label>
        <input
          id="max_voltage_drop_percent"
          name="max_voltage_drop_percent"
          type="number"
          min={H110ZZP_V2P_DU_LIMIT_MIN}
          max={H110ZZP_V2P_DU_LIMIT_MAX}
          step={H110ZZP_V2P_DU_LIMIT_STEP}
          value={String(formData.max_voltage_drop_percent ?? H110ZZP_V2P_DU_LIMIT_DEFAULT)}
          onChange={(event) => {
            const nextValue = event.target.value
            setFormData((previous: CableSizingFormData) => ({
              ...previous,
              max_voltage_drop_percent: nextValue === "" ? ("" as unknown as number) : Number(nextValue),
            }))
          }}
          onBlur={() => {
            setFormData((previous: CableSizingFormData) => ({
              ...previous,
              max_voltage_drop_percent: h110zzpV2pNormalizeDuLimit(previous.max_voltage_drop_percent),
            }))
          }}
          className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-900 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100"
        />
        <p className="text-xs text-slate-500">
          {language === "fr"
            ? "Valeur usuelle : 5,0 %. Plage autorisée : 0,5 % à 8,0 %."
            : "Typical value: 5.0%. Allowed range: 0.5% to 8.0%."}
        </p>
      </div>
      {/* H1.10ZZP_V2P_DU_LIMIT_ELECTRICAL_FIELD END */}
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Type de courant" : "Current type"}
              </label>
              <select
                  value={formData.current_type || ""}
                  onChange={(event) => {
                    const nextCurrentType = event.target.value as typeof formData.current_type
                    setFormData({
                      ...formData,
                      current_type: nextCurrentType,
                      input_mode:
                        nextCurrentType === "DC" && formData.input_mode === "kva"
                          ? "kw"
                          : formData.input_mode,
                    })
                  }}
                  className="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-950 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
                >
                  <option value="">Sélectionner</option>
                  <option value="AC">AC</option>
                  <option value="DC">DC</option>
                </select>
            </div>

            {/* BLOCK4_SYSTEM_AC_DC_DISTINCT_RENDER_V2 */}
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Système" : "System"}
              </label>

              {isDC ? (
                <select
                  key="system-dc"
                  value="dc"
                  disabled
                  aria-disabled="true"
                  className="h-12 w-full cursor-not-allowed rounded-2xl border border-slate-200 bg-slate-100 px-4 text-sm font-semibold text-slate-500 outline-none"
                >
                  <option value="dc">
                    {language === "fr" ? "Courant continu (DC)" : "Direct current (DC)"}
                  </option>
                </select>
              ) : (
                <select
                  key="system-ac"
                  value={h110wCircuitSystemValue}
                  onChange={(event) => h110wApplyCircuitSystem(event.target.value)}
                  className="h-12 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-950 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
                >
                  <option value="">
                    {language === "fr" ? "Sélectionner" : "Select"}
                  </option>
                  <option value="single_phase_neutral">
                    {language === "fr" ? "Monophasé + N" : "Single-phase + N"}
                  </option>
                  <option value="three_phase_neutral">
                    {language === "fr" ? "Triphasé + N" : "Three-phase + N"}
                  </option>
                  <option value="three_phase_no_neutral">
                    {language === "fr" ? "Triphasé sans neutre" : "Three-phase without neutral"}
                  </option>
                </select>
              )}
            </div>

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

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Mode d'entrée" : "Input mode"}
              </label>
              <select
                value={isDC && formData.input_mode === "kva" ? "kw" : formData.input_mode}
                onChange={(e) => updateField("input_mode", e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
              >
                <option value="">{language === "fr" ? "Sélectionner" : "Select"}</option>
                {isDC ? (
                  <>
                    <option value="current_a">{language === "fr" ? "Courant DC connu (A)" : "Known DC current (A)"}</option>
                    <option value="kw">{language === "fr" ? "Puissance DC connue (kW)" : "Known DC power (kW)"}</option>
                    <option value="useful_kw">{language === "fr" ? "Puissance utile + rendement (kW)" : "Useful power + efficiency (kW)"}</option>
                  </>
                ) : (
                  <>
                    <option value="kw">{language === "fr" ? "Puissance active absorbée (kW)" : "Absorbed active power (kW)"}</option>
                    <option value="useful_kw">{language === "fr" ? "Puissance utile charge tournante (kW)" : "Useful motor power (kW)"}</option>
                    <option value="kva">{language === "fr" ? "Puissance apparente (kVA)" : "Apparent power (kVA)"}</option>
                    <option value="current_a">{language === "fr" ? "Courant connu (A)" : "Known current (A)"}</option>
                  </>
                )}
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
                  {language === "fr" ? (isDC ? "Courant DC connu" : "Courant connu") : (isDC ? "Known DC current" : "Known current")}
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
{/* H1.10ZP_V1_HIDE_POWER_FACTOR_FOR_AC_KVA: cosphi hidden/non-applied for AC kVA input mode */}
        {((isAC && formData.input_mode !== "current_a") || (isDC && formData.input_mode === "useful_kw")) && String(formData.input_mode || "").toLowerCase() !== "kva" && (
          <section>
            <div className="mb-4 flex items-center gap-3">
              <div className="text-xs font-black uppercase tracking-[0.22em] text-blue-600">
                {language === "fr" ? "Conversion de puissance" : "Power conversion"}
              </div>
              <div className="h-px flex-1 bg-slate-200" />
            </div>

            <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
              {isAC && (
<div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">
                  {language === "fr" ? "Facteur de puissance" : "Power factor"}
                </label>
                <ValidatedNumberInput
                  label="cosφ"
                  unit=""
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
)}

              {formData.input_mode === "useful_kw" && (
                <div className="space-y-2">
                  <label className="text-sm font-bold text-slate-700">
                    {language === "fr" ? "Rendement de la charge" : "Load efficiency"}
                  </label>
                  <ValidatedNumberInput
                    label="η"
                    unit=""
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
