from pathlib import Path
import re

p = Path("components/engineering/cable-sizing/installation-section.tsx")

txt = p.read_text(encoding="utf-8", errors="ignore")

# supprimer définitivement le texte facultatif sous mode de pose
txt = txt.replace(
    "Optionnel – utilisé pour les recommandations et analyses avancées.",
    ""
)

txt = txt.replace(
    "Optional – used for recommendations and advanced analysis.",
    ""
)

# supprimer le bloc Informations complémentaires
txt = re.sub(
    r'<div[^>]*Informations complémentaires.*?</div>',
    '',
    txt,
    flags=re.S
)

p.write_text(txt, encoding="utf-8")

print("IEC_INSTALLATION_BLOCK_CLEANUP_OK")
