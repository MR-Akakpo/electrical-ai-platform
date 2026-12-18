"use client"


﻿import { useState } from "react"

import { useLanguage } from "@/context/language-context"
import { Button } from "@/components/ui/button"
import { runPremiumCableSizing } from "@/services/api/premium-cable-sizing"

import {
  notifySuccess,
  notifyError,
} from "@/services/notification-service"

import { ElectricalInputSection } from "@/components/engineering/cable-sizing/electrical-input-section"
import { InstallationSection } from "@/components/engineering/cable-sizing/installation-section"
import { LoadEquipmentSection } from "@/components/engineering/cable-sizing/load-equipment-section"
import { ProtectionSection } from "@/components/engineering/cable-sizing/protection-section"
import { HarmonicSection } from "@/components/engineering/cable-sizing/harmonic-section"
import { ThermalSection } from "@/components/engineering/cable-sizing/thermal-section"
import { ResultSummary } from "@/components/engineering/cable-sizing/result-summary"
import { ChartsSection } from "@/components/engineering/cable-sizing/charts-section"
import { AIInsights } from "@/components/engineering/cable-sizing/ai-insights"
import { ExportModal } from "@/components/engineering/cable-sizing/export-modal"

export function Assumption({ label, value }: { label: string; value: any }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5">
      <p className="text-xs font-black uppercase text-slate-500">{label}</p>
      <p className="mt-2 text-lg font-black text-slate-950">{value ?? "-"}</p>
    </div>
  )
}



function KFactorPreview({ results }: { results: any }) {
  const f = results?.correction_factors || {}
  const kFinal = f.K_final ?? results?.global_correction_factor

  if (!results) {
    return (
      <div className="rounded-3xl border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600">
        Les facteurs K seront calculés automatiquement après lancement du dimensionnement.
      </div>
    )
  }

  return (
    <div className="rounded-3xl border border-blue-200 bg-blue-50 p-5">
      <h3 className="text-sm font-black text-blue-950">Facteurs de correction K calculés</h3>

      <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
        <div><b>Lettre :</b> {f.selection_letter ?? "-"}</div>
        <div><b>K final :</b> {kFinal ?? "-"}</div>
        <div><b>K1 pose :</b> {f.K1 ?? "-"}</div>
        <div><b>K2 groupement :</b> {f.K2 ?? "-"}</div>
        <div><b>K3 température air :</b> {f.K3 ?? "-"}</div>
        <div><b>K4 enterré :</b> {f.K4 ?? "-"}</div>
        <div><b>K5 groupement enterré :</b> {f.K5 ?? "-"}</div>
        <div><b>K6 sol :</b> {f.K6 ?? "-"}</div>
        <div><b>K7 température sol :</b> {f.K7 ?? "-"}</div>
        <div><b>Kn harmoniques :</b> {f.Kn ?? "-"}</div>
        <div><b>Ks parallèles :</b> {f.Ks ?? "-"}</div>
        <div className="col-span-2"><b>Formule :</b> {f.formula ?? "-"}</div>
      </div>
    </div>
  )
}


