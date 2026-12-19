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
  const application = engineering?.application_profile ?? null
  const context = engineering?.engineering_context ?? null
  const assessments = engineering?.functional_assessments ?? {}
  const coverage = engineering?.coverage_summary ?? null
  const settings = engineering?.adjustable_trip_constraints ?? selection?.setting_constraints ?? null

  const equipmentType = String(
    formData.equipment_type || formData.load_type || formData.load_behavior || "standard",
  )
  const currentType = String(formData.current_type || "AC").toUpperCase()
  const earthingSystem = String(formData.earthing_system || "not_specified").toUpperCase()
  const isMotor = /motor|moteur|pump|pompe|fan|ventil|compress|fire_pump/i.test(equipmentType)
  const isDC = currentType === "DC"
  const isTT = earthingSystem.startsWith("TT")

  const updateField = (field: string, value: any) => {
    setFormData({ ...formData, [field]: value })
  }

  const statusLabels: Record<string, string> = {
    COMPLIANT_WITH_MANUFACTURER_CONFIRMATION: "Conforme sous confirmation constructeur",
    MANUFACTURER_DATA_REQUIRED: "Données constructeur requises",
    ENGINEERING_REVIEW_REQUIRED: "Revue d’ingénierie requise",
    INSUFFICIENT_DATA: "Données techniques insuffisantes",
    NON_COMPLIANT: "Non conforme",
  }

  const statusClass: Record<string, string> = {
    COMPLIANT_WITH_MANUFACTURER_CONFIRMATION: "border-emerald-200 bg-emerald-50 text-emerald-900",
    MANUFACTURER_DATA_REQUIRED: "border-amber-200 bg-amber-50 text-amber-900",
    ENGINEERING_REVIEW_REQUIRED: "border-violet-200 bg-violet-50 text-violet-900",
    INSUFFICIENT_DATA: "border-blue-200 bg-blue-50 text-blue-900",
    NON_COMPLIANT: "border-red-200 bg-red-50 text-red-900",
  }

  const boolLabel = (value: any) => {
    if (value === true) return "OK"
    if (value === false) return "NON"
    return "À confirmer"
  }

  const humanStatus = (value: any) => {
    const code = String(value || "NON ÉVALUÉ")
    const labels: Record<string, string> = {
      VERIFIED: "Vérifié",
      NOT_APPLICABLE: "Non applicable",
      NOT_ASSESSED: "Non évalué",
      REFERENCE_FAULT_PROOF_AVAILABLE: "Preuve de coupure disponible",
      ENGINEERING_REVIEW_REQUIRED: "Revue d’ingénierie requise",
      INSUFFICIENT_DATA: "Données insuffisantes",
      MANUFACTURER_DATA_REQUIRED: "Données constructeur requises",
      MANUFACTURER_TABLE_REQUIRED: "Table constructeur requise",
      MANUFACTURER_TABLE_AND_TCC_REQUIRED: "Tables et courbes constructeur requises",
      RCD_REQUIRED_OR_EQUIVALENT_FAULT_PROTECTION: "Protection différentielle requise",
      INSULATION_MONITORING_AND_SECOND_FAULT_STUDY_REQUIRED:
        "Surveillance d’isolement et étude du second défaut requises",
      DC_GROUND_FAULT_STUDY_REQUIRED: "Étude du défaut à la terre DC requise",
      DEDICATED_DC_EARTH_FAULT_PROTECTION_REQUIRED: "Protection de terre DC dédiée requise",
      APPLICATION_GUIDANCE_ONLY: "Orientation selon l’application",
      HIGH_TRIPLEN_HARMONIC_REVIEW_REQUIRED: "Étude renforcée du neutre requise",
      HARMONIC_NEUTRAL_REVIEW_REQUIRED: "Étude harmonique du neutre requise",
      NO_SPECIAL_NEUTRAL_ALERT_FROM_THDI: "Alerte neutre non détectée",
      NO_NEUTRAL_DECLARED: "Neutre déclaré absent",
      SOURCE_ENVELOPE_REQUIRED: "Enveloppe de défaut de la source requise",
      MULTIPLE_SOURCE_CONTRIBUTION_STUDY_REQUIRED: "Étude des contributions multiples requise",
      STANDARD_SOURCE_MODEL: "Modèle de source standard",
      DC_APPLICATION_DATA_AVAILABLE: "Données DC disponibles",
      MANUFACTURER_COORDINATION_TABLE_REQUIRED: "Table de coordination moteur requise",
      PRELIMINARY_CONSTRAINTS_ONLY: "Contraintes préliminaires uniquement",
    }
    return labels[code] || code.replaceAll("_", " ")
  }

  const missingLabel = (items: any) => {
    if (!Array.isArray(items) || items.length === 0) return null
    return items.join(", ")
  }

  const AssessmentCard = ({ title, assessment }: { title: string; assessment: any }) => (
    <div className="rounded-2xl border border-slate-200 bg-white p-4">
      <div className="text-xs font-black uppercase tracking-wide text-slate-500">{title}</div>
      <div className="mt-2 font-black text-slate-950">{humanStatus(assessment?.status)}</div>
      {assessment?.strategy && (
        <p className="mt-2 text-xs leading-5 text-slate-600">{assessment.strategy}</p>
      )}
      {assessment?.recommended_waveform_class && (
        <p className="mt-2 text-xs leading-5 text-slate-600">
          Classe recommandée : {humanStatus(assessment.recommended_waveform_class)}
        </p>
      )}
      {assessment?.missing_data?.length > 0 && (
        <p className="mt-2 text-xs leading-5 text-amber-700">
          À compléter : {missingLabel(assessment.missing_data)}
        </p>
      )}
    </div>
  )

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-8">
        <div className="mb-4 text-sm font-black uppercase tracking-[0.18em] text-red-600">
          PROTECTION ENGINEERING
        </div>
        <h2 className="text-3xl font-black text-slate-950">
          {language === "fr" ? "Sélection et coordination automatiques" : "Automatic protection and coordination"}
        </h2>
        <p className="mt-4 max-w-5xl text-sm leading-6 text-slate-600">
          Le moteur d’ingénierie détermine l’architecture, le calibre, le référentiel, la courbe et les contrôles applicables à partir des données du circuit. Les réglages ou références qui exigent une table constructeur restent explicitement à confirmer.
        </p>
      </div>

      <div className="space-y-8">
        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">
              Données physiques de protection
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Icc maximal au point d’installation</label>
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
                Pouvoir de coupure, contrainte thermique et énergie traversante.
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
                Une valeur calculable à partir du câble est réutilisée automatiquement lorsqu’elle est applicable.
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
                Durée conservée pour la tenue adiabatique; elle n’est jamais remplacée par une estimation générique.
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Courant d’appel Ipeak / In</label>
              <ValidatedNumberInput
                label="Ipeak / In"
                unit="x In"
                value={formData.inrush_current_multiplier ?? ""}
                min={1}
                max={200}
                step={0.1}
                field="inrush_current_multiplier"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Durée du courant d’appel</label>
              <ValidatedNumberInput
                label="Durée appel"
                unit="ms"
                value={formData.inrush_duration_ms ?? ""}
                min={0.001}
                max={600000}
                step={0.1}
                field="inrush_duration_ms"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Nature de la source</label>
              <select
                value={formData.source_type || "transformer"}
                onChange={(event) => updateField("source_type", event.target.value)}
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold outline-none focus:border-red-500"
              >
                <option value="transformer">Transformateur / réseau</option>
                <option value="generator">Groupe électrogène</option>
                <option value="ups">Onduleur / convertisseur</option>
                <option value="multiple_sources">Sources multiples en parallèle</option>
              </select>
            </div>
          </div>
        </section>

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">
              Contexte connecté aux autres blocs
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-2 gap-3 text-sm md:grid-cols-3 xl:grid-cols-6">
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold text-slate-500">Charge</div>
              <div className="mt-1 font-black">{equipmentType}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold text-slate-500">Réseau</div>
              <div className="mt-1 font-black">{currentType} · {formData.system_type}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold text-slate-500">Tension / fréquence</div>
              <div className="mt-1 font-black">{formData.voltage_v} V · {formData.frequency_hz} Hz</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold text-slate-500">Schéma de terre</div>
              <div className="mt-1 font-black">{formData.earthing_system || "—"}</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold text-slate-500">THDi</div>
              <div className="mt-1 font-black">{formData.thdi_percent ?? "—"} %</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold text-slate-500">Criticité / service</div>
              <div className="mt-1 font-black">{formData.criticality} · {formData.duty_mode}</div>
            </div>
          </div>
        </section>

        {isMotor && (
          <section>
            <div className="mb-4 flex items-center gap-3">
              <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">
                Coordination du départ moteur
              </div>
              <div className="h-px flex-1 bg-slate-200" />
            </div>
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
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
                  La coordination de type 1 ou 2 exige les références exactes du dispositif de court-circuit, du contacteur et du relais thermique.
                </p>
              </div>
            </div>
          </section>
        )}

        {isDC && (
          <section>
            <div className="mb-4 flex items-center gap-3">
              <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">
                Application courant continu
              </div>
              <div className="h-px flex-1 bg-slate-200" />
            </div>
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">Constante de temps présumée</label>
                <ValidatedNumberInput
                  label="L/R"
                  unit="ms"
                  value={formData.dc_time_constant_ms ?? ""}
                  min={0.01}
                  max={1000}
                  step={0.1}
                  field="dc_time_constant_ms"
                  formData={formData}
                  setFormData={setFormData}
                  language={language}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">Pôles en série</label>
                <ValidatedNumberInput
                  label="Pôles"
                  unit=""
                  value={formData.dc_poles_in_series ?? ""}
                  min={1}
                  max={12}
                  step={1}
                  field="dc_poles_in_series"
                  formData={formData}
                  setFormData={setFormData}
                  language={language}
                />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-bold text-slate-700">Mise à la terre du réseau DC</label>
                <select
                  value={formData.dc_grounding || "not_specified"}
                  onChange={(event) => updateField("dc_grounding", event.target.value)}
                  className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold outline-none focus:border-red-500"
                >
                  <option value="not_specified">À préciser</option>
                  <option value="floating">Flottant / isolé</option>
                  <option value="positive_grounded">Pôle positif relié à la terre</option>
                  <option value="negative_grounded">Pôle négatif relié à la terre</option>
                  <option value="midpoint_grounded">Point milieu relié à la terre</option>
                </select>
              </div>
            </div>
          </section>
        )}

        {isTT && (
          <section>
            <div className="mb-4 flex items-center gap-3">
              <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">
                Protection contre les défauts en schéma TT
              </div>
              <div className="h-px flex-1 bg-slate-200" />
            </div>
            <div className="max-w-md space-y-2">
              <label className="text-sm font-bold text-slate-700">Résistance de la prise de terre RA</label>
              <ValidatedNumberInput
                label="RA"
                unit="Ω"
                value={formData.earth_electrode_resistance_ohm ?? ""}
                min={0.01}
                max={10000}
                step={0.1}
                field="earth_electrode_resistance_ohm"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
            </div>
          </section>
        )}

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">
              Données de coordination et de validation finale
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Référence exacte de l’appareil aval</label>
              <input
                type="text"
                value={formData.manufacturer_product_reference || ""}
                onChange={(event) => updateField("manufacturer_product_reference", event.target.value)}
                placeholder="Ex. référence constructeur complète"
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-red-500"
              />
              <label className="flex items-center gap-3 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={formData.trip_unit_settings_complete === true}
                  onChange={(event) => updateField("trip_unit_settings_complete", event.target.checked)}
                />
                Courbe ou réglages complets disponibles
              </label>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Référence de la protection amont</label>
              <input
                type="text"
                value={formData.upstream_protection_reference || ""}
                onChange={(event) => updateField("upstream_protection_reference", event.target.value)}
                placeholder="Pour étude de sélectivité et filiation"
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-red-500"
              />
              <label className="flex items-center gap-3 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={formData.upstream_protection_settings_complete === true}
                  onChange={(event) => updateField("upstream_protection_settings_complete", event.target.checked)}
                />
                Courbe ou réglages amont complets disponibles
              </label>
            </div>
          </div>
          <p className="mt-3 text-xs leading-5 text-slate-500">
            La sélectivité, la filiation et la coordination énergétique ne sont jamais déclarées conformes sans les tableaux ou courbes exacts des appareils concernés.
          </p>
        </section>

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">
              Synthèse de protection calculée
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          {!engineering ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-5 text-sm leading-6 text-slate-600">
              Lance le dimensionnement pour obtenir la synthèse. Aucune courbe ni aucun réglage ne sont imposés manuellement.
            </div>
          ) : (
            <div className="space-y-5">
              <div className={`rounded-2xl border p-5 ${statusClass[engineering.overall_status] || "border-slate-200 bg-slate-50 text-slate-900"}`}>
                <div className="text-xs font-black uppercase tracking-wide">Statut du Bloc 4</div>
                <div className="mt-2 text-xl font-black">
                  {statusLabels[engineering.overall_status] || engineering.overall_status}
                </div>
                <div className="mt-2 text-sm">
                  Application reconnue : <b>{application?.label || application?.code || equipmentType}</b>
                </div>
                {engineering.missing_data?.length > 0 && (
                  <div className="mt-2 text-sm">Données restant à compléter : {engineering.missing_data.join(", ")}</div>
                )}
              </div>

              {coverage && (
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="text-xs font-black uppercase tracking-wide text-slate-500">Couverture de l’étude</div>
                      <div className="mt-1 text-2xl font-black text-slate-950">
                        {coverage.covered_count}/{coverage.total_count} fonctions directement vérifiées
                      </div>
                    </div>
                    <div className="rounded-2xl bg-white px-4 py-3 text-2xl font-black text-red-600 shadow-sm">
                      {coverage.coverage_percent ?? 0}%
                    </div>
                  </div>
                  {coverage.pending_functions?.length > 0 && (
                    <p className="mt-3 text-sm text-slate-600">
                      Fonctions nécessitant encore une étude ou des données exactes : {coverage.pending_functions.join(", ")}
                    </p>
                  )}
                </div>
              )}

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Appareil présélectionné</div>
                  <div className="mt-2 text-lg font-black text-slate-950">
                    {device?.protection_type || "—"} {device?.rated_current_a ? `— ${device.rated_current_a} A` : ""}
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                    Pouvoir de coupure : {device?.breaking_capacity_ka ?? "à confirmer"} kA
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Référentiel</div>
                  <div className="mt-2 text-lg font-black text-slate-950">{selection?.standard || "Selon architecture"}</div>
                  <div className="mt-1 text-xs leading-5 text-slate-600">
                    {selection?.product_family_reference || "Référence exacte constructeur requise pour la validation finale"}
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Courbe ou réglage</div>
                  <div className="mt-2 text-3xl font-black text-red-600">{selection?.curve || (settings ? "LSIG" : "—")}</div>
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
                  <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Coupure sur Icc minimal</div>
                  <div className="mt-2 text-lg font-black text-slate-950">
                    {!curveAnalysis
                      ? settings
                        ? "Contraintes calculées"
                        : "Non démontrée"
                      : curveAnalysis.magnetic_guaranteed
                        ? "Garantie sur le profil de référence"
                        : curveAnalysis.magnetic_possible
                          ? "Zone de tolérance"
                          : "Non garantie"}
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                    Icc min : {engineering?.fault_currents?.fault_current_min_ka ?? "—"} kA · source : {engineering?.fault_currents?.fault_current_min_source ?? "—"}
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
                  <strong>Durée thermique et énergie</strong><br />
                  Durée de calcul : {engineering?.fault_duration?.design_fault_duration_s ?? "—"} s<br />
                  Temps constructeur : non supposé<br />
                  I²t requis au-delà de 20 In : {engineering?.manufacturer_limits?.i2t_required_above_20_in ? "OUI" : "NON"}
                </div>
              </div>

              {settings && (
                <div className="rounded-2xl border border-violet-200 bg-violet-50 p-5 text-sm text-violet-950">
                  <div className="text-xs font-black uppercase tracking-wide">Contraintes de réglage du déclencheur</div>
                  <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                    <div><b>Ir minimal :</b> {settings.long_time_pickup_ir_min_a ?? "—"} A</div>
                    <div><b>Ir maximal :</b> {settings.long_time_pickup_ir_max_a ?? "—"} A</div>
                    <div><b>Isd minimal :</b> {settings.short_time_pickup_min_a ?? "—"} A</div>
                    <div><b>Ii maximal pour preuve :</b> {settings.instantaneous_pickup_max_a_for_fault_proof ?? "—"} A</div>
                  </div>
                  <p className="mt-3 text-xs leading-5">
                    Ces bornes ne constituent pas des réglages finaux. Les temporisations et seuils exacts doivent être coordonnés avec le câble, les protections amont/aval et le déclencheur réel.
                  </p>
                </div>
              )}

              {application?.architectures?.length > 0 && (
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
                  <div className="text-xs font-black uppercase tracking-wide text-slate-500">Architectures compatibles à étudier</div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {application.architectures.map((item: string) => (
                      <span key={item} className="rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700">
                        {humanStatus(item)}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
                <AssessmentCard title="Défaut à la terre" assessment={assessments?.earth_fault} />
                <AssessmentCard title="Protection différentielle" assessment={assessments?.residual_current} />
                <AssessmentCard title="Neutre et harmoniques" assessment={assessments?.neutral_harmonics} />
                <AssessmentCard title="Comportement de la source" assessment={assessments?.source_behaviour} />
                <AssessmentCard title="Domaine tension et fréquence" assessment={assessments?.voltage_frequency_scope} />
                <AssessmentCard title="Contexte d’exploitation" assessment={assessments?.service_context} />
                <AssessmentCard title="Application DC" assessment={assessments?.dc_application} />
                <AssessmentCard title="Coordination moteur" assessment={assessments?.motor_coordination} />
              </div>

              {assessments?.selectivity_and_backup && (
                <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-950">
                  <div className="text-xs font-black uppercase tracking-wide">Sélectivité et filiation</div>
                  <div className="mt-2">
                    Sélectivité : {humanStatus(assessments.selectivity_and_backup.selectivity_status)}
                  </div>
                  <div>
                    Filiation / protection d’accompagnement : {humanStatus(assessments.selectivity_and_backup.backup_cascading_status)}
                  </div>
                  <div className="mt-2 text-xs">
                    Aucune sélectivité totale ou partielle n’est affirmée sans les courbes et tableaux exacts des deux appareils.
                  </div>
                </div>
              )}

              {engineering.selection_reasons?.length > 0 && (
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 text-slate-700">
                  {engineering.selection_reasons.map((reason: string, index: number) => (
                    <div key={`${index}-${reason}`}>• {reason}</div>
                  ))}
                </div>
              )}

              {selection?.curve && currentType === "AC" && (
                <button
                  type="button"
                  onClick={() => setShowInrush(true)}
                  className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50"
                >
                  Voir la référence courant d’appel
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
                <div className="text-xs font-bold text-slate-500">Source de la courbe</div>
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
                <h3 className="mt-2 text-2xl font-black text-slate-950">Courant d’appel Ipeak / In</h3>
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
