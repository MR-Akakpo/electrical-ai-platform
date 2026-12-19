from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import calculate_design_current

for pf in [0.7, 0.8, 0.9, 1.0]:
    try:
        ib = calculate_design_current(
            input_mode="kw",
            power_kw=250,
            voltage_v=400,
            power_factor=pf,
            system_type="three_phase",
            current_type="AC",
        )
        print("PF =", pf, " -> Ib =", ib)
    except Exception as e:
        print("PF =", pf, " -> ERROR =", e)
