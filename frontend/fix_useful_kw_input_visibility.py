from pathlib import Path

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

s = s.replace(
    '{formData.input_mode === "kw" && (',
    '{(formData.input_mode === "kw" || formData.input_mode === "useful_kw") && ('
)

s = s.replace(
    '? "Puissance active absorbée"',
    '? (formData.input_mode === "useful_kw" ? "Puissance utile moteur" : "Puissance active absorbée")'
)

s = s.replace(
    ': "Active Power"}',
    ': (formData.input_mode === "useful_kw" ? "Motor Useful Power" : "Absorbed Active Power")}'
)

p.write_text(s, encoding="utf-8")
print("USEFUL_KW_INPUT_FIELD_VISIBLE_OK")
