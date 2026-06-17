"use client"

type Dict = Record<string, unknown>

function obj(v: unknown): Dict {
  return v && typeof v === "object" ? (v as Dict) : {}
}

function arr(v: unknown): unknown[] {
  return Array.isArray(v) ? v : []
}

function show(v: unknown, suffix = "") {
  if (v === undefined || v === null || v === "") return "-"
  return `${v}${suffix}`
}

function labelValue(v: unknown) {
  const value = String(v ?? "-")

  const labels: Record<string, string> = {
    three_phase: "Triphasé",
    single_phase: "Monophasé",
    dc: "Courant continu",
    ac: "Courant alternatif",
    copper: "Cuivre",
    cuivre: "Cuivre",
    aluminum: "Aluminium",
    aluminium: "Aluminium",
    xlpe: "XLPE",
    pvc: "PVC",
    perforated_tray: "Chemin de câble perforé",
    ladder: "Échelle à câbles",
    cable_tray: "Chemin de câble",
    conduit: "Conduit",
    buried: "Enterré",
    industrial: "Industriel",
    standard: "Standard",
  }

  return labels[value.toLowerCase()] || value
}

function statusLabel(v: unknown) {
  const value = String(v ?? "-")
  if (value === "COMPLIANT") return "CONFORME"
  if (value === "NON_COMPLIANT") return "NON CONFORME"
  return value
}

function Card({ title, value, note }: { title: string; value: unknown; note?: string }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <p className="text-xs font-black uppercase tracking-wide text-slate-500">{title}</p>
      <p className="mt-3 text-2xl font-black text-slate-950">{String(value ?? "-")}</p>
      {note && <p className="mt-2 text-sm text-slate-600">{note}</p>}
    </div>
  )
}

function Line({ label, value }: { label: string; value: unknown }) {
  return (
    <div className="flex justify-between gap-4 border-b border-slate-100 py-2 text-sm">
      <span className="font-bold text-slate-500">{label}</span>
      <span className="font-black text-slate-950">{String(value ?? "-")}</span>
    </div>
  )
}

