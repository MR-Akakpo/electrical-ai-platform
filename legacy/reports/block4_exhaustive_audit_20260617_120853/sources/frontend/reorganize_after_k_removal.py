from pathlib import Path
import re

files = [
    Path("components/engineering/cable-sizing/harmonic-section.tsx"),
    Path("components/engineering/cable-sizing/load-equipment-section.tsx"),
]

for p in files:
    s = p.read_text(encoding="utf-8", errors="ignore")

    # Réduit les grands vides laissés après suppression
    s = re.sub(r"\n\s*\n\s*\n+", "\n\n", s)

    # Harmonise les grilles : 2 colonnes propres avec espacement régulier
    s = s.replace(
        'className="grid gap-6 md:grid-cols-2"',
        'className="grid gap-5 md:grid-cols-2"'
    )

    s = s.replace(
        'className="grid gap-8 md:grid-cols-2"',
        'className="grid gap-5 md:grid-cols-2"'
    )

    s = s.replace(
        'className="mt-8 grid gap-6 md:grid-cols-2"',
        'className="mt-6 grid gap-5 md:grid-cols-2"'
    )

    s = s.replace(
        'className="mt-8 grid gap-8 md:grid-cols-2"',
        'className="mt-6 grid gap-5 md:grid-cols-2"'
    )

    # Si une colonne vide reste sous forme de div vide, la supprimer
    s = re.sub(r'\n\s*<div>\s*</div>\s*', '\n', s)
    s = re.sub(r'\n\s*<div className="[^"]*">\s*</div>\s*', '\n', s)

    p.write_text(s, encoding="utf-8")

print("DISPLAY_REORGANIZED_AFTER_K_REMOVAL_OK")
