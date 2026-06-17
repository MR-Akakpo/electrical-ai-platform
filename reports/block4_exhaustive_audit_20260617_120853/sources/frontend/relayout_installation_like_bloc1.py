from pathlib import Path
import shutil
import re

p = Path("components/engineering/cable-sizing/installation-section.tsx")
if not p.exists():
    raise SystemExit("installation-section.tsx introuvable")

backup = Path("components/engineering/cable-sizing/installation-section.backup_before_relayout_like_bloc1.tsx")
shutil.copyfile(p, backup)

old = p.read_text(encoding="utf-8", errors="ignore")
m = re.search(r"export function\s+([A-Za-z0-9_]+)", old)
name = m.group(1) if m else "InstallationSection"

content = f'''"use client"

import {{ ValidatedNumberInput }} from "@/components/engineering/cable-sizing/validated-number-input"

export function {name}({{ formData, setFormData, language }}: any) {{
  const updateField = (field: string, value: any) => {{
    setFormData({{ ...formData, [field]: value }})
  }}

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-8">
        <div className="mb-4 text-sm font-black uppercase tracking-[0.18em] text-orange-600">
          IEC INSTALLATION ENGINEERING
        </div>

        <h2 className="text-3xl font-black text-slate-950">
          {{language === "fr" ? "Conditions d'installation" : "Installation conditions"}}
        </h2>

        <p className="mt-4 max-w-4xl text-sm leading-6 text-slate-600">
          {{language === "fr"
            ? "Paramètres IEC influençant directement les facteurs de correction, l’ampacité Iz, la chute de tension et les contraintes thermiques."
            : "IEC parameters directly affecting correction factors, ampacity Iz, voltage drop and thermal constraints."}}
        </p>
      </div>

      <div className="space-y-8">
        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-orange-600">
              {{language === "fr" ? "Pose et constitution du câble" : "Cable installation and construction"}}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {{language === "fr" ? "Mode de pose" : "Installation method"}}
              </label>
              <select value={{formData.installation_method}} onChange={{(e) => updateField("installation_method", e.target.value)}} className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-orange-500">
                <option value="perforated_tray">Chemin de câble perforé</option>
                <option value="cable_tray">Chemin de câble</option>
                <option value="ladder_tray">Échelle à câble</option>
                <option value="conduit">Conduit / fourreau</option>
                <option value="wall">Fixé au mur</option>
                <option value="direct_buried">Enterré direct</option>
                <option value="underground_duct">Fourreau enterré</option>
              </select>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {{language === "fr" ? "Matériau conducteur" : "Conductor material"}}
              </label>
              <select value={{formData.conductor_material}} onChange={{(e) => updateField("conductor_material", e.target.value)}} className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-orange-500">
                <option value="copper">Cuivre</option>
                <option value="aluminum">Aluminium</option>
              </select>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {{language === "fr" ? "Isolation" : "Insulation"}}
              </label>
              <select value={{formData.insulation_type}} onChange={{(e) => updateField("insulation_type", e.target.value)}} className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-orange-500">
                <option value="xlpe">XLPE</option>
                <option value="pvc">PVC</option>
                <option value="epr">EPR</option>
                <option value="hepr">HEPR</option>
                <option value="mineral">Isolation minérale</option>
              </select>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">
                {{language === "fr" ? "Température ambiante" : "Ambient temperature"}}
              </label>
              <ValidatedNumberInput label="Température" unit="°C" value={{formData.ambient_temperature_c}} min={{-40}} max={{90}} step={{1}} field="ambient_temperature_c" formData={{formData}} setFormData={{setFormData}} language={{language}} />
            </div>
          </div>
        </section>

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-orange-600">
              {{language === "fr" ? "Contraintes de dimensionnement" : "Sizing constraints"}}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Circuits groupés</label>
              <ValidatedNumberInput label="Circuits groupés" unit="circuits" value={{formData.grouped_circuits}} min={{1}} max={{50}} step={{1}} field="grouped_circuits" formData={{formData}} setFormData={{setFormData}} language={{language}} />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Longueur câble</label>
              <ValidatedNumberInput label="Longueur câble" unit="m" value={{formData.cable_length_m}} min={{0}} max={{100000}} step={{0.1}} field="cable_length_m" formData={{formData}} setFormData={{setFormData}} language={{language}} />
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Marge future</label>
              <ValidatedNumberInput label="Marge future" unit="%" value={{formData.future_margin_percent}} min={{0}} max={{100}} step={{1}} field="future_margin_percent" formData={{formData}} setFormData={{setFormData}} language={{language}} />
            </div>
          </div>
        </section>

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-orange-600">
              {{language === "fr" ? "Informations complémentaires" : "Additional information"}}
            </div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Régime de neutre</label>
              <select value={{formData.earthing_system}} onChange={{(e) => updateField("earthing_system", e.target.value)}} className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-orange-500">
                <option value="not_specified">Non précisé</option>
                <option value="TN-S">TN-S</option>
                <option value="TN-C">TN-C</option>
                <option value="TN-C-S">TN-C-S</option>
                <option value="TT">TT</option>
                <option value="IT">IT</option>
                <option value="dc">DC</option>
              </select>
              <p className="text-xs text-slate-500">Facultatif : utilisé pour recommandations et rapports.</p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Environnement</label>
              <select value={{formData.environment}} onChange={{(e) => updateField("environment", e.target.value)}} className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-orange-500">
                <option value="not_specified">Non précisé</option>
                <option value="industrial">Industriel</option>
                <option value="commercial">Tertiaire</option>
                <option value="data_center">Data center</option>
                <option value="hospital">Hôpital</option>
                <option value="oil_gas">Oil & Gas</option>
                <option value="marine">Marine</option>
                <option value="mining">Mines</option>
              </select>
              <p className="text-xs text-slate-500">Facultatif : contexte projet pour documentation et recommandations.</p>
            </div>
          </div>
        </section>
      </div>
    </div>
  )
}}
'''

p.write_text(content, encoding="utf-8")
print("INSTALLATION_BLOCK_RELAYOUT_LIKE_BLOC1_OK")
print("Backup:", backup)
