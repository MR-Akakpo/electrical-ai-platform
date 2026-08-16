from __future__ import annotations

import math

import pytest

from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import (
    run_premium_cable_sizing,
    select_protection_device,
)
from app.engineering.short_circuit.schneider_icc_engine import (
    cable_impedance,
    calculate_icc_from_components,
    estimate_icc_aval_a50,
    schneider_a48_example,
    transformer_impedance,
)
from app.engineering.short_circuit.schneider_icc_tables import ICC_DATA


OFFICIAL_VERTICAL_COPPER = [
    (50, 14),
    (70, 21),
    (95, 29),
    (120, 36),
    (150, 39),
    (185, 47),
    (240, 58),
    (300, 70),
    ("2x120", 73),
    ("2x150", 79),
    ("2x185", 93),
]


def auto_payload(**overrides):
    payload = {
        "input_mode": "kw",
        "power_kw": 80,
        "voltage_v": 400,
        "frequency_hz": 50,
        "power_factor": 0.9,
        "system_type": "three_phase",
        "current_type": "AC",
        "conductor_material": "copper",
        "insulation_type": "xlpe",
        "installation_method": "perforated_tray",
        "ambient_temperature_c": 30,
        "grouped_circuits": 1,
        "cable_length_m": 25,
        "max_voltage_drop_percent": 5,
        "icc_source_mode": "auto",
        "fault_current_ka": 1,
        "transformer_kva": 630,
        "transformer_uk_percent": 4,
        "fault_duration_s": 0.1,
        "future_margin_percent": 20,
        "parallel_cables": 1,
    }
    payload.update(overrides)
    return payload


def test_a48_official_m1_m2_m3_reference() -> None:
    result = schneider_a48_example()
    expected = {
        "M1": (3.73, 11.10, 21.7),
        "M2": (3.82, 11.40, 21.2),
        "M3": (10.82, 20.50, 11.0),
    }

    for point, (rt, xt, ik) in expected.items():
        actual = result[point]
        assert actual["Rt_mohm"] == pytest.approx(rt, abs=0.12)
        assert actual["Xt_mohm"] == pytest.approx(xt, abs=0.12)
        assert actual["icc_max_ka"] == pytest.approx(ik, abs=0.15)

        recomposed = (
            1.05
            * 1.05
            * 400
            / (
                math.sqrt(3)
                * math.hypot(
                    actual["Rt_mohm"],
                    actual["Xt_mohm"],
                )
            )
        )
        assert actual["icc_max_ka"] == pytest.approx(
            recomposed,
            abs=0.002,
        )


def test_a48_physical_monotonicity() -> None:
    sections = [10, 16, 25, 35, 50, 70, 95, 120, 185, 240]
    section_results = []
    for section in sections:
        result = calculate_icc_from_components(
            [
                transformer_impedance(630, 420, 4, 7800),
                cable_impedance(
                    50,
                    section,
                    "cuivre",
                    1,
                    "unipolar_touching",
                ),
            ],
            un_v=400,
            m_factor=1.05,
            c_factor=1.05,
        )
        section_results.append(result["icc_max_ka"])

    assert all(
        right > left
        for left, right in zip(
            section_results,
            section_results[1:],
        )
    )


def test_a50_official_example_and_vertical_column() -> None:
    official = estimate_icc_aval_a50(
        28,
        "cuivre",
        50,
        14,
        "three_phase_400v",
    )
    assert official["icc_amont_selected_ka"] == pytest.approx(30)
    assert official["length_selected_m"] == pytest.approx(14)
    assert official["icc_aval_ka"] == pytest.approx(18)
    assert official["column_index"] == 17

    for section, length in OFFICIAL_VERTICAL_COPPER:
        result = estimate_icc_aval_a50(
            30,
            "cuivre",
            section,
            length,
            "three_phase_400v",
        )
        assert result["icc_aval_ka"] == pytest.approx(18)
        assert result["column_index"] == 17
        assert result["source"].startswith("Schneider Electric")
        assert "ABB" not in result["source"]


def test_a50_rounding_rules_are_conservative_and_traced() -> None:
    length = estimate_icc_aval_a50(
        30,
        "cuivre",
        50,
        15,
    )
    assert length["length_selected_m"] == pytest.approx(14)
    assert length["length_selection_mode"] == (
        "LOWER_LENGTH_BY_DEFAULT_CONSERVATIVE"
    )
    assert length["icc_aval_ka"] == pytest.approx(18)

    upstream = estimate_icc_aval_a50(
        28,
        "cuivre",
        50,
        14,
    )
    assert upstream["icc_amont_selected_ka"] == pytest.approx(30)
    assert upstream["icc_amont_selection_mode"] == (
        "UPSTREAM_ROUNDED_UP_BY_EXCESS"
    )
    assert upstream["conservative_for_breaking_capacity"] is True


