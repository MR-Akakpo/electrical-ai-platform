from pathlib import Path

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

old = '''current_type: nextCurrentType,
                system_type: nextCurrentType === "DC" ? "dc" : (formData.system_type === "dc" || !formData.system_type ? "three_phase" : formData.system_type),
                input_mode: nextCurrentType === "DC" && ["kva", "useful_kw"].includes(formData.input_mode) ? "kw" : formData.input_mode,'''

new = '''current_type: nextCurrentType,
                system_type: nextCurrentType === "DC" ? "dc" : (formData.system_type === "dc" || !formData.system_type ? "three_phase" : formData.system_type),
                input_mode: nextCurrentType === "DC" && ["kva", "useful_kw"].includes(formData.input_mode) ? "kw" : formData.input_mode,
                voltage_v: nextCurrentType === "DC" ? 48 : (formData.voltage_v === 48 ? 400 : formData.voltage_v),
                power_kw: nextCurrentType === "DC" ? 10 : (formData.power_kw || 250),
                current_a: nextCurrentType === "DC" ? 200 : (formData.current_a || 100),
                power_kva: nextCurrentType === "DC" ? 10 : (formData.power_kva || 300),
                power_factor: nextCurrentType === "DC" ? 1 : (formData.power_factor || 0.9),
                efficiency: nextCurrentType === "DC" ? 1 : (formData.efficiency || 0.96),'''

if old not in s:
    raise SystemExit("BLOC_CURRENT_TYPE_ONCHANGE_NON_TROUVE")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("DC_REALISTIC_DEFAULTS_OK")
