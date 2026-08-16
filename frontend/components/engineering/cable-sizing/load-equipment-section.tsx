"use client"

import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"
import type { CableSizingFormData, Language, SetCableSizingFormData } from "@/types/cable-sizing-ui"

type Props = {
  formData: CableSizingFormData
  setFormData: SetCableSizingFormData
  language: Language
}

export function LoadEquipmentSection({ formData, setFormData, language }: Props) {
  const updateField = <K extends keyof CableSizingFormData>(
    field: K,
    value: CableSizingFormData[K],
  ) => {
    setFormData({
      ...formData,
      [field]: value,
    })
  }

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="mb-5">
        <div className="mb-2 text-xs font-black uppercase tracking-[0.18em] text-violet-600">
          LOAD ENGINEERING
        </div>

        <h2 className="text-2xl font-black tracking-tight text-slate-950">
          {language === "fr" ? "Charges et équipements" : "Loads and equipment"}
        </h2>

        <p className="mt-2 max-w-4xl text-sm leading-6 text-slate-600">
          {language === "fr"
            ? "Données métier de l’équipement alimenté. Ces informations servent aux recommandations, au choix des protections, à l’exploitation et à la documentation du projet."
            : "Engineering data of the supplied equipment. These inputs are used for recommendations, protection selection, operation and project documentation."}
        </p>
      </div>

      <div className="space-y-5">
        {/* ÉQUIPEMENT */}
        <div>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-violet-600">
              {language === "fr" ? "Équipement" : "Equipment"}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Type d’équipement" : "Equipment type"}
              </label>

              <select
                value={formData.equipment_type}
                onChange={(e) => updateField("equipment_type", e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
              >
                <option value="">{language === "fr" ? "Sélectionner" : "Select"}</option>
                <option value="electric_motor">Moteur électrique</option>
                <option value="pump">Pompe</option>
                <option value="fire_pump">Pompe incendie</option>
                <option value="fan_blower">Ventilateur / Extracteur</option>
                <option value="compressor">Compresseur</option>
                <option value="conveyor">Convoyeur</option>
                <option value="crane_hoist">Pont roulant / Palan</option>
                <option value="variable_speed_drive">Variateur de vitesse</option>
                <option value="soft_starter">Démarreur progressif</option>
                <option value="transformer">Transformateur</option>
                <option value="ups">Onduleur / UPS</option>
                <option value="rectifier_charger">Redresseur / Chargeur batterie</option>
                <option value="battery_bank">Banc batteries</option>
                <option value="lv_switchboard">Tableau électrique BT</option>
                <option value="distribution_board">Tableau divisionnaire</option>
                <option value="busbar_trunking">Canalisation préfabriquée / Busbar</option>
                <option value="generator">Groupe électrogène</option>
                <option value="generator_auxiliaries">Auxiliaires groupe électrogène</option>
                <option value="fuel_system">Système fuel</option>
                <option value="it_rack_load">Rack serveur / Charge IT</option>
                <option value="it_distribution">Distribution IT</option>
                <option value="hvac_unit">HVAC</option>
                <option value="crac_crah">CRAC / CRAH</option>
                <option value="chiller">Chiller / Groupe froid</option>
                <option value="air_handling_unit">CTA / AHU</option>
                <option value="lighting">Éclairage</option>
                <option value="socket_outlets">Prises de courant</option>
                <option value="heater">Résistance chauffante</option>
                <option value="welding_machine">Poste à souder</option>
                <option value="capacitor_bank">Batterie de condensateurs</option>
                <option value="solar_inverter">Onduleur solaire</option>
                <option value="bess">BESS / Stockage énergie</option>
                <option value="automation_plc">Automatisme / PLC</option>
                <option value="instrumentation">Instrumentation</option>
                <option value="security_system">Sûreté / CCTV / Contrôle accès</option>
                <option value="fire_safety_system">Système incendie</option>
                <option value="process_equipment">Équipement process</option>
                <option value="mixed_equipment">Équipement mixte</option>
                <option value="other">Autre équipement</option>
              </select>

              <p className="text-xs text-slate-500">
                {language === "fr"
                  ? "Facultatif : utilisé pour recommandations, rapports et choix métier."
                  : "Optional: used for recommendations, reports and engineering context."}
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Courant d’appel" : "Inrush current"}
              </label>

              <ValidatedNumberInput
                label={language === "fr" ? "Courant d’appel" : "Inrush current"}
                unit="x In"
                value={formData.inrush_current_multiplier}
                min={1}
                max={20}
                step={0.1}
                field="inrush_current_multiplier"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />

              <p className="text-xs text-slate-500">
                {language === "fr"
                  ? "Facultatif : utile pour le démarrage et le choix des protections. Ne dimensionne pas directement Iz."
                  : "Optional: useful for starting analysis and protection selection. Does not directly size Iz."}
              </p>
            </div>
          </div>
        </div>

        {/* CARACTÉRISTIQUES DE CHARGE */}
        <div>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-violet-600">
              {language === "fr" ? "Caractéristiques de charge" : "Load characteristics"}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Nature de charge" : "Load nature"}
              </label>

              <select
                value={formData.load_behavior}
                onChange={(e) => updateField("load_behavior", e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
              >
                <option value="">{language === "fr" ? "Sélectionner" : "Select"}</option>
                <option value="linear">Linéaire</option>
                <option value="non_linear">Non linéaire</option>
                <option value="harmonic_rich">Fortement harmonique</option>
              </select>

              <p className="text-xs text-slate-500">
                {language === "fr"
                  ? "Utilisé comme type de charge pour le dimensionnement. L’analyse harmonique détaillée est traitée dans le bloc Qualité d’énergie."
                  : "Used as load type for sizing. Detailed harmonic analysis is handled in the Power Quality block."}
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Mode de fonctionnement" : "Duty mode"}
              </label>

              <select
                value={formData.duty_mode}
                onChange={(e) => updateField("duty_mode", e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
              >
                <option value="">{language === "fr" ? "Sélectionner" : "Select"}</option>
                <option value="continuous">Continu</option>
                <option value="intermittent">Intermittent</option>
                <option value="cyclic">Cyclique</option>
                <option value="standby">Secours / Standby</option>
              </select>

              <p className="text-xs text-slate-500">
                {language === "fr"
                  ? "Facultatif : décrit le régime d’exploitation de la charge."
                  : "Optional: describes the operating duty of the load."}
              </p>
            </div>
          </div>
        </div>

        {/* EXPLOITATION & ARCHITECTURE */}
        <div>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-violet-600">
              {language === "fr" ? "Exploitation & architecture" : "Operation & architecture"}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Criticité" : "Criticality"}
              </label>

              <select
                value={formData.criticality}
                onChange={(e) => updateField("criticality", e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
              >
                <option value="">{language === "fr" ? "Sélectionner" : "Select"}</option>
                <option value="standard">Standard</option>
                <option value="important">Important</option>
                <option value="critical">Critique</option>
                <option value="life_safety">Sécurité des personnes</option>
              </select>

              <p className="text-xs text-slate-500">
                {language === "fr"
                  ? "Facultatif : utilisé pour les rapports, la priorisation et les recommandations."
                  : "Optional: used for reports, prioritization and recommendations."}
              </p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {language === "fr" ? "Redondance" : "Redundancy"}
              </label>

              <select
                value={formData.redundancy}
                onChange={(e) => updateField("redundancy", e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
              >
                <option value="">{language === "fr" ? "Sélectionner" : "Select"}</option>
                <option value="none">Aucune</option>
                <option value="n_plus_1">N+1</option>
                <option value="2n">2N</option>
                <option value="2n_plus_1">2N+1</option>
              </select>

              <p className="text-xs text-slate-500">
                {language === "fr"
                  ? "Facultatif : donnée d’architecture. N’impacte pas directement la section du câble."
                  : "Optional: architecture data. Does not directly affect cable size."}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
