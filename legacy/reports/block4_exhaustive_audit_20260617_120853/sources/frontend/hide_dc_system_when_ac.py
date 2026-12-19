from pathlib import Path
import shutil

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
backup = Path("components/engineering/cable-sizing/electrical-input-section.backup_before_hide_dc_system_when_ac.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# 1) Quand on change AC/DC, synchroniser system_type
old_current = '''onChange={(e) =>
              setFormData({
                ...formData,
                current_type: e.target.value,
              })
            }'''

new_current = '''onChange={(e) => {
              const nextCurrentType = e.target.value
              setFormData({
                ...formData,
                current_type: nextCurrentType,
                system_type: nextCurrentType === "DC" ? "dc" : (formData.system_type === "dc" ? "three_phase" : formData.system_type),
              })
            }}'''

s = s.replace(old_current, new_current)

# 2) Masquer totalement l'option DC si le type courant est AC
old_dc_option = '''            <option value="dc">
              DC
            </option>'''

new_dc_option = '''            {isDC && (
              <option value="dc">
                DC
              </option>
            )}'''

s = s.replace(old_dc_option, new_dc_option)

p.write_text(s, encoding="utf-8")
print("DC_SYSTEM_OPTION_HIDDEN_WHEN_AC_OK")
print("Backup:", backup)
