from pathlib import Path
import shutil
import re

# =========================================================
# 1) PATCH MOTEUR PREMIUM : exposer les paramètres enterrés
# =========================================================
p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_expose_buried_params.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# Ajouter paramètres publics sans changer les défauts actuels
s = s.replace(
'''    grouped_circuits=1,
    cable_length_m=10,''',
'''    grouped_circuits=1,
    buried_spacing="touching",
    buried_layers=1,
    soil_nature="normal",
    soil_temperature_c=20,
    cable_length_m=10,''',
1
)

# Remplacer les anciens locals().get par les vrais paramètres exposés
s = s.replace('buried_spacing=locals().get("buried_spacing", "touching")', 'buried_spacing=buried_spacing')
s = s.replace('buried_layers=locals().get("layers", 1)', 'buried_layers=buried_layers')
s = s.replace('soil_nature=locals().get("soil_nature", "normal")', 'soil_nature=soil_nature')
s = s.replace('soil_temperature_c=locals().get("soil_temperature_c", 20)', 'soil_temperature_c=soil_temperature_c')

# Ajouter dans input_summary si absent
if '"buried_spacing": buried_spacing' not in s:
    s = s.replace(
'''            "grouped_circuits": grouped_circuits,
            "cable_length_m": cable_length_m,''',
'''            "grouped_circuits": grouped_circuits,
            "buried_spacing": buried_spacing,
            "buried_layers": buried_layers,
            "soil_nature": soil_nature,
            "soil_temperature_c": soil_temperature_c,
            "cable_length_m": cable_length_m,''',
1
)

p.write_text(s, encoding="utf-8")

print("PREMIUM_ENGINE_BURIED_PARAMS_EXPOSED_OK")
print("Backup:", backup)


# =========================================================
# 2) PATCH SCHEMA API si le fichier existe
# =========================================================
schema = Path("app/schemas/premium_cable_sizing_schema.py")
if schema.exists():
    schema_backup = Path("app/schemas/premium_cable_sizing_schema.backup_before_buried_params.py")
    shutil.copyfile(schema, schema_backup)

    t = schema.read_text(encoding="utf-8", errors="ignore")

    if "buried_spacing" not in t:
        marker = "grouped_circuits:"
        idx = t.find(marker)
        if idx != -1:
            line_end = t.find("\n", idx)
            insert = '''
    buried_spacing: str = Field(default="touching")
    buried_layers: int = Field(default=1, ge=1)
    soil_nature: str = Field(default="normal")
    soil_temperature_c: float = Field(default=20)
'''
            t = t[:line_end+1] + insert + t[line_end+1:]

    schema.write_text(t, encoding="utf-8")
    print("SCHEMA_BURIED_PARAMS_EXPOSED_OK")
    print("Schema backup:", schema_backup)


# =========================================================
# 3) TEST COMPILATION
# =========================================================
import py_compile
py_compile.compile(str(p), doraise=True)
if schema.exists():
    py_compile.compile(str(schema), doraise=True)

print("PY_COMPILE_OK")
