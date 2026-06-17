from pathlib import Path
import shutil

files = [
    Path("components/engineering/cable-sizing/load-equipment-section.tsx"),
    Path("components/engineering/forms/premium-cable-sizing-form.tsx"),
]

for p in files:
    backup = p.with_suffix(".backup_before_fix_use_client_order.tsx")
    shutil.copyfile(p, backup)

    s = p.read_text(encoding="utf-8", errors="ignore")

    # Supprimer toutes les occurrences existantes
    s = s.replace('"use client"\n\n', "")
    s = s.replace('"use client"\r\n\r\n', "")
    s = s.replace('"use client"', "")

    # Remettre en première ligne absolue
    s = '"use client"\n\n' + s.lstrip()

    p.write_text(s, encoding="utf-8")

    print("USE_CLIENT_FIXED:", p)
    print("Backup:", backup)

print("USE_CLIENT_ORDER_FIXED_OK")