def test_a50_rejects_unsafe_or_untraceable_domain_substitution() -> None:
    with pytest.raises(ValueError, match="outside.*domain"):
        estimate_icc_aval_a50(
            55,
            "cuivre",
            50,
            14,
        )

    with pytest.raises(ValueError, match="not tabulated"):
        estimate_icc_aval_a50(
            30,
            "cuivre",
            55,
            14,
        )

    with pytest.raises(ValueError, match="below the first"):
        estimate_icc_aval_a50(
            30,
            "cuivre",
            50,
            1,
        )


def test_a50_all_exact_table_cells_are_bounded() -> None:
    rows = ICC_DATA["icc_amont_aval_lookup"][
        "icc_amont_values"
    ]

    for material in ("cuivre", "alu"):
        for section, length_map in ICC_DATA[material][
            "mapping"
        ].items():
            for length in length_map:
                for upstream in rows:
                    result = estimate_icc_aval_a50(
                        upstream,
                        material,
                        section,
                        length,
                    )
                    assert 0 < result["icc_aval_ka"] <= upstream


def test_a50_monotonicity_for_valid_common_domain() -> None:
    lengths = [4, 5, 7, 10, 14, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200]
    upstream_values = [5, 10, 15, 20, 30, 40, 50]

    for material in ("cuivre", "alu"):
        sections = sorted(
            section
            for section in ICC_DATA[material]["mapping"]
            if isinstance(section, (int, float))
        )

        for upstream in upstream_values:
            for length in lengths:
                values = [
                    estimate_icc_aval_a50(
                        upstream,
                        material,
                        section,
                        length,
                    )["icc_aval_ka"]
                    for section in sections
                ]
                assert all(
                    right >= left
                    for left, right in zip(
                        values,
                        values[1:],
                    )
                )


def test_a50_230v_length_conversion_matches_schneider_note() -> None:
    samples = [
        ("cuivre", 50, 14),
        ("cuivre", 120, 36),
        ("cuivre", 240, 58),
        ("alu", 50, 13),
        ("alu", 120, 23),
        ("alu", 240, 52),
    ]

    for material, section, length_400 in samples:
        for upstream in (10, 20, 30, 50):
            result_400 = estimate_icc_aval_a50(
                upstream,
                material,
                section,
                length_400,
                "three_phase_400v",
            )
            result_230 = estimate_icc_aval_a50(
                upstream,
                material,
                section,
                length_400 / math.sqrt(3),
                "three_phase_230v",
            )
            assert result_230["icc_aval_ka"] == pytest.approx(
                result_400["icc_aval_ka"]
            )


def test_premium_a48_assumptions_are_explicit() -> None:
    assumed = run_premium_cable_sizing(**auto_payload())
    calculation = assumed["icc_amont_calculation"]

    assert calculation["data_quality_status"] == "ASSUMPTION_USED"
    assert calculation["engineering_review_required"] is True
    assert calculation["final_validation_allowed"] is False
    assert {
        assumption["code"]
        for assumption in calculation["assumptions"]
    } == {
        "TRANSFORMER_VOLTAGE_NOT_DECLARED",
        "TRANSFORMER_COPPER_LOSSES_NOT_DECLARED",
    }

    complete = run_premium_cable_sizing(
        **auto_payload(
            transformer_voltage_v=420,
            transformer_copper_losses_w=7800,
        )
    )
    complete_calculation = complete["icc_amont_calculation"]
    assert (
        complete_calculation["data_quality_status"]
        == "DECLARED_INPUTS_COMPLETE"
    )
    assert complete_calculation["assumptions"] == []
    assert (
        complete_calculation["engineering_review_required"]
        is False
    )
    assert complete_calculation["final_validation_allowed"] is True


def test_breaking_capacity_basis_and_margin_are_separated() -> None:
    protection = select_protection_device(
        required_current_a=100,
        corrected_ampacity_total_a=200,
        fault_current_ka=21.667,
        icu_margin=1.10,
    )

    assert protection[
        "prospective_fault_current_at_installation_ka"
    ] == pytest.approx(21.667)
    assert protection["icu_design_margin_factor"] == pytest.approx(1.10)
    assert protection[
        "required_breaking_capacity_ka"
    ] == pytest.approx(23.834, abs=0.001)
    assert protection["breaking_capacity_ka"] >= protection[
        "required_breaking_capacity_ka"
    ]


def test_h1_5_minimum_current_semantics_remain_fail_closed() -> None:
    result = run_premium_cable_sizing(
        **auto_payload(
            transformer_voltage_v=420,
            transformer_copper_losses_w=7800,
        )
    )
    minimum = result["icc_min_end_calculation"]

    assert minimum["status"] in {
        "CALCULATED",
        "CALCULATED_WITH_ASSUMPTIONS",
    }
    assert minimum["a50_used_as_minimum"] is False
    assert result["icc_min_end_ka"] is not None
    assert result["icc_min_end_ka"] > 0
    assert result["icc_min_end_ka"] < result["effective_icc_amont_ka"]