export function ResultSummary({ results }: { results: Dict }) {
  const optimized = obj(results.optimized_cable)
  const comparative = obj(results.comparative_analysis)
  const recommended = obj(comparative.recommended_solution)
  const selectedRaw = obj(results.selected_cable || optimized.selected)
  const selected = Object.keys(recommended).length > 0 ? recommended : selectedRaw
  const protection = obj(selected.protection)
  const icc = obj(results.short_circuit_schneider_a50)
  const breaking = obj(results.breaking_capacity_schneider_check)
  const alternatives = arr(results.compliant_options)
  const references = arr(results.references)
  const input = obj(results.input_summary)
  const factors = obj(results.correction_factors)

  const hasSelected = Object.keys(selected).length > 0
  const hasIcc = Object.keys(icc).length > 0
  const hasBreaking = Object.keys(breaking).length > 0

  const iccAmont = input.fault_current_ka
  const iccAval = icc.icc_aval_ka
  const icu = breaking.breaking_capacity_ka || protection.breaking_capacity_ka

  return (
    <div className="space-y-8">
      <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
        <p className="text-sm font-black uppercase tracking-wide text-blue-600">
          Résultats du dimensionnement câble
        </p>
        <h2 className="mt-3 text-3xl font-black text-slate-950">
          Synthèse technique validée
        </h2>
        <p className="mt-3 text-slate-600">
          Courant d'emploi, section retenue, facteurs de correction, chute de tension,
          tenue thermique au court-circuit et coordination avec la protection.
        </p>
      </div>

      {hasSelected && (
        <>
          <div className="grid gap-5 md:grid-cols-4">
            <Card title="Solution recommandée moteur de calcul" value={selected.solution || selected.solution || selected.solution_label || `${selected.parallel_count || 1} x ${selected.section_mm2} mm²`} />
            <Card title="Ib calculé" value={show(results.current || results.design_current_a, " A")} />
            <Card title="Courant avec marge" value={show(results.required_current_with_margin_a, " A")} />
            <Card title="Iz corrigé total" value={show(selected.iz_total_a || selected.iz_total_a || selected.corrected_ampacity_total_a, " A")} />
          </div>

          <div className="grid gap-5 md:grid-cols-4">
            <Card title="Section par câble" value={show(selected.section_mm2, " mm²")} />
            <Card title="Nombre de parallèles" value={show(selected.parallel_count || "-")} />
            <Card title="Chute de tension" value={show(selected.voltage_drop_percent, " %")} />
            <Card title="Protection proposée" value={protection.protection_type || "-"} />
          </div>
        </>
      )}

      <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="text-xl font-black text-slate-950">Hypothèses de calcul</h3>
        <div className="mt-5 grid gap-x-8 md:grid-cols-2">
          <div>
            <Line label="Mode de calcul" value={labelValue(input.input_mode)} />
            <Line label="Puissance active" value={show(input.power_kw, " kW")} />
            <Line label="Puissance apparente" value={show(input.power_kva || results.apparent_power_kva, " kVA")} />
            <Line label="Tension" value={show(input.voltage_v, " V")} />
            <Line label="Facteur de puissance" value={show(input.power_factor)} />
            <Line label="Système" value={labelValue(input.system_type)} />
          </div>
          <div>
            <Line label="Nature du courant" value={labelValue(input.current_type)} />
            <Line label="Conducteur" value={labelValue(input.conductor_material)} />
            <Line label="Isolation" value={labelValue(input.insulation_type)} />
            <Line label="Mode de pose" value={labelValue(input.installation_method)} />
            <Line label="Température ambiante" value={show(input.ambient_temperature_c, " °C")} />
            <Line label="Longueur câble" value={show(input.cable_length_m, " m")} />
          </div>
        </div>
      </div>

      <div className="rounded-3xl border border-indigo-200 bg-indigo-50 p-6">
        <h3 className="text-xl font-black text-indigo-950">
          Validation Schneider / NF C intégrée
        </h3>

        <div className="mt-5 grid gap-4 md:grid-cols-3">
          <Card
            title="A38-A41 · Sections et facteurs K"
            value={hasSelected ? show(selected.section_mm2, " mm²") : "Non calculé"}
            note={`Facteur global K = ${show(results.global_correction_factor)} · Lettre de sélection ${show(factors.selection_letter)}`}
          />
          <Card
            title="A42-A46 · Chute de tension"
            value={hasSelected ? show(selected.voltage_drop_percent, " %") : "Non calculé"}
            note={`Limite admissible : ${show(input.max_voltage_drop_percent, " %")}`}
          />
          <Card
            title="A48-A51 · Icc et Icu"
            value={hasIcc ? show(icc.icc_aval_ka, " kA") : "Non calculé"}
            note="Icc aval estimé par table Schneider A50 et contrôle du pouvoir de coupure."
          />
        </div>

        <div className="mt-5 grid gap-4 md:grid-cols-3">
          <Card title="Icc amont saisi" value={show(iccAmont, " kA")} />
          <Card title="Icc aval Schneider A50" value={show(iccAval, " kA")} />
          <Card title="Icu protection" value={show(icu, " kA")} />
        </div>

        {(hasIcc || hasBreaking) && (
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            {hasIcc && (
              <div className="rounded-2xl border border-indigo-200 bg-white p-5">
                <p className="text-sm font-bold uppercase text-indigo-600">Détail Icc Schneider A50</p>
                <p className="mt-3 text-3xl font-black text-slate-950">{show(icc.icc_aval_ka, " kA")}</p>
                <div className="mt-4">
                  <Line label="Icc amont retenu" value={show(icc.icc_amont_selected_ka, " kA")} />
                  <Line label="Section retenue" value={show(icc.section_selected, " mm²")} />
                  <Line label="Longueur retenue" value={show(icc.length_selected_m, " m")} />
                  <Line label="Méthode" value={show(icc.method)} />
                </div>
              </div>
            )}

            {hasBreaking && (
              <div className="rounded-2xl border border-indigo-200 bg-white p-5">
                <p className="text-sm font-bold uppercase text-indigo-600">Détail A51 · Icu ≥ Icc</p>
                <p className="mt-3 text-3xl font-black text-slate-950">{statusLabel(breaking.status)}</p>
                <div className="mt-4">
                  <Line label="Icc vérifié" value={show(breaking.icc_ka, " kA")} />
                  <Line label="Icu disjoncteur" value={show(breaking.breaking_capacity_ka, " kA")} />
                  <Line label="Marge" value={show(breaking.margin_ka, " kA")} />
                  <Line label="Temps de coupure retenu" value={show(selected.effective_fault_duration_s, " s")} />
                  <Line label="Contrainte dominante" value={show(selected.dominant_constraint)} />
                </div>
              </div>
            )}
          </div>
        )}

        {Number(iccAval || 0) > 0 && Number(iccAmont || 0) > 0 && Number(iccAval) < Number(iccAmont) * 0.25 && (
          <div className="mt-5 rounded-2xl border border-amber-300 bg-amber-50 p-5 text-amber-900">
            <p className="font-black">Point de vigilance ingénierie</p>
            <p className="mt-2 text-sm">
              L'Icc aval estimé est très inférieur à l'Icc amont saisi. Vérifier que la longueur,
              la section, le type de réseau et le point d'installation correspondent bien à la table Schneider A50 utilisée.
            </p>
          </div>
        )}
      </div>

      {arr(results.engineering_alerts).length > 0 && (
        <div className="rounded-3xl border border-amber-300 bg-amber-50 p-6 text-amber-950">
          <h3 className="text-xl font-black">Alertes techniques</h3>
          <div className="mt-3 space-y-2 text-sm font-semibold">
            {arr(results.engineering_alerts).map((alert, index) => (
              <p key={index}>⚠ {String(alert)}</p>
            ))}
          </div>
        </div>
      )}

      {alternatives.length > 0 && (
        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="text-xl font-black text-slate-950">Alternatives conformes</h3>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            {alternatives.slice(0, 8).map((item, index) => {
              const alt = obj(item)
              return (
                <div key={index} className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <p className="font-black text-slate-900">{String(alt.solution_label || alt.solution || `${alt.parallel_count || 1} x ${alt.section_mm2} mm²`)}</p>
                  <p className="mt-1 text-sm text-slate-600">
                    ΔU {String(alt.voltage_drop_percent ?? "-")} % · Tenue thermique court-circuit câble {String(alt.short_circuit_withstand_ka ?? "-")} kA
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {Object.keys(obj(results.calculation_method_notes)).length > 0 && (
        <div className="rounded-3xl border border-emerald-200 bg-emerald-50 p-6">
          <h3 className="text-xl font-black text-emerald-950">Méthode de calcul appliquée</h3>
          <div className="mt-4 space-y-2 text-sm text-emerald-900">
            {Object.entries(obj(results.calculation_method_notes)).map(([key, value]) => (
              <p key={key}><span className="font-black">{key}</span> : {String(value)}</p>
            ))}
          </div>
        </div>
      )}

      {references.length > 0 && (
        <div className="rounded-3xl border border-blue-200 bg-blue-50 p-6">
          <h3 className="text-xl font-black text-blue-950">Références appliquées</h3>
          <div className="mt-4 flex flex-wrap gap-2">
            {references.map((ref, index) => (
              <span key={index} className="rounded-full bg-white px-4 py-2 text-sm font-black text-blue-700">
                {typeof ref === "string" ? ref : String(obj(ref).code || "-")}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}



