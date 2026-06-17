from pathlib import Path
import re

files = [
    Path("components/engineering/cable-sizing/harmonic-section.tsx"),
    Path("components/engineering/cable-sizing/load-equipment-section.tsx"),
    Path("components/engineering/forms/premium-cable-sizing-form.tsx"),
]

for p in files:
    s = p.read_text(encoding="utf-8", errors="ignore")

    # Supprimer les inputs K-Factor complets
    s = re.sub(
        r'\s*<ValidatedNumberInput[^>]*label="K-Factor"[^>]*/>\s*',
        '\n',
        s
    )

    # Supprimer k_factor du state initial et payload si présent
    s = re.sub(r'\s*k_factor:\s*[^,\n]+,\n', '', s)
    s = re.sub(r'\s*k_factor:\s*formData\.k_factor,\n', '', s)

    p.write_text(s, encoding="utf-8")

print("MANUAL_K_FACTOR_REMOVED_OK")
