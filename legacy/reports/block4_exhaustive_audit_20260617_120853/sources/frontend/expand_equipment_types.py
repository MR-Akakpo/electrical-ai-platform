from pathlib import Path
import shutil
import re

p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
backup = Path("components/engineering/cable-sizing/load-equipment-section.backup_before_expand_equipment_types.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

new_options = '''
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
              <option value="fire_detection">Détection incendie</option>
              <option value="fire_suppression">Extinction incendie</option>
              <option value="security_system">Sûreté / CCTV / Contrôle accès</option>
              <option value="bms_scada">BMS / SCADA</option>
              <option value="plc_control">Automatisme / PLC</option>
              <option value="instrumentation">Instrumentation</option>
              <option value="process_load">Charge process</option>
              <option value="welding_machine">Poste à souder</option>
              <option value="heater">Résistance chauffante</option>
              <option value="capacitor_bank">Batterie de condensateurs</option>
              <option value="ev_charger">Chargeur véhicule électrique</option>
              <option value="solar_inverter">Onduleur solaire</option>
              <option value="bess">BESS / Stockage énergie</option>
              <option value="mixed_load">Charge mixte</option>
              <option value="other">Autre</option>'''

pattern = r'(<select[\s\S]*?value=\{formData\.equipment_type\}[\s\S]*?>)([\s\S]*?)(</select>)'

def repl(m):
    return m.group(1) + new_options + "\n            " + m.group(3)

s2 = re.sub(pattern, repl, s, count=1)

if s2 == s:
    raise SystemExit("EQUIPMENT_SELECT_NOT_FOUND")

p.write_text(s2, encoding="utf-8")

print("EQUIPMENT_TYPES_EXPANDED_OK")
print("Backup:", backup)
