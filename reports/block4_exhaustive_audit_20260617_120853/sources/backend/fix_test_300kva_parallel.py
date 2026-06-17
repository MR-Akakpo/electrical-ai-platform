from pathlib import Path
import re

p = Path("test_cable_section_reference.py")
s = p.read_text(encoding="utf-8", errors="ignore")

# Ajoute parallel_cables=4 uniquement au cas 300 kVA si absent
s = re.sub(
    r'(power_kva=300,)',
    r'\1 parallel_cables=4,',
    s,
    count=1
)

p.write_text(s, encoding="utf-8")
print("TEST_300KVA_PARALLEL_CABLES_4_OK")
