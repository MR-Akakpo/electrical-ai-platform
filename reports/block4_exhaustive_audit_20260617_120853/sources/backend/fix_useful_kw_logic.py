from pathlib import Path
import shutil
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_fix_useful_kw_logic.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# Remplace entièrement calculate_design_current
s = re.sub(
r'def calculate_design_current\([\s\S]*?\n\n(?=def calculate_apparent_power_kva)',
r'''def calculate_design_current(
    input_mode,
    power_kw,
    power_kva,
    current_a,
    voltage_v,
    power_factor,
    system_type,
    current_type,
    efficiency=None,
):
    mode = normalize(input_mode)
    pf = float(power_factor or 1)
    u = float(voltage_v)

    if mode in ["current", "current_a", "a"] and current_a is not None:
        return round(float(current_a), 2)

    if mode == "kva" and power_kva is not None:
        s_kva = float(power_kva)
        if normalize(current_type) == "dc":
            return round((s_kva * 1000) / u, 2)
        if normalize(system_type) == "three_phase":
            return round((s_kva * 1000) / (math.sqrt(3) * u), 2)
        return round((s_kva * 1000) / u, 2)

    if mode == "kw" and power_kw is not None:
        # Puissance active absorbée connue : rendement ignoré
        p_abs_kw = float(power_kw)
        if normalize(current_type) == "dc":
            return round((p_abs_kw * 1000) / u, 2)
        if normalize(system_type) == "three_phase":
            return round((p_abs_kw * 1000) / (math.sqrt(3) * u * pf), 2)
        return round((p_abs_kw * 1000) / (u * pf), 2)

    if mode in ["useful_kw", "motor_kw", "puissance_utile"] and power_kw is not None:
        eta = float(efficiency or 1)
        if eta <= 0 or eta > 1:
            raise ValueError("efficiency must be between 0 and 1 for useful_kw mode")
        p_abs_kw = float(power_kw) / eta
        if normalize(current_type) == "dc":
            return round((p_abs_kw * 1000) / u, 2)
        if normalize(system_type) == "three_phase":
            return round((p_abs_kw * 1000) / (math.sqrt(3) * u * pf), 2)
        return round((p_abs_kw * 1000) / (u * pf), 2)

    raise ValueError("Invalid input mode or missing electrical input")


''',
s,
count=1
)

# Corrige derived_power_kw pour useful_kw
s = re.sub(
r'elif normalize\(input_mode\) == "kw" and power_kw is not None:\s*derived_power_kw = round\(float\(power_kw\), 2\)\s*else:\s*derived_power_kw = None',
r'''elif normalize(input_mode) == "kw" and power_kw is not None:
        derived_power_kw = round(float(power_kw), 2)
    elif normalize(input_mode) in ["useful_kw", "motor_kw", "puissance_utile"] and power_kw is not None:
        derived_power_kw = round(float(power_kw) / float(efficiency or 1), 2)
    else:
        derived_power_kw = None''',
s,
count=1
)

p.write_text(s, encoding="utf-8")
print("USEFUL_KW_LOGIC_FIXED_OK")
print("Backup:", backup)
