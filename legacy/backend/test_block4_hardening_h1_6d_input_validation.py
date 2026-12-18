from __future__ import annotations

import math

import pytest

from app.engineering.short_circuit.schneider_icc_engine import (
    busbar_impedance,
    cable_impedance,
    calculate_icc_from_components,
    calculate_icc_max,
    schneider_a48_example,
    sum_impedances,
    transformer_impedance,
    upstream_network_impedance,
    validate_breaking_capacity,
)


def test_h16d_preserves_schneider_a48_reference() -> None:
    result = schneider_a48_example()

    assert result["M1"]["icc_max_ka"] == pytest.approx(
        21.7,
        abs=0.15,
    )
    assert result["M2"]["icc_max_ka"] == pytest.approx(
        21.2,
        abs=0.15,
    )
    assert result["M3"]["icc_max_ka"] == pytest.approx(
        11.0,
        abs=0.15,
    )


@pytest.mark.parametrize(
    ("skq_kva", "un_v", "m_factor"),
    [
        (-500000, 400, 1.05),
        (0, 400, 1.05),
        (500000, 0, 1.05),
        (500000, -400, 1.05),
        (500000, 400, 0),
        (500000, 400, -1.05),
        (math.nan, 400, 1.05),
        (math.inf, 400, 1.05),
    ],
)
def test_upstream_network_rejects_non_physical_inputs(
    skq_kva: float,
    un_v: float,
    m_factor: float,
) -> None:
    with pytest.raises(ValueError):
        upstream_network_impedance(
            skq_kva,
            un_v,
            m_factor,
        )


@pytest.mark.parametrize(
    ("s_kva", "u_v", "ucc_percent", "pcu_w"),
    [
        (0, 420, 4, 7800),
        (-630, 420, 4, 7800),
        (630, 0, 4, 7800),
        (630, 420, 0, 7800),
        (630, 420, -4, 7800),
        (630, 420, 4, -1),
        (math.nan, 420, 4, 7800),
    ],
)
def test_transformer_rejects_invalid_scalar_inputs(
    s_kva: float,
    u_v: float,
    ucc_percent: float,
    pcu_w: float,
) -> None:
    with pytest.raises(ValueError):
        transformer_impedance(
            s_kva,
            u_v,
            ucc_percent,
            pcu_w,
        )


def test_transformer_rejects_resistance_above_impedance() -> None:
    with pytest.raises(
        ValueError,
        match=r"Rtr > Ztr",
    ):
        transformer_impedance(
            630,
            420,
            4,
            100000,
        )


@pytest.mark.parametrize(
    ("length_m", "section_mm2", "parallel_per_phase"),
    [
        (-10, 95, 1),
        (10, 0, 1),
        (10, -95, 1),
        (10, 95, 0),
        (10, 95, -1),
        (10, 95, 1.5),
        (math.inf, 95, 1),
    ],
)
def test_cable_rejects_non_physical_inputs(
    length_m: float,
    section_mm2: float,
    parallel_per_phase: float,
) -> None:
    with pytest.raises(ValueError):
        cable_impedance(
            length_m,
            section_mm2,
            "cuivre",
            parallel_per_phase,
            "unipolar_touching",
        )


@pytest.mark.parametrize(
    ("length_m", "section_mm2", "parallel_per_phase"),
    [
        (-2, 400, 1),
        (2, 0, 1),
        (2, -400, 1),
        (2, 400, 0),
        (2, 400, -1),
        (2, 400, 1.5),
    ],
)
def test_busbar_rejects_non_physical_inputs(
    length_m: float,
    section_mm2: float,
    parallel_per_phase: float,
) -> None:
    with pytest.raises(ValueError):
        busbar_impedance(
            length_m,
            section_mm2,
            "cuivre",
            parallel_per_phase,
        )


@pytest.mark.parametrize(
    ("rt_mohm", "xt_mohm", "un_v", "m_factor", "c_factor"),
    [
        (-1, 10, 400, 1.05, 1.05),
        (1, -10, 400, 1.05, 1.05),
        (1, 10, 0, 1.05, 1.05),
        (1, 10, 400, 0, 1.05),
        (1, 10, 400, -1.05, 1.05),
        (1, 10, 400, 1.05, 0),
        (1, 10, 400, 1.05, -1.05),
        (math.nan, 10, 400, 1.05, 1.05),
    ],
)
def test_calculate_icc_max_rejects_non_physical_inputs(
    rt_mohm: float,
    xt_mohm: float,
    un_v: float,
    m_factor: float,
    c_factor: float,
) -> None:
    with pytest.raises(ValueError):
        calculate_icc_max(
            rt_mohm,
            xt_mohm,
            un_v,
            m_factor,
            c_factor,
        )


def test_sum_impedances_rejects_invalid_components() -> None:
    with pytest.raises(ValueError):
        sum_impedances([])

    with pytest.raises(ValueError):
        sum_impedances(
            [
                {
                    "component": "invalid",
                    "R_mohm": -1,
                    "X_mohm": 2,
                }
            ]
        )

    with pytest.raises(ValueError):
        sum_impedances([None])


def test_valid_field_chain_remains_calculable() -> None:
    components = [
        upstream_network_impedance(
            500000,
            400,
            1.05,
        ),
        transformer_impedance(
            630,
            420,
            4,
            7800,
        ),
        cable_impedance(
            5,
            150,
            "cuivre",
            3,
            "unipolar_touching",
        ),
        busbar_impedance(
            2,
            400,
            "cuivre",
            1,
        ),
    ]

    result = calculate_icc_from_components(
        components,
        un_v=400,
        m_factor=1.05,
        c_factor=1.05,
    )

    assert result["icc_max_ka"] == pytest.approx(
        21.103,
        abs=0.003,
    )


def test_breaking_capacity_rejects_invalid_values() -> None:
    with pytest.raises(ValueError):
        validate_breaking_capacity(-1, 25)

    with pytest.raises(ValueError):
        validate_breaking_capacity(20, 0)

    result = validate_breaking_capacity(20, 25)
    assert result["status"] == "COMPLIANT"
    assert result["margin_ka"] == pytest.approx(5)
