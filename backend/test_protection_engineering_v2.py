from app.engineering.protection_engineering import build_protection_engineering_result


def base(**overrides):
    data = {
        "current_type": "AC",
        "load_type": "standard",
        "selected_protection": {
            "protection_type": "MCB",
            "rated_current_a": 32,
            "breaking_capacity_ka": 10,
            "icu_ge_ik": True,
            "compliant": True,
        },
        "design_current_a": 24,
        "corrected_ampacity_a": 40,
        "fault_current_max_ka": 6,
        "fault_current_min_ka": 0.5,
        "design_fault_duration_s": 0.1,
        "inrush_current_multiplier": 4,
        "inrush_duration_ms": 5,
        "motor_starting_method": None,
        "external_overload_protection": None,
        "voltage_v": 400,
        "system_type": "three_phase",
        "frequency_hz": 50,
        "earthing_system": "TN-S",
        "environment": "industrial",
        "source_type": "transformer",
        "criticality": "standard",
        "duty_mode": "continuous",
        "redundancy": "none",
        "thdi_percent": 5,
        "neutral_present": True,
        "neutral_oversizing_percent": 0,
        "arc_flash_risk": "low",
        "dc_time_constant_ms": None,
        "dc_poles_in_series": None,
        "dc_grounding": "not_specified",
        "earth_electrode_resistance_ohm": None,
        "manufacturer_product_reference": None,
        "trip_unit_settings_complete": False,
        "upstream_protection_reference": None,
        "upstream_protection_settings_complete": False,
        "fault_current_min_source": "USER_INPUT",
    }
    data.update(overrides)
    return build_protection_engineering_result(**data)


general = base()
assert general["application_profile"]["code"] == "GENERAL_DISTRIBUTION"
assert general["selection"]["curve"] == "C"
assert general["functional_assessments"]["earth_fault"]["overcurrent_fault_proof"] is True
assert general["fault_currents"]["fault_current_min_source"] == "USER_INPUT"

motor = base(
    load_type="motor",
    inrush_current_multiplier=8,
    inrush_duration_ms=500,
    motor_starting_method="direct_on_line",
    external_overload_protection=True,
)
assert motor["application_profile"]["code"] == "MOTOR"
assert motor["selection"]["curve"] == "MA"
assert motor["functional_assessments"]["motor_coordination"]["coordination_type_1_or_2_not_claimed"] is True

mccb = base(
    selected_protection={
        "protection_type": "MCCB",
        "rated_current_a": 250,
        "breaking_capacity_ka": 36,
        "icu_ge_ik": True,
        "compliant": True,
    },
    design_current_a=180,
    corrected_ampacity_a=270,
    fault_current_min_ka=4,
)
assert mccb["overall_status"] in {"MANUFACTURER_DATA_REQUIRED", "ENGINEERING_REVIEW_REQUIRED"}
assert mccb["adjustable_trip_constraints"]["long_time_pickup_ir_min_a"] == 180
assert mccb["selection"]["curve"] is None

tt = base(earthing_system="TT", earth_electrode_resistance_ohm=100)
assert tt["functional_assessments"]["earth_fault"]["max_residual_operating_current_ma_at_50v"] == 500.0

it = base(earthing_system="IT")
assert it["functional_assessments"]["earth_fault"]["status"] == "INSULATION_MONITORING_AND_SECOND_FAULT_STUDY_REQUIRED"

vfd = base(load_type="vfd", source_type="ups", thdi_percent=45)
assert vfd["application_profile"]["code"] == "UPS_INVERTER_VFD"
assert "TYPE_B" in vfd["functional_assessments"]["residual_current"]["recommended_waveform_class"]
assert vfd["functional_assessments"]["neutral_harmonics"]["neutral_review_required"] is True
assert vfd["functional_assessments"]["source_behaviour"]["status"] == "SOURCE_ENVELOPE_REQUIRED"

pv = base(
    current_type="DC",
    system_type="dc",
    load_type="solar pv",
    selected_protection={
        "protection_type": "DC_PROTECTION",
        "rated_current_a": 63,
        "breaking_capacity_ka": None,
        "icu_ge_ik": None,
        "compliant": True,
    },
    voltage_v=750,
    corrected_ampacity_a=80,
    fault_current_max_ka=5,
    fault_current_min_ka=1,
    inrush_current_multiplier=2,
    inrush_duration_ms=2,
    earthing_system="not_specified",
    dc_time_constant_ms=5,
    dc_poles_in_series=2,
    dc_grounding="floating",
)
assert pv["application_profile"]["code"] == "PV"
assert "FUSIBLE_GPV" in pv["candidate_architectures"]
assert pv["functional_assessments"]["dc_application"]["status"] == "DC_APPLICATION_DATA_AVAILABLE"
assert pv["overall_status"] in {"MANUFACTURER_DATA_REQUIRED", "ENGINEERING_REVIEW_REQUIRED"}

battery_missing = base(
    current_type="DC",
    system_type="dc",
    load_type="battery storage",
    selected_protection={
        "protection_type": "DC_PROTECTION",
        "rated_current_a": 125,
        "breaking_capacity_ka": None,
        "icu_ge_ik": None,
        "compliant": True,
    },
    voltage_v=800,
    corrected_ampacity_a=160,
    dc_time_constant_ms=None,
    dc_poles_in_series=None,
    dc_grounding="not_specified",
)
assert battery_missing["functional_assessments"]["dc_application"]["status"] == "MANUFACTURER_DATA_REQUIRED"
assert "dc_time_constant_ms" in battery_missing["missing_data"]


# Le jeton court Â« ev Â» ne doit pas transformer un nom quelconque en borne VE.
not_ev = base(load_type="general device")
assert not_ev["application_profile"]["code"] == "GENERAL_DISTRIBUTION"

out_of_scope = base(voltage_v=11000, frequency_hz=50)
assert out_of_scope["functional_assessments"]["voltage_frequency_scope"]["status"] == "OUT_OF_MODELED_LV_SCOPE"
assert out_of_scope["overall_status"] == "ENGINEERING_REVIEW_REQUIRED"

critical_service = base(
    environment="data_center",
    criticality="critical",
    redundancy="N+1",
    arc_flash_risk="high",
)
assert critical_service["functional_assessments"]["service_context"]["status"] == "ENGINEERING_REVIEW_REQUIRED"
assert critical_service["overall_status"] == "ENGINEERING_REVIEW_REQUIRED"

coordination = base(
    manufacturer_product_reference="DOWNSTREAM-X",
    trip_unit_settings_complete=True,
    upstream_protection_reference="UPSTREAM-Y",
    upstream_protection_settings_complete=True,
)
selectivity = coordination["functional_assessments"]["selectivity_and_backup"]
assert selectivity["selectivity_claimed"] is False
assert selectivity["backup_cascading_claimed"] is False

print("ALL_PROTECTION_ENGINEERING_V2_CASES_PASS")