from pathlib import Path
import re

targets = [
    Path("components/engineering/cable-sizing/harmonic-section.tsx"),
    Path("components/engineering/cable-sizing/load-equipment-section.tsx"),
]

for p in targets:
    s = p.read_text(encoding="utf-8", errors="ignore")

    # Supprime toute ligne contenant K-Factor / k_factor
    lines = s.splitlines()
    cleaned = []
    skip_next = 0

    for line in lines:
        if "K-Factor" in line or "k_factor" in line:
            continue
        cleaned.append(line)

    s = "\n".join(cleaned)

    # Nettoyage espaces excessifs
    s = re.sub(r"\n{3,}", "\n\n", s)

    p.write_text(s, encoding="utf-8")

print("K_FACTOR_LEFTOVER_TEXT_REMOVED_OK")
