from pathlib import Path
import shutil
import re

p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
backup = Path("components/engineering/cable-sizing/load-equipment-section.backup_before_clean_engineering_equipment_list.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

clean_options = '''
              <option value="electric_motor">Moteur électrique</option>
              <option value="pump">Pompe</option>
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
'''

select_pattern = r'<select[\s\S]*?value=\{formData\.equipment_type\}[\s\S]*?</select>'

new_select = f'''<select
              value={{formData.equipment_type}}
              onChange={{(e) =>
                setFormData({{
                  ...formData,
                  equipment_type: e.target.value,
                }})
              }}
              className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
            >
{clean_options}            </select>'''

s2 = re.sub(select_pattern, new_select, s, count=1)

if s2 == s:
    raise SystemExit("EQUIPMENT_SELECT_NOT_FOUND")

p.write_text(s2, encoding="utf-8")

print("CLEAN_ENGINEERING_EQUIPMENT_LIST_OK")
print("Backup:", backup)
