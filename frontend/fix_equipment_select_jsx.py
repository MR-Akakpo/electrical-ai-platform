from pathlib import Path
import shutil
import re

p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
backup = Path("components/engineering/cable-sizing/load-equipment-section.backup_before_fix_equipment_select_jsx.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

options = '''
              <option value="motor_lv">Moteur BT</option>
              <option value="motor_mv">Moteur MT</option>
              <option value="pump">Pompe</option>
              <option value="fire_pump">Pompe incendie</option>
              <option value="fan">Ventilateur</option>
              <option value="compressor">Compresseur</option>
              <option value="conveyor">Convoyeur</option>
              <option value="crane_hoist">Pont roulant / Palan</option>
              <option value="vfd">Variateur de vitesse / VFD</option>
              <option value="soft_starter">Démarreur progressif</option>
              <option value="transformer">Transformateur</option>
              <option value="ups_input">UPS entrée</option>
              <option value="ups_output">UPS sortie</option>
              <option value="rectifier">Redresseur</option>
              <option value="inverter">Onduleur</option>
              <option value="battery_charger">Chargeur batterie</option>
              <option value="battery_bank">Banc batteries</option>
              <option value="server_rack">Rack serveur</option>
              <option value="it_load">Charge IT</option>
              <option value="pdu">PDU / Distribution IT</option>
              <option value="hvac">HVAC</option>
              <option value="crac_crah">CRAC / CRAH</option>
              <option value="chiller">Groupe froid / Chiller</option>
              <option value="ahu">CTA / AHU</option>
              <option value="lighting">Éclairage</option>
              <option value="led_lighting">Éclairage LED</option>
              <option value="socket_outlets">Prises de courant</option>
              <option value="switchboard">Tableau électrique</option>
              <option value="distribution_board">Tableau divisionnaire</option>
              <option value="busbar">Jeu de barres / Busbar</option>
              <option value="generator_aux">Auxiliaires groupe électrogène</option>
              <option value="fuel_system">Système fuel</option>
              <option value="security_system">Sûreté / CCTV / Contrôle accès</option>
              <option value="bms_scada">BMS / SCADA</option>
              <option value="process_load">Charge process</option>
              <option value="welding_machine">Poste à souder</option>
              <option value="heater">Résistance chauffante</option>
              <option value="capacitor_bank">Batterie de condensateurs</option>
              <option value="ev_charger">Chargeur véhicule électrique</option>
              <option value="solar_inverter">Onduleur solaire</option>
              <option value="bess">BESS / Stockage énergie</option>
              <option value="mixed_load">Charge mixte</option>
              <option value="other">Autre</option>
'''

# Reconstruire proprement le select equipment_type entier
pattern = r'<select\s+value=\{formData\.equipment_type\}[\s\S]*?</select>'

replacement = f'''<select
              value={{formData.equipment_type}}
              onChange={{(e) =>
                setFormData({{
                  ...formData,
                  equipment_type: e.target.value,
                }})
              }}
              className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-blue-500"
            >
{options}            </select>'''

s2 = re.sub(pattern, replacement, s, count=1)

if s2 == s:
    raise SystemExit("EQUIPMENT_SELECT_REBUILD_FAILED")

p.write_text(s2, encoding="utf-8")

print("EQUIPMENT_SELECT_JSX_FIXED_OK")
print("Backup:", backup)