export function PremiumCableSizingForm() {
  const { language } = useLanguage()

  const [loading, setLoading] = useState(false)
  const [exportOpen, setExportOpen] = useState(false)
  
  function syncAcDcSystemType(nextCurrentType: string, currentSystemType: string) {
    const ct = String(nextCurrentType || "").toUpperCase()

    if (ct === "DC") return "dc"
    if (currentSystemType === "dc") return "three_phase"

    return currentSystemType || "three_phase"
  }

  const [results, setResults] = useState<any>(null)

  const [formData, setFormData] = useState({
    input_mode: "kw",
    power_kw: 250,
    power_kva: 300,
    current_a: 450,
    voltage_v: 400,
    frequency_hz: 50,
    power_factor: 0.9,
    efficiency: 0.96,
    current_type: "AC",
    system_type: "three_phase",

    installation_method: "perforated_tray",
    ambient_temperature_c: 40,
    grouped_circuits: 3,
    cable_length_m: 120,
    future_margin_percent: 20,

    conductor_material: "Cuivre",
    insulation_type: "XLPE",
    earthing_system: "not_specified",
    environment: "not_specified",

    equipment_type: "motor",
    load_behavior: "linear",
    criticality: "standard",
    duty_mode: "continuous",
    inrush_current_multiplier: 6,
    inrush_duration_ms: 1000,
    motor_starting_method: "direct_on_line",
    external_overload_protection: null as boolean | null,
    redundancy: "none",

    source_type: "transformer",
    fault_current_ka: 36,
    fault_current_min_ka: null as number | null,
    fault_duration_s: 0.1,
    arc_flash_risk: "low",

    dc_time_constant_ms: null as number | null,
    dc_poles_in_series: null as number | null,
    dc_grounding: "not_specified",
    earth_electrode_resistance_ohm: null as number | null,

    manufacturer_product_reference: "",
    trip_unit_settings_complete: false,
    upstream_protection_reference: "",
    upstream_protection_settings_complete: false,

    thdi_percent: 5,
    thdv_percent: 3,
    dominant_harmonic_order: 5,
    neutral_present: true as boolean | null,
    neutral_oversizing_percent: 0,
    harmonic_filter: "none",

    max_voltage_drop_percent: 3,
    parallel_cables: 1,
  })

  async function runCalculation() {
    try {
      setLoading(true)

      const payload = {
        input_mode: formData.input_mode,
        power_kw: formData.power_kw,
        power_kva: formData.power_kva,
        current_a: formData.current_a,
        voltage_v: formData.voltage_v,
        frequency_hz: formData.frequency_hz,
        power_factor: formData.power_factor,
        system_type: formData.system_type,
        current_type: formData.current_type,
        conductor_material: formData.conductor_material,
        insulation_type: formData.insulation_type,
        installation_method: formData.installation_method,
        ambient_temperature_c: formData.ambient_temperature_c,
        grouped_circuits: formData.grouped_circuits,
        cable_length_m: formData.cable_length_m,
        max_voltage_drop_percent: formData.max_voltage_drop_percent,
        source_type: formData.source_type,
        fault_current_ka: formData.fault_current_ka,
        fault_current_min_ka:
          formData.fault_current_min_ka == null
            ? null
            : Number(formData.fault_current_min_ka),
        fault_duration_s: formData.fault_duration_s,
        inrush_current_multiplier:
          formData.inrush_current_multiplier == null
            ? null
            : Number(formData.inrush_current_multiplier),
        inrush_duration_ms:
          formData.inrush_duration_ms == null
            ? null
            : Number(formData.inrush_duration_ms),
        motor_starting_method: formData.motor_starting_method || null,
        external_overload_protection: formData.external_overload_protection,
        earthing_system: formData.earthing_system,
        load_type: formData.equipment_type || formData.load_behavior || "standard",
        environment: formData.environment,
        criticality: formData.criticality,
        duty_mode: formData.duty_mode,
        redundancy: formData.redundancy,
        arc_flash_risk: formData.arc_flash_risk,
        thdi_percent: formData.thdi_percent,
        neutral_present: formData.neutral_present,
        neutral_oversizing_percent: formData.neutral_oversizing_percent,
        dc_time_constant_ms:
          formData.dc_time_constant_ms == null ? null : Number(formData.dc_time_constant_ms),
        dc_poles_in_series:
          formData.dc_poles_in_series == null ? null : Number(formData.dc_poles_in_series),
        dc_grounding: formData.dc_grounding,
        earth_electrode_resistance_ohm:
          formData.earth_electrode_resistance_ohm == null
            ? null
            : Number(formData.earth_electrode_resistance_ohm),
        manufacturer_product_reference: formData.manufacturer_product_reference || null,
        trip_unit_settings_complete: formData.trip_unit_settings_complete,
        upstream_protection_reference: formData.upstream_protection_reference || null,
        upstream_protection_settings_complete: formData.upstream_protection_settings_complete,
        future_margin_percent: formData.future_margin_percent,
        efficiency: formData.efficiency,
        parallel_cables: formData.parallel_cables,
      }

      console.log("PAYLOAD_CABLE_SENT", payload)
      const calculationResults = await runPremiumCableSizing(payload)
      console.log("RESULT_CABLE_RECEIVED", calculationResults)
      setResults(calculationResults)

      notifySuccess(
        language === "fr"
          ? "Dimensionnement reel execute avec succes"
          : "Real cable sizing completed successfully"
      )
    } catch (error) {
      console.error(error)

      notifyError(
        language === "fr"
          ? "Erreur de calcul durant le dimensionnement"
          : "Calculation error during cable sizing"
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-8">
<div className="rounded-[32px] border border-slate-200 bg-white p-10 shadow-sm">
        <div className="max-w-5xl">
          <p className="text-sm font-bold uppercase tracking-wide text-blue-600">
            PREMIUM ENGINEERING
          </p>

          <h1 className="mt-4 text-5xl font-black tracking-tight text-slate-950">
            {language === "fr"
              ? "Dimensionnement avance des cables"
              : "Advanced Cable Sizing"}
          </h1>

          <p className="mt-6 text-lg leading-8 text-slate-600">
            {language === "fr"
              ? "Plateforme premium de dimensionnement electrique integrant calcul reel, protections, thermique, harmoniques et validation technique."
              : "Premium electrical engineering platform integrating real calculation, protection, thermal, harmonics and technical validation."}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-4">
        <Button
          onClick={runCalculation}
          disabled={loading}
          className="rounded-2xl px-8 py-6 text-base font-black"
        >
          {loading
            ? language === "fr"
              ? "Analyse engineering..."
              : "Engineering analysis..."
            : language === "fr"
              ? "Lancer le dimensionnement"
              : "Run Cable Sizing"}
        </Button>

        <Button
          variant="outline"
          onClick={() => setExportOpen(true)}
          className="rounded-2xl px-8 py-6 text-base font-black"
        >
          {language === "fr" ? "Exporter rapport" : "Export Report"}
        </Button>
      </div>

      <ElectricalInputSection
        formData={formData}
        setFormData={setFormData}
        language={language}
      />

      <InstallationSection
        formData={formData}
        setFormData={setFormData}
        language={language}
      />

      <LoadEquipmentSection
        formData={formData}
        setFormData={setFormData}
        language={language}
      />

      <ProtectionSection
        formData={formData}
        setFormData={setFormData}
        language={language}
        results={results}
      />

      <HarmonicSection
        formData={formData}
        setFormData={setFormData}
        language={language}
      />

      <ThermalSection
        formData={formData}
        setFormData={setFormData}
        language={language}
      />

      {results && (
        <div className="space-y-8">
          <KFactorPreview results={results} />

          <ResultSummary results={results} />

          <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
            <p className="text-sm font-black uppercase tracking-wide text-blue-600">
              ENGINEERING ASSUMPTIONS
            </p>

            <h2 className="mt-3 text-3xl font-black text-slate-950">
              Hypotheses de calcul
            </h2>

            <div className="mt-8 grid gap-5 md:grid-cols-2 xl:grid-cols-4">
              <Assumption label="Mode de calcul" value={formData.input_mode} />
              <Assumption label="Puissance active" value={`${formData.power_kw} kW`} />
              <Assumption label="Tension" value={`${formData.voltage_v} V`} />
              <Assumption label="Frequence" value={`${formData.frequency_hz} Hz`} />

              <Assumption label="Systeme" value={formData.system_type} />
              <Assumption label="Type courant" value={formData.current_type} />
              <Assumption label="Cos phi" value={formData.power_factor} />
              <Assumption label="Rendement" value={`${formData.efficiency * 100} %`} />

              <Assumption label="Materiau" value={formData.conductor_material} />
              <Assumption label="Isolation" value={formData.insulation_type} />
              <Assumption label="Regime de neutre" value={formData.earthing_system} />
              <Assumption label="Environnement" value={formData.environment} />

              <Assumption label="Methode de pose" value={formData.installation_method} />
              <Assumption label="Temperature" value={`${formData.ambient_temperature_c} Ã‚Â°C`} />
              <Assumption label="Groupement" value={`${formData.grouped_circuits} circuits`} />
              <Assumption label="Longueur" value={`${formData.cable_length_m} m`} />

              <Assumption label="Icc max presume" value={`${formData.fault_current_ka} kA`} />
              <Assumption label="Icc min bout de circuit" value={formData.fault_current_min_ka == null ? "A renseigner" : `${formData.fault_current_min_ka} kA`} />
              <Assumption label="Temps defaut" value={`${formData.fault_duration_s} s`} />
              <Assumption label="THDI" value={`${formData.thdi_percent} %`} />
              <Assumption label="Marge projet" value={`${formData.future_margin_percent} %`} />
            </div>
          </div>
          <ChartsSection results={results} />
          <AIInsights formData={formData} results={results} />
        </div>
      )}

      <ExportModal
        open={exportOpen}
        onClose={() => setExportOpen(false)}
        results={results}
        formData={formData}
      />
    </div>
  )
}






