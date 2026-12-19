from pathlib import Path
import re
import shutil

p = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
backup = Path("components/engineering/forms/premium-cable-sizing-form.backup_before_ac_dc_system_sync.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# Ajoute une synchronisation automatique après le useState formData si absente
if "syncAcDcSystemType" not in s:
    marker = "const [results, setResults]"
    insert = r'''
  function syncAcDcSystemType(nextCurrentType: string, currentSystemType: string) {
    const ct = String(nextCurrentType || "").toUpperCase()

    if (ct === "DC") return "dc"
    if (currentSystemType === "dc") return "three_phase"

    return currentSystemType || "three_phase"
  }

'''
    s = s.replace(marker, insert + "  " + marker, 1)

# Corrige tous les setFormData simples sur current_type pour forcer system_type
s = re.sub(
    r'setFormData\(\{\s*\.\.\.formData,\s*current_type:\s*([^}]+?)\s*\}\)',
    r'setFormData({ ...formData, current_type: \1, system_type: syncAcDcSystemType(\1, formData.system_type) })',
    s
)

# Corrige tous les setFormData simples sur system_type pour empêcher dc si AC
s = re.sub(
    r'setFormData\(\{\s*\.\.\.formData,\s*system_type:\s*([^}]+?)\s*\}\)',
    r'setFormData({ ...formData, system_type: String(formData.current_type).toUpperCase() === "AC" && \1 === "dc" ? "three_phase" : \1 })',
    s
)

# Si les options system_type sont déclarées en dur, désactive visuellement DC quand current_type=AC
s = s.replace(
    'value="dc"',
    'value="dc" disabled={String(formData.current_type).toUpperCase() === "AC"}'
)

p.write_text(s, encoding="utf-8")
print("AC_DC_SYSTEM_TYPE_SYNC_OK")
print("Backup:", backup)
