from pathlib import Path
import shutil

p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
backup = Path("components/engineering/cable-sizing/load-equipment-section.backup_before_force_remove_old_notes.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old_notes = [
'''            <p className="text-xs text-slate-500">
              Facultatif – utile pour choix protection, démarrage moteur et recommandations.
            </p>''',
'''            <p className="text-xs text-slate-500">
              Utilisé directement pour Kn Schneider / surcharge du neutre.
            </p>''',
'''            <p className="text-xs text-slate-500">
              Facultatif – utile pour choix protection, démarrage moteur et recommandations.
            </p>
''',
'''            <p className="text-xs text-slate-500">
              Utilisé directement pour Kn Schneider / surcharge du neutre.
            </p>
''',
]

for note in old_notes:
    s = s.replace(note, "")

p.write_text(s, encoding="utf-8")

print("OLD_DUPLICATE_NOTES_FORCE_REMOVED_OK")
print("Backup:", backup)
