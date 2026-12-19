from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

PROTECTION = ROOT / (
    "frontend/components/engineering/cable-sizing/"
    "protection-section.tsx"
)
FORM = ROOT / (
    "frontend/components/engineering/forms/"
    "premium-cable-sizing-form.tsx"
)
SERVICE = ROOT / "frontend/services/api/premium-cable-sizing.ts"
UI_TYPES = ROOT / "frontend/types/cable-sizing-ui.ts"


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def test_h1_3_explicit_icc_mode_control_exists() -> None:
    content = text(PROTECTION)

    assert "ICC_SOURCE_MODE_CONTROL_H1_3" in content
    assert 'selectIccMode("manual")' in content
    assert 'selectIccMode("auto")' in content
    assert "Saisie manuelle justifiée" in content
    assert "Calcul automatique A48" in content


def test_h1_3_automatic_mode_exposes_required_transformer_data() -> None:
    content = text(PROTECTION)

    assert "AUTOMATIC_ICC_INPUTS_H1_3" in content
    assert 'field="transformer_kva"' in content
    assert 'field="transformer_uk_percent"' in content
    assert 'field="transformer_voltage_v"' in content
    assert 'field="upstream_network_scc_mva"' in content
    assert "Aucun secours manuel" not in content
    assert "n’est pas utilisée comme secours" in content


def test_h1_3_manual_and_automatic_icc_are_not_confused() -> None:
    content = text(PROTECTION)

    assert "Icc maximal déclaré au point d’installation" in content
    assert "Icc effective utilisée" in content
    assert "Valeur manuelle non utilisée" in content
    assert 'iccCalculation?.fallback_used === false' in content


def test_h1_3_payload_transmits_automatic_source_data() -> None:
    content = text(FORM)

    for field in (
        "transformer_kva",
        "transformer_uk_percent",
        "transformer_voltage_v",
        "transformer_copper_losses_w",
        "upstream_network_scc_mva",
        "upstream_cable_length_m",
        "upstream_cable_section_mm2",
        "upstream_cable_material",
        "upstream_parallel_count",
    ):
        assert f"formData.{field}" in content

    assert "automaticIccInputReady" in content
    assert "!automaticIccInputReady" in content


def test_h1_3_structured_422_error_is_visible() -> None:
    service = text(SERVICE)
    form = text(FORM)

    assert "PremiumCableSizingApiError" in service
    assert "detailMessage" in service
    assert "getPremiumCableSizingErrorMessage" in service
    assert "getPremiumCableSizingErrorMessage(error)" in form
    assert "calculationError" in form
    assert 'role="alert"' in form


def test_h1_3_ui_types_cover_automatic_icc_and_traceability() -> None:
    content = text(UI_TYPES)

    for field in (
        "transformer_kva",
        "transformer_uk_percent",
        "transformer_voltage_v",
        "upstream_network_scc_mva",
        "upstream_cable_length_m",
        "upstream_cable_section_mm2",
        "upstream_cable_material",
        "upstream_parallel_count",
        "fallback_used",
        "requested_mode",
    ):
        assert field in content
