from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    SCHNEIDER_A39_COLUMNS,
    SCHNEIDER_A39_CU_ROWS,
)

print("COLONNES A39:")
for i, col in enumerate(SCHNEIDER_A39_COLUMNS):
    print(i, col)

print("\nLIGNES 120 A 300:")
for section in [120, 150, 185, 240, 300]:
    row = SCHNEIDER_A39_CU_ROWS[section]
    print("\nSECTION", section, "mm2")
    for i, value in enumerate(row):
        print(f"  {SCHNEIDER_A39_COLUMNS[i]} = {value}")
