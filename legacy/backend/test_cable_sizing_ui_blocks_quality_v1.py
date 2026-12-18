from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

EXPECTED_HASHES = {
    'frontend/app/engineering/cables/page.tsx': '93732d69d6818ec420be85e8dd9dc6990185b594b0b9e16fcfda9ecff86530bc',
    'frontend/components/engineering/forms/premium-cable-sizing-form.tsx': 'c5279bd832ac82501f8463b2c6b2f030c6d18b113c40dc8c942b91ca0fe9162b',
    'frontend/components/engineering/cable-sizing/electrical-input-section.tsx': '0bc27a7a16b8f80a5ae97d83511b749e64aa66e70df1818fc41ad9ace82e0f19',
    'frontend/components/engineering/cable-sizing/installation-section.tsx': '42162b6e4ad062c60818c0f290f52b6c7037135493a10cfe849c745b4ee35ef9',
    'frontend/components/engineering/cable-sizing/load-equipment-section.tsx': 'fc10c527d409892a5e1ec85c87e377ac8036fe209143960a9f1695a542405f30',
    'frontend/components/engineering/cable-sizing/protection-section.tsx': '9ade4aebe86008d78a17f8ab34d710c380ac02c0fbab4aab6d2b5c79032ebd0e',
    'frontend/components/engineering/cable-sizing/harmonic-section.tsx': 'd15086eec041fef2ef9e3eaa17222b0bbd5ea610462a4cf0259a8205fac270e0',
    'frontend/components/engineering/cable-sizing/thermal-section.tsx': '7cb85ef46d0d5d80c25f0d6300434b8ec0d907765a3fa6030f808019e2dd0da4',
    'frontend/components/engineering/cable-sizing/validated-number-input.tsx': 'd5ed617f65709514878a85a90cbb73b63bfe5efbf3291145f0af4d5ce1d4aca3',
    "frontend/services/api/premium-cable-sizing.ts": (
        '925e55f386930f28306c331b9944a6e0c7cf0a2f1fbee17e59e48ebc66c43749'
    ),
    "frontend/types/premium-cable-sizing.ts": (
        "0a7e1cd4e332d352059be9e524a80e1822dc9ca12bc2ea353846c81a22ceae58"
    ),
    "frontend/types/cable-sizing-ui.ts": (
        'c0f2a050c89dbb8d1d5e1d68a00c50bc21f9a79daa40fc2c0342f264803bf93d'
    ),
    "frontend/components/engineering/cable-sizing/export-modal.tsx": (
        "a57ed756eac3eaf415ccbc5cfdab0d3b58bca4c0f8ed45d6d86287bfac23faa0"
    ),
    "backend/app/engineering/protection_engineering/qualification.py": (
        '53d54d94004c510c7c9a8a9d38a2e61674afbbcaae2a9de2f922d7d23710d172'
    ),
    "backend/app/engineering/protection_engineering/engine.py": (
        'aaf14e5c126908ac1a80bc3daab2c95b6175f838cf37886b14121582db290862'
    ),
    "backend/app/schemas/premium_cable_sizing_schema.py": (
        'b6cbc535d4ca78924f88a0aa4fadb624a8e783f4cd246bb288a02401b772b03b'
    ),
    "backend/app/engineering/cable_sizing_premium/"
    "cable_sizing_premium_engine.py": (
        'f70b4ee605df320d94b98677850383eb4452a6caf2bc2ed3be3744d6c2d87546'
    ),
    "backend/test_cable_sizing_release_candidate_v1.py": (
        '0e74399bfd3f0e8f0b005318dee85a9c43af40e53f176831071ba88593194617'
    ),
    "docs/releases/block4_protection_rc_v1_manifest.json": (
        '94f006ee21369c869569f816d44e468120f7198066e0c892220cf44d4a9eec7a'
    ),
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def read(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(
        encoding="utf-8-sig"
    )


def test_exact_hashes_and_calculation_engine_freeze() -> None:
    for relative_path, expected_hash in EXPECTED_HASHES.items():
        path = ROOT / relative_path

        assert path.exists(), relative_path
        assert sha256_file(path) == expected_hash, (
            relative_path
        )


def test_page_density_and_width_are_controlled() -> None:
    text = read(
        "frontend/app/engineering/cables/page.tsx"
    )

    assert 'max-w-[1800px]' in text
    assert 'px-3 py-4 sm:px-5' in text
    assert 'p-8' not in text


def test_operational_referential_is_single_and_explicit() -> None:
    text = read(
        "frontend/components/engineering/forms/"
        "premium-cable-sizing-form.tsx"
    )

    assert "CABLE_SIZING_OPERATIONAL_PROFILE_ONLY_V1" in text
    assert (
        "Schneider / NF C 15-100 — calcul opérationnel"
        in text
    )
    assert "PROFIL OPÉRATIONNEL" in text

    for forbidden in (
        "resolveNF2024ReferenceMethod",
        "referenceResolution",
        "referenceResolutionLoading",
        "chooseNF2024InstallationSituation",
        "isNF2024SituationSelected",
        "NF2024_USER_FRIENDLY_INSTALLATION_PANEL_V1",
        '<select\n              value={formData.standard_profile}',
    ):
        assert forbidden not in text, forbidden

    assert (
        'formData.standard_profile ===\n'
        '                  "NF_C15_100_2024"'
        in text
    )


def test_readiness_is_evidence_aware() -> None:
    text = read(
        "frontend/components/engineering/forms/"
        "premium-cable-sizing-form.tsx"
    )

    for marker in (
        "CABLE_SIZING_OPERATIONAL_STATUS_V1",
        "PRÊT AU CALCUL",
        "CABLE_SIZING_OPERATIONAL_STATUS_V2",
        "hasIkMinValue",
        "hasFinalProtectionEvidence",
        "ICC MIN À RENSEIGNER",
        "PREUVES PROTECTION À COMPLÉTER",
        "PRÊT POUR CALCUL ET REVUE",
    ):
        assert marker in text, marker

    assert (
        "Calcul complet disponible : section, ampacité, "
        "chute de tension, court-circuit et protection."
        not in text
    )


def test_actions_are_integrated_and_export_is_guarded() -> None:
    text = read(
        "frontend/components/engineering/forms/"
        "premium-cable-sizing-form.tsx"
    )

    assert "disabled={!results}" in text
    assert "Rapport après calcul" in text
    assert "xl:grid-cols-[minmax(0,1fr)_auto]" in text


def test_harmonic_and_thermal_blocks_are_compact() -> None:
    form = read(
        "frontend/components/engineering/forms/"
        "premium-cable-sizing-form.tsx"
    )
    harmonic = read(
        "frontend/components/engineering/cable-sizing/"
        "harmonic-section.tsx"
    )
    thermal = read(
        "frontend/components/engineering/cable-sizing/"
        "thermal-section.tsx"
    )

    assert 'grid gap-5 2xl:grid-cols-2' in form
    assert 'grid gap-4 sm:grid-cols-2' in harmonic
    assert 'grid gap-4 sm:grid-cols-2' in thermal
    assert 'mt-5 rounded-2xl p-4' in harmonic
    assert 'mt-5 grid gap-3 sm:grid-cols-3' in thermal


def test_sections_use_consistent_compact_shells() -> None:
    for relative_path in (
        "frontend/components/engineering/cable-sizing/"
        "electrical-input-section.tsx",
        "frontend/components/engineering/cable-sizing/"
        "installation-section.tsx",
        "frontend/components/engineering/cable-sizing/"
        "load-equipment-section.tsx",
        "frontend/components/engineering/cable-sizing/"
        "protection-section.tsx",
        "frontend/components/engineering/cable-sizing/"
        "harmonic-section.tsx",
        "frontend/components/engineering/cable-sizing/"
        "thermal-section.tsx",
    ):
        text = read(relative_path)

        assert (
            "rounded-3xl border border-slate-200 "
            "bg-white p-5 shadow-sm sm:p-6"
            in text
        )
        assert (
            "rounded-[32px] border border-slate-200 "
            "bg-white p-8 shadow-sm"
            not in text
        )


def test_protection_is_engineering_qualified_and_compact() -> None:
    text = read(
        "frontend/components/engineering/cable-sizing/"
        "protection-section.tsx"
    )

    shell = (
        '<section className="rounded-2xl border '
        'border-slate-200 bg-slate-50/60 p-4 sm:p-5">'
    )

    assert text.count(shell) == 4

    for marker in (
        "PROTECTION_ENGINEERING_FINALIZATION_V1",
        "Qualification, sélection et coordination",
        "Enveloppe de défaut et source",
        "Contexte électrique consolidé",
        "Preuves constructeur et coordination",
        "Synthèse de protection calculée",
        "buildPreflightIssues",
        "engineering_qualification",
        "Validation fail-closed",
        "Voir le détail technique",
    ):
        assert marker in text, marker

    assert "FAULT_CURRENT_ENVELOPE_INVALID" in text
    assert "<details" in text
    assert "console.log" not in text


def test_numeric_inputs_are_compact_but_validated() -> None:
    text = read(
        "frontend/components/engineering/cable-sizing/"
        "validated-number-input.tsx"
    )

    assert (
        'className="h-11 rounded-xl border-slate-200 '
        'bg-white pr-14 text-sm font-semibold shadow-none"'
        in text
    )
    assert "onBlur={validateValue}" in text
    assert "notifyError" in text


def test_api_and_engine_contracts_are_untouched() -> None:
    service = read(
        "frontend/services/api/premium-cable-sizing.ts"
    )

    assert "/engineering/cable-sizing/analysis" in service
    assert "runPremiumCableSizing" in service


if __name__ == "__main__":
    test_exact_hashes_and_calculation_engine_freeze()
    test_page_density_and_width_are_controlled()
    test_operational_referential_is_single_and_explicit()
    test_readiness_is_evidence_aware()
    test_actions_are_integrated_and_export_is_guarded()
    test_harmonic_and_thermal_blocks_are_compact()
    test_sections_use_consistent_compact_shells()
    test_protection_is_engineering_qualified_and_compact()
    test_numeric_inputs_are_compact_but_validated()
    test_api_and_engine_contracts_are_untouched()

    print("CABLE_SIZING_UI_BLOCKS_QUALITY_V1_OK")
