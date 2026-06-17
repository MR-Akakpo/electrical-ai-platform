from pathlib import Path
import shutil

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_buried_aliases.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old = '''        "buried_conduit",
        "underground_conduit",'''

new = '''        "buried_conduit",
        "underground_conduit",
        "in_conduits",
        "in_conduit",
        "conduit",
        "conduits",
        "duct",
        "ducts",
        "fourreau",
        "fourreaux",'''

if old not in s:
    raise SystemExit("BURIED_METHODS_MARKER_NOT_FOUND")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")

print("PREMIUM_ENGINE_BURIED_ALIASES_OK")
print("Backup:", backup)
