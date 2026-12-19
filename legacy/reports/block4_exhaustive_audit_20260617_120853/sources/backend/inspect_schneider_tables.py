from app.engineering.standards.schneider_nfc.cable_reference_tables import *

print("="*80)
print("A39 COLUMNS")
print("="*80)

try:
    print(SCHNEIDER_A39_COLUMNS)
except Exception as e:
    print("SCHNEIDER_A39_COLUMNS:", e)

print("\n" + "="*80)
print("A39 SAMPLE")
print("="*80)

try:
    for k,v in list(SCHNEIDER_A39_CU_ROWS.items())[:5]:
        print(k, "=>", v)
except Exception as e:
    print("SCHNEIDER_A39_CU_ROWS:", e)

print("\n" + "="*80)
print("MODULE CONTENT")
print("="*80)

for name in sorted(globals()):
    if "A39" in name or "A41" in name or "K3" in name:
        print(name)
