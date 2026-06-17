"use client"

import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"

type Props = {
  formData: any
  setFormData: (data: any) => void
  language: string
}

export function ProtectionSection({
  formData,
  setFormData,
  language,
}: Props) {

  return (

    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">

      <div className="mb-8">

        <p className="text-sm font-bold uppercase tracking-wide text-red-600">
          PROTECTION ENGINEERING
        </p>

        <h2 className="mt-3 text-3xl font-black text-slate-950">

          {language === "fr"
            ? "Coordination des protections"
            : "Protection Coordination"}

        </h2>

        <p className="mt-3 max-w-3xl text-slate-600">

          {language === "fr"
            ? "Paramètres de protection électrique, tenue thermique et coordination IEC."
            : "Electrical protection, thermal withstand and IEC coordination parameters."}

        </p>

      </div>

      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">

        {/* PROTECTION DEVICE */}

        <div className="space-y-2">

          <label className="text-sm font-bold text-slate-700">

            {language === "fr"
              ? "Type de protection"
              : "Protection Device"}

          </label>

          <select
            value={formData.protection_device}
            onChange={(e) =>
              setFormData({
                ...formData,
                protection_device: e.target.value,
              })
            }
            className="h-12 w-full rounded-2xl border border-slate-200 px-4 font-semibold"
          >

            <option value="mccb">
              MCCB
            </option>

            <option value="acb">
              ACB
            </option>

            <option value="fuse">
              {language === "fr"
                ? "Fusible"
                : "Fuse"}
            </option>

            <option value="mcb">
              MCB
            </option>

            <option value="relay">
              {language === "fr"
                ? "Relais thermique"
                : "Thermal Relay"}
            </option>

            <option value="motor_protection">
              {language === "fr"
                ? "Protection moteur"
                : "Motor Protection"}
            </option>

          </select>

        </div>

        {/* BREAKER CURVE */}

        <div className="space-y-2">

          <label className="text-sm font-bold text-slate-700">

            {language === "fr"
              ? "Courbe de déclenchement"
              : "Breaker Curve"}

          </label>

          <select
            value={formData.breaker_curve}
            onChange={(e) =>
              setFormData({
                ...formData,
                breaker_curve: e.target.value,
              })
            }
            className="h-12 w-full rounded-2xl border border-slate-200 px-4 font-semibold"
          >

            <option value="B">B</option>
            <option value="C">C</option>
            <option value="D">D</option>
            <option value="K">K</option>
            <option value="Z">Z</option>

          </select>

        </div>

        {/* SHORT CIRCUIT CURRENT */}

        <div className="space-y-2">

          <label className="text-sm font-bold text-slate-700">

            {language === "fr"
              ? "Courant de court-circuit"
              : "Short-Circuit Current"}

          </label>

          <ValidatedNumberInput label={language === "fr" ? "Courant de court-circuit" : "Short-circuit current"} unit="kA" value={formData.fault_current_ka} min={0} max={200} step={0.1} field="fault_current_ka" formData={formData} setFormData={setFormData} language={language} />

        </div>

        {/* FAULT DURATION */}

        <div className="space-y-2">

          <label className="text-sm font-bold text-slate-700">

            {language === "fr"
              ? "Durée du défaut"
              : "Fault Duration"}

          </label>

          <ValidatedNumberInput label={language === "fr" ? "Durée du défaut" : "Fault duration"} unit="s" value={formData.fault_duration_s} min={0.01} max={10} step={0.01} field="fault_duration_s" formData={formData} setFormData={setFormData} language={language} />

        </div>

        {/* SELECTIVITY */}

        <div className="space-y-2">

          <label className="text-sm font-bold text-slate-700">

            {language === "fr"
              ? "Sélectivité"
              : "Selectivity"}

          </label>

          <select
            value={formData.selectivity_mode}
            onChange={(e) =>
              setFormData({
                ...formData,
                selectivity_mode: e.target.value,
              })
            }
            className="h-12 w-full rounded-2xl border border-slate-200 px-4 font-semibold"
          >

            <option value="none">
              {language === "fr"
                ? "Non spécifiée"
                : "Not Specified"}
            </option>

            <option value="partial">
              {language === "fr"
                ? "Partielle"
                : "Partial"}
            </option>

            <option value="total">
              {language === "fr"
                ? "Totale"
                : "Total"}
            </option>

          </select>

        </div>

        {/* PROTECTION SENSITIVITY */}

        <div className="space-y-2">

          <label className="text-sm font-bold text-slate-700">

            {language === "fr"
              ? "Sensibilité protection"
              : "Protection Sensitivity"}

          </label>

          <select
            value={formData.protection_sensitivity}
            onChange={(e) =>
              setFormData({
                ...formData,
                protection_sensitivity: e.target.value,
              })
            }
            className="h-12 w-full rounded-2xl border border-slate-200 px-4 font-semibold"
          >

            <option value="standard">
              {language === "fr"
                ? "Standard"
                : "Standard"}
            </option>

            <option value="high">
              {language === "fr"
                ? "Haute sensibilité"
                : "High Sensitivity"}
            </option>

            <option value="critical">
              {language === "fr"
                ? "Charge critique"
                : "Critical Load"}
            </option>

          </select>

        </div>

        {/* LOAD TYPE */}

        <div className="space-y-2">

          <label className="text-sm font-bold text-slate-700">

            {language === "fr"
              ? "Type de charge"
              : "Load Type"}

          </label>

          <select
            value={formData.load_type}
            onChange={(e) =>
              setFormData({
                ...formData,
                load_type: e.target.value,
              })
            }
            className="h-12 w-full rounded-2xl border border-slate-200 px-4 font-semibold"
          >

            <option value="standard">
              {language === "fr"
                ? "Charge standard"
                : "Standard Load"}
            </option>

            <option value="motor">
              {language === "fr"
                ? "Moteur"
                : "Motor"}
            </option>

            <option value="vfd">
              {language === "fr"
                ? "Variateur"
                : "Variable Frequency Drive"}
            </option>

            <option value="ups">
              UPS
            </option>

            <option value="transformer">
              {language === "fr"
                ? "Transformateur"
                : "Transformer"}
            </option>

            <option value="server">
              {language === "fr"
                ? "Serveurs / IT"
                : "Servers / IT"}
            </option>

          </select>

        </div>

        {/* ARC FLASH */}

        <div className="space-y-2">

          <label className="text-sm font-bold text-slate-700">

            ARC FLASH

          </label>

          <select
            value={formData.arc_flash_risk}
            onChange={(e) =>
              setFormData({
                ...formData,
                arc_flash_risk: e.target.value,
              })
            }
            className="h-12 w-full rounded-2xl border border-slate-200 px-4 font-semibold"
          >

            <option value="low">
              {language === "fr"
                ? "Faible"
                : "Low"}
            </option>

            <option value="medium">
              {language === "fr"
                ? "Moyen"
                : "Medium"}
            </option>

            <option value="high">
              {language === "fr"
                ? "Élevé"
                : "High"}
            </option>

          </select>

        </div>

      </div>

    </div>
  )
}

