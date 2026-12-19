from pathlib import Path
import shutil

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_icc_amont_a48.py")

shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8")

# 1) Importer les fonctions A48 déjà existantes
s = s.replace(
'''from app.engineering.short_circuit.schneider_icc_engine import (
    estimate_icc_aval_a50,
    validate_breaking_capacity,
)
''',
'''from app.engineering.short_circuit.schneider_icc_engine import (
    estimate_icc_aval_a50,
    validate_breaking_capacity,
    upstream_network_impedance,
    transformer_impedance,
    cable_impedance as schneider_cable_impedance,
    calculate_icc_from_components,
)
'''
)

# 2) Ajouter les nouveaux paramètres optionnels dans la signature
s = s.replace(
'''    fault_current_ka=10,
    fault_duration_s=1,
''',
'''    fault_current_ka=10,
    transformer_kva=None,
    transformer_uk_percent=None,
    transformer_voltage_v=None,
    transformer_copper_losses_w=None,
    upstream_network_scc_mva=None,
    upstream_cable_length_m=0,
    upstream_cable_section_mm2=240,
    upstream_cable_material="copper",
    upstream_parallel_count=1,
    fault_duration_s=1,
'''
)

# 3) Insérer le calcul Icc amont effectif après required_current
needle = None
for candidate in [
    "    required_current = ib *(1 + future_margin_percent / 100)\n",
    "    required_current = ib * (1 + future_margin_percent / 100)\n",
]:
    if candidate in s:
        needle = candidate
        break

if needle is None:
    raise SystemExit("BLOC_REQUIRED_CURRENT_NON_TROUVE")

insert = needle + r'''
    # =========================================================
    # ICC AMONT EFFECTIF
    # Mode manuel : fault_current_ka fourni par utilisateur.
    # Mode automatique A48 : reseau amont + transformateur + liaison amont.
    # =========================================================
    effective_icc_amont_ka = fault_current_ka
    icc_amont_calculation = {
        "mode": "manual",
        "icc_amont_ka": fault_current_ka,
        "source": "User input fault_current_ka",
    }

    if transformer_kva is not None and transformer_uk_percent is not None and normalize(current_type) != "dc":
        try:
            components = []

            if upstream_network_scc_mva is not None:
                components.append(
                    upstream_network_impedance(
                        skq_kva=float(upstream_network_scc_mva) * 1000,
                        un_v=float(voltage_v),
                        m_factor=1.05,
                    )
                )

            trafo_voltage = transformer_voltage_v or voltage_v
            trafo_losses = transformer_copper_losses_w if transformer_copper_losses_w is not None else 0.0

            components.append(
                transformer_impedance(
                    s_kva=float(transformer_kva),
                    u_v=float(trafo_voltage),
                    ucc_percent=float(transformer_uk_percent),
                    pcu_w=float(trafo_losses),
                )
            )

            if float(upstream_cable_length_m or 0) > 0:
                components.append(
                    schneider_cable_impedance(
                        length_m=float(upstream_cable_length_m),
                        section_mm2=float(upstream_cable_section_mm2),
                        material=upstream_cable_material,
                        parallel_per_phase=int(upstream_parallel_count or 1),
                    )
                )

            icc_amont_calculation = calculate_icc_from_components(
                components=components,
                un_v=float(voltage_v),
                m_factor=1.05,
                c_factor=1.05,
            )
            icc_amont_calculation["mode"] = "automatic_schneider_a48"
            effective_icc_amont_ka = icc_amont_calculation["icc_max_ka"]

        except Exception as exc:
            icc_amont_calculation = {
                "mode": "automatic_schneider_a48_error_fallback_manual",
                "error": str(exc),
                "icc_amont_ka": fault_current_ka,
                "source": "Fallback to user input fault_current_ka",
            }
            effective_icc_amont_ka = fault_current_ka

'''

s = s.replace(needle, insert, 1)

# 4) Utiliser l'Icc amont effectif dans A50
s = s.replace("icc_amont_ka=fault_current_ka,", "icc_amont_ka=effective_icc_amont_ka,")

# 5) Corriger les alertes qui doivent comparer à l'Icc amont effectif
s = s.replace("float(fault_current_ka) * 0.25", "float(effective_icc_amont_ka) * 0.25")
s = s.replace("float(protection.get(\"breaking_capacity_ka\")) < float(fault_current_ka)", "float(protection.get(\"breaking_capacity_ka\")) < float(effective_icc_amont_ka)")

# 6) Ajouter les infos au retour JSON
s = s.replace(
'''        "icc_amont_input_ka": fault_current_ka,
''',
'''        "icc_amont_input_ka": fault_current_ka,
        "effective_icc_amont_ka": effective_icc_amont_ka,
        "icc_amont_calculation": icc_amont_calculation,
'''
)

s = s.replace(
'''            "fault_current_ka": fault_current_ka,
            "fault_duration_s": fault_duration_s,
''',
'''            "fault_current_ka": fault_current_ka,
            "effective_icc_amont_ka": effective_icc_amont_ka,
            "icc_amont_mode": icc_amont_calculation.get("mode"),
            "transformer_kva": transformer_kva,
            "transformer_uk_percent": transformer_uk_percent,
            "upstream_network_scc_mva": upstream_network_scc_mva,
            "fault_duration_s": fault_duration_s,
'''
)

p.write_text(s, encoding="utf-8")
print("PATCH_ICC_AMONT_A48_OK")
print("Backup:", backup)
