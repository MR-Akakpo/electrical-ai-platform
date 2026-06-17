from pathlib import Path
import shutil

p = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
backup = Path("components/engineering/forms/premium-cable-sizing-form.backup_before_fix_bloc3_load_type_mapping.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old = 'load_type: formData.equipment_type || "standard",'
new = 'load_type: formData.load_behavior || "standard",'

if old not in s:
    raise SystemExit("LOAD_TYPE_MAPPING_PATTERN_NOT_FOUND")

s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")

print("BLOC3_LOAD_TYPE_MAPPING_FIXED_OK")
print("Backup:", backup)
