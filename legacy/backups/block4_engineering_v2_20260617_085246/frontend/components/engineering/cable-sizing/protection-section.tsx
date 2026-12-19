"use client"

import { useState } from "react"
import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"

export function ProtectionSection({ formData, setFormData, language, results }: any) {
  const [showCurve, setShowCurve] = useState(false)
  const [showInrush, setShowInrush] = useState(false)

  const selectedCable = results?.selected_cable ?? results?.optimized_cable?.selected ?? null
  const protection = selectedCable?.protection ?? null
  const engineering = results?.protection_engineering ?? protection?.protection_engineering ?? null
  const selection = engineering?.selection ?? null
  const curveAnalysis = engineering?.curve_analysis ?? null
  const overload = engineering?.overload_check ?? null
  const breaking = engineering?.breaking_capacity_check ?? null
  const device = engineering?.selected_device ?? protection ?? null

  const equipmentType = String(formData.equipment_type || formData.load_behavior || "standard")
  const isMotor = /motor|moteur|pump|pompe|fan|compress/i.test(equipmentType)

  const updateField = (field: string, value: any) => {
    setFormData({ ...formData, [field]: value })
  }

  const statusLabels: Record<string, string> = {
    COMPLIANT_WITH_MANUFACTURER_CONFIRMATION: "Conforme sous confirmation constructeur",
    MANUFACTURER_DATA_REQUIRED: "Données constructeur requises",
    INSUFFICIENT_DATA: "Données techniques insuffisantes",
    NON_COMPLIANT: "Non conforme",
  }

  const statusClass: Record<string, string> = {
    COMPLIANT_WITH_MANUFACTURER_CONFIRMATION: "border-emerald-200 bg-emerald-50 text-emerald-900",
    MANUFACTURER_DATA_REQUIRED: "border-amber-200 bg-amber-50 text-amber-900",
    INSUFFICIENT_DATA: "border-blue-200 bg-blue-50 text-blue-900",
    NON_COMPLIANT: "border-red-200 bg-red-50 text-red-900",
  }

  const boolLabel = (value: any) => {
    if (value === true) return "OK"
    if (value === false) return "NON"
    return "À confirmer"
  }

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-8">
        <div className="mb-4 text-sm font-black uppercase tracking-[0.18em] text-red-600">
          PROTECTION ENGINEERING
        </div>
        <h2 className="text-3xl font-black text-slate-950">
          {language === "fr" ? "Sélection automatique de la protection" : "Automatic protection selection"}
        </h2>
        <p className="mt-4 max-w-5xl text-sm leading-6 text-slate-600">
          Le backend sélectionne l&apos;appareil, le calibre, le référentiel et la courbe à partir des données physiques.
          Aucune courbe ni aucun calibre ne sont choisis manuellement dans ce bloc.
        </p>
      </div>

      <div className="space-y-8">
        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">Données physiques de protection</div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Icc maximal au point d&apos;installation</label>
              <ValidatedNumberInput
                label="Icc max"
                unit="kA"
                value={formData.fault_current_ka}
                min={0.001}
                max={200}
                step={0.1}
                field="fault_current_ka"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
              <p className="text-xs leading-5 text-slate-500">
                Utilisé pour le pouvoir de coupure et la contrainte thermique du câble.
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Icc minimal en bout de circuit</label>
              <ValidatedNumberInput
                label="Icc min"
                unit="kA"
                value={formData.fault_current_min_ka ?? ""}
                min={0.001}
                max={200}
                step={0.1}
                field="fault_current_min_ka"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
              <p className="text-xs leading-5 text-slate-500">
                Utilisé exclusivement pour prouver le déclenchement magnétique garanti.
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Durée de défaut de calcul</label>
              <ValidatedNumberInput
                label="t"
                unit="s"
                value={formData.fault_duration_s}
                min={0.001}
                max={10}
                step={0.001}
                field="fault_duration_s"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
              <p className="text-xs leading-5 text-slate-500">
                Valeur explicite conservée pour le calcul adiabatique. Aucun temps de coupure générique ne la remplace.
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Courant d&apos;appel Ipeak / In</label>
              <ValidatedNumberInput
                label="Ipeak / In"
                unit="x In"
                value={formData.inrush_current_multiplier ?? ""}
                min={1}
                max={100}
                step={0.1}
                field="inrush_current_multiplier"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Durée du courant d&apos;appel</label>
              <ValidatedNumberInput
                label="Durée appel"
                unit="ms"
                value={formData.inrush_duration_ms ?? ""}
                min={0.001}
                max={60000}
                step={0.1}
                field="inrush_duration_ms"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Type de charge transmis par le Bloc 3</label>
              <div className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm font-black text-slate-900">
                {equipmentType}
              </div>
              <p className="text-xs leading-5 text-slate-500">
                Le type de charge pilote automatiquement le référentiel et l&apos;ordre des courbes candidates.
              </p>
            </div>
          </div>

          {isMotor && (
            <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">Mode de démarrage moteur</label>
                <select
                  value={formData.motor_starting_method || ""}
                  onChange={(event) => updateField("motor_starting_method", event.target.value || null)}
                  className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold outline-none focus:border-red-500"
                >
                  <option value="">À renseigner</option>
                  <option value="direct_on_line">Démarrage direct</option>
                  <option value="star_delta">Étoile-triangle</option>
                  <option value="soft_starter">Démarreur progressif</option>
                  <option value="vfd">Variateur de fréquence</option>
                  <option value="autotransformer">Autotransformateur</option>
                </select>
              </div>

              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">Protection thermique externe</label>
                <select
                  value={
                    formData.external_overload_protection === true
                      ? "yes"
                      : formData.external_overload_protection === false
                        ? "no"
                        : ""
                  }
                  onChange={(event) =>
                    updateField(
                      "external_overload_protection",
                      event.target.value === "" ? null : event.target.value === "yes",
                    )
                  }
                  className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold outline-none focus:border-red-500"
                >
                  <option value="">À confirmer</option>
                  <option value="yes">Oui — relais thermique séparé</option>
                  <option value="no">Non</option>
                </select>
                <p className="text-xs leading-5 text-slate-500">
                  Une courbe MA n&apos;est admissible que si cette protection externe est explicitement confirmée.
                </p>
              </div>
            </div>
          )}
        </section>

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">Résultat autoritatif du backend</div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          {!engineering ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-5 text-sm leading-6 text-slate-600">
              Lance le dimensionnement pour obtenir la protection. Aucune courbe n&apos;est présélectionnée dans le frontend.
            </div>
          ) : (
            <div className="space-y-5">
              <div className={`rounded-2xl border p-5 ${statusClass[engineering.overall_status] || "border-slate-200 bg-slate-50 text-slate-900"}`}>
                <div className="text-xs font-black uppercase tracking-wide">Statut du Bloc 4</div>
                <div className="mt-2 text-xl font-black">
                  {statusLabels[engineering.overall_status] || engineering.overall_status}
                </div>
                {engineering.missing_data?.length > 0 && (
                  <div className="mt-2 text-sm">Données manquantes : {engineering.missing_data.join(", ")}</div>
                )}
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Appareil automatique</div>
                  <div className="mt-2 text-lg font-black text-slate-950">
                    {device?.protection_type || "—"} {device?.rated_current_a ? `— ${device.rated_current_a} A` : ""}
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                    Pouvoir de coupure : {device?.breaking_capacity_ka ?? "à confirmer"} kA
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Référentiel produit</div>
                  <div className="mt-2 text-lg font-black text-slate-950">{selection?.standard || "—"}</div>
                  <div className="mt-1 text-xs leading-5 text-slate-600">
                    {selection?.product_family_reference || "Référence exacte constructeur requise"}
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Courbe retenue</div>
                  <div className="mt-2 text-3xl font-black text-red-600">{selection?.curve || "—"}</div>
                  {selection?.curve_image && (
                    <button
                      type="button"
                      onClick={() => setShowCurve(true)}
                      className="mt-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs font-black text-red-700 hover:bg-red-100"
                    >
                      Ouvrir la courbe retenue
                    </button>
                  )}
                </div>

                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Déclenchement magnétique</div>
                  <div className="mt-2 text-lg font-black text-slate-950">
                    {!curveAnalysis
                      ? "Non démontré"
                      : curveAnalysis.magnetic_guaranteed
                        ? "Garanti"
                        : curveAnalysis.magnetic_possible
                          ? "Zone de tolérance"
                          : "Non garanti"}
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                    Icc min / In : {curveAnalysis?.fault_current_multiple_in ?? "—"}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
                <div className="rounded-2xl border border-slate-200 p-4 text-sm leading-6 text-slate-700">
                  <strong>Surcharge</strong><br />
                  Ib ≤ In ≤ Iz : {boolLabel(overload?.ib_le_in_le_iz)}<br />
                  I2 ≤ 1,45 Iz : {boolLabel(overload?.i2_le_1_45_iz)}
                </div>
                <div className="rounded-2xl border border-slate-200 p-4 text-sm leading-6 text-slate-700">
                  <strong>Pouvoir de coupure</strong><br />
                  {breaking?.designation || "Icn/Icu"} disponible : {breaking?.available_ka ?? "—"} kA<br />
                  Icc max requis : {breaking?.required_ka ?? engineering?.fault_currents?.fault_current_max_ka ?? "—"} kA<br />
                  Statut : {boolLabel(breaking?.compliant)}
                </div>
                <div className="rounded-2xl border border-slate-200 p-4 text-sm leading-6 text-slate-700">
                  <strong>Durée thermique</strong><br />
                  Durée de calcul : {engineering?.fault_duration?.design_fault_duration_s ?? "—"} s<br />
                  Temps constructeur : non inventé<br />
                  I²t requis au-delà de 20 In : {engineering?.manufacturer_limits?.i2t_required_above_20_in ? "OUI" : "NON"}
                </div>
              </div>

              {engineering.selection_reasons?.length > 0 && (
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 text-slate-700">
                  {engineering.selection_reasons.map((reason: string, index: number) => (
                    <div key={`${index}-${reason}`}>• {reason}</div>
                  ))}
                </div>
              )}

              {selection?.curve && String(formData.current_type || "AC").toUpperCase() === "AC" && (
                <button
                  type="button"
                  onClick={() => setShowInrush(true)}
                  className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50"
                >
                  Voir la référence courant d&apos;appel
                </button>
              )}
            </div>
          )}
        </section>
      </div>

      {showCurve && selection?.curve_image && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4" onClick={() => setShowCurve(false)}>
          <div className="max-h-[92vh] w-full max-w-5xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl" onClick={(event) => event.stopPropagation()}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-black uppercase tracking-[0.2em] text-red-600">{selection.standard}</div>
                <h3 className="mt-2 text-2xl font-black text-slate-950">Courbe {selection.curve} retenue automatiquement</h3>
                <p className="mt-2 text-sm text-slate-600">{selection.curve_application}</p>
              </div>
              <button type="button" onClick={() => setShowCurve(false)} className="rounded-xl border border-slate-200 px-3 py-2 text-sm font-bold">
                Fermer
              </button>
            </div>
            <img src={selection.curve_image} alt={`Courbe ${selection.curve}`} className="mt-6 w-full rounded-2xl border border-slate-200 bg-white object-contain" />
            <div className="mt-5 grid gap-4 md:grid-cols-3">
              <div className="rounded-2xl bg-slate-50 p-4">
                <div className="text-xs font-bold text-slate-500">Seuil magnétique</div>
                <div className="mt-1 font-black">{selection.curve_limits?.min} à {selection.curve_limits?.max} × In</div>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <div className="text-xs font-bold text-slate-500">Température de référence</div>
                <div className="mt-1 font-black">{selection.reference_temperature_c ?? "Selon appareil"} °C</div>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <div className="text-xs font-bold text-slate-500">Source</div>
                <div className="mt-1 font-black">Schneider Electric CA908024E</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {showInrush && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4" onClick={() => setShowInrush(false)}>
          <div className="max-h-[92vh] w-full max-w-5xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl" onClick={(event) => event.stopPropagation()}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-black uppercase tracking-[0.2em] text-red-600">Coordination avec la charge</div>
                <h3 className="mt-2 text-2xl font-black text-slate-950">Courant d&apos;appel Ipeak / In</h3>
              </div>
              <button type="button" onClick={() => setShowInrush(false)} className="rounded-xl border border-slate-200 px-3 py-2 text-sm font-bold">
                Fermer
              </button>
            </div>
            <img src="/engineering/tripping-curves/coordination-inrush-bcd.png" alt="Coordination avec courant d'appel" className="mt-6 w-full rounded-2xl border border-slate-200 object-contain" />
            <p className="mt-4 text-sm leading-6 text-slate-700">
              Cette référence aide à contrôler les déclenchements intempestifs. La décision finale reste liée à la courbe temps-courant exacte de la référence constructeur retenue.
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
