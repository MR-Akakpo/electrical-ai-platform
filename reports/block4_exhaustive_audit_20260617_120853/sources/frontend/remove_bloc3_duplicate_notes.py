from pathlib import Path
import shutil
import re

p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
backup = Path("components/engineering/cable-sizing/load-equipment-section.backup_before_remove_duplicate_notes.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# Supprime les paragraphes dupliqués identiques
patterns = [
    r'(<p className="text-xs text-slate-500">\s*\{language === "fr"\s*\?\s*"Facultatif : utile pour démarrage et protection\. Ne dimensionne pas directement Iz\."\s*:\s*"Optional: useful for starting and protection\. Does not directly size Iz\."\}\s*</p>\s*){2,}',
    r'(<p className="text-xs text-slate-500">\s*\{language === "fr"\s*\?\s*"Calcul direct : utilisé pour Kn Schneider, neutre chargé et déclassement harmonique\."\s*:\s*"Direct calculation: used for Schneider Kn, loaded neutral and harmonic derating\."\}\s*</p>\s*){2,}',
    r'(<p className="text-xs text-slate-500">\s*Facultatif – utile pour choix protection, démarrage moteur et recommandations\.\s*</p>\s*){2,}',
    r'(<p className="text-xs text-slate-500">\s*Utilisé directement pour Kn Schneider / surcharge du neutre\.\s*</p>\s*){2,}',
]

for pat in patterns:
    s = re.sub(pat, lambda m: m.group(1), s, flags=re.MULTILINE)

# Supprime anciennes notes simples si une note bilingue existe déjà
s = s.replace(
'''            <p className="text-xs text-slate-500">
              Facultatif – utile pour choix protection, démarrage moteur et recommandations.
            </p>
            <p className="text-xs text-slate-500">
              {language === "fr"
                ? "Facultatif : utile pour démarrage et protection. Ne dimensionne pas directement Iz."
                : "Optional: useful for starting and protection. Does not directly size Iz."}
            </p>''',
'''            <p className="text-xs text-slate-500">
              {language === "fr"
                ? "Facultatif : utile pour démarrage et protection. Ne dimensionne pas directement Iz."
                : "Optional: useful for starting and protection. Does not directly size Iz."}
            </p>'''
)

s = s.replace(
'''            <p className="text-xs text-slate-500">
              Utilisé directement pour Kn Schneider / surcharge du neutre.
            </p>
            <p className="text-xs text-slate-500">
              {language === "fr"
                ? "Calcul direct : utilisé pour Kn Schneider, neutre chargé et déclassement harmonique."
                : "Direct calculation: used for Schneider Kn, loaded neutral and harmonic derating."}
            </p>''',
'''            <p className="text-xs text-slate-500">
              {language === "fr"
                ? "Calcul direct : utilisé pour Kn Schneider, neutre chargé et déclassement harmonique."
                : "Direct calculation: used for Schneider Kn, loaded neutral and harmonic derating."}
            </p>'''
)

p.write_text(s, encoding="utf-8")

print("BLOC3_DUPLICATE_NOTES_REMOVED_OK")
print("Backup:", backup)
