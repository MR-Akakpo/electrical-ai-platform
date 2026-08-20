from typing import Literal
from pydantic import BaseModel, Field, model_validator


class HarmonicSpectrumPoint(BaseModel):
    order: int = Field(ge=2, le=50)
    amplitude_percent: float = Field(ge=0)


class PremiumCableSizingRequest(BaseModel):
    thdv_percent: float | None = Field(default=None, ge=0)
    dominant_harmonic_order: int | None = Field(default=None, ge=2, le=50)
    harmonic_spectrum_percent: list[HarmonicSpectrumPoint] = Field(default_factory=list)
    study_scope: Literal["cable_only", "cable_with_protection"] = "cable_only"
    protection_required: bool = False
    input_mode: str = "kw"
    power_kw: float | None = Field(default=None, ge=0)
    power_kva: float | None = Field(default=None, ge=0)
    current_a: float | None = Field(default=None, ge=0)
    voltage_v: float = Field(gt=0)
    frequency_hz: float = Field(default=50, gt=0, le=400)
    power_factor: float | None = Field(default=None, gt=0, le=1)
    system_type: str = "three_phase"
    current_type: str = "AC"
    conductor_material: str = "copper"
    insulation_type: str = "xlpe"
    installation_method: str = "perforated_tray"
    ambient_temperature_c: float = 30
    grouped_circuits: int = Field(default=1, gt=0)
    buried_spacing: str = Field(default="touching")
    buried_layers: int = Field(default=1, ge=1)
    soil_nature: str = Field(default="normal")
    soil_temperature_c: float = Field(default=20)
    cable_length_m: float = Field(gt=0)
    max_voltage_drop_percent: float = Field(default=5.0, ge=0.5, le=8.0, description="Limite admissible de chute de tension en pourcentage (0.5 à 8.0 %, défaut 5.0 %).")  # H1.10ZZP_V2P_CONTROLLED_DU_LIMIT
    # Le formulaire actif fournit actuellement une valeur manuelle.
    # Le mode automatique reste disponible uniquement lorsque ses données
    # techniques complètes sont explicitement transmises.
    icc_source_mode: str = "manual"
    source_type: str = "transformer"
    fault_current_ka: float = Field(default=10, gt=0)
    transformer_kva: float | None = Field(default=None, gt=0)
    transformer_uk_percent: float | None = Field(default=None, gt=0)
    transformer_voltage_v: float | None = Field(default=None, gt=0)
    transformer_copper_losses_w: float | None = Field(default=None, ge=0)
    upstream_network_scc_mva: float | None = Field(default=None, gt=0)
    upstream_cable_length_m: float = Field(default=0, ge=0)
    upstream_cable_section_mm2: float = Field(default=240, gt=0)
    upstream_cable_material: str = "copper"
    upstream_parallel_count: int = Field(default=1, ge=1, le=20)

    # Icc min en bout de circuit pour la preuve de coupure automatique.
    fault_current_min_ka: float | None = Field(default=None, gt=0)

    # Durée explicite de calcul adiabatique du câble.
    fault_duration_s: float | None = Field(default=None, gt=0, le=10)

    # Données physiques de la charge.
    inrush_current_multiplier: float | None = Field(default=None, ge=1, le=200)
    inrush_duration_ms: float | None = Field(default=None, gt=0, le=600000)
    motor_starting_method: str | None = Field(default=None)
    external_overload_protection: bool | None = Field(default=None)

    # Contexte réseau et exploitation.
    earthing_system: str = "not_specified"
    load_type: str = "standard"
    environment: str = "not_specified"
    criticality: str = "standard"
    duty_mode: str = "continuous"
    redundancy: str = "none"
    arc_flash_risk: str = "not_specified"

    # Harmoniques et neutre.
    thdi_percent: float = Field(default=0, ge=0, le=500)
    harmonic_data_mode: str = "unavailable"
    neutral_present: bool | None = Field(default=None)
    neutral_oversizing_percent: float = Field(default=0, ge=0, le=300)

    # Données DC indispensables à la validation du dispositif réel.
    dc_time_constant_ms: float | None = Field(default=None, gt=0)
    dc_poles_in_series: int | None = Field(default=None, ge=1, le=12)
    dc_grounding: str = "not_specified"

    # Données terre, constructeur et coordination.
    earth_electrode_resistance_ohm: float | None = Field(default=None, gt=0)
    manufacturer_product_reference: str | None = Field(default=None, max_length=200)
    trip_unit_settings_complete: bool | None = Field(default=None)
    # Données protection optionnelles pour détermination fiable du temps de coupure.
    trip_curve_evidence_reference: str | None = Field(default=None, max_length=200)
    trip_unit_model_reference: str | None = Field(default=None, max_length=200)
    trip_function_profile: str | None = Field(default=None, max_length=50)
    long_time_pickup_a: float | None = Field(default=None, gt=0)
    long_time_delay_s: float | None = Field(default=None, gt=0, le=10000)
    short_time_pickup_a: float | None = Field(default=None, gt=0)
    short_time_delay_s: float | None = Field(default=None, gt=0, le=10)
    instantaneous_pickup_a: float | None = Field(default=None, gt=0)
    ground_fault_pickup_a: float | None = Field(default=None, gt=0)
    ground_fault_delay_s: float | None = Field(default=None, gt=0, le=10)
    declared_max_clearing_time_s: float | None = Field(default=None, gt=0, le=10)
    upstream_protection_reference: str | None = Field(default=None, max_length=200)
    upstream_protection_settings_complete: bool | None = Field(default=None)

    future_margin_percent: float = Field(default=20, ge=0, le=300)
    efficiency: float | None = Field(default=None, gt=0, le=1)
    parallel_cables: int = Field(default=1, gt=0, le=20)

    @model_validator(mode="after")
    def validate_protection_engineering_inputs(self):
        current_type = str(self.current_type or "").upper()
        if current_type not in {"AC", "DC"}:
            raise ValueError("current_type must be AC or DC")

        icc_source_mode = str(self.icc_source_mode or "").strip().lower()
        if icc_source_mode not in {"manual", "auto"}:
            raise ValueError("icc_source_mode must be manual or auto")

        if icc_source_mode == "auto":
            if current_type == "DC":
                raise ValueError(
                    "Automatic Icc calculation is not available for DC. "
                    "Use an explicit justified manual value."
                )

            missing_auto_data = [
                name
                for name, value in {
                    "transformer_kva": self.transformer_kva,
                    "transformer_uk_percent": self.transformer_uk_percent,
                }.items()
                if value is None
            ]

            if missing_auto_data:
                raise ValueError(
                    "Automatic Icc calculation requires: "
                    + ", ".join(missing_auto_data)
                    + ". Manual fallback is forbidden."
                )

        if str(self.upstream_cable_material or "").strip().lower() not in {
            "copper",
            "cuivre",
            "aluminum",
            "aluminium",
        }:
            raise ValueError("Unsupported upstream_cable_material")

        if current_type == "DC" and str(self.system_type or "").lower() != "dc":
            raise ValueError("system_type must be dc when current_type is DC")

        if current_type == "AC" and str(self.system_type or "").lower() == "dc":
            raise ValueError("system_type dc is incompatible with current_type AC")

        if (
            icc_source_mode == "manual"
            and self.fault_current_min_ka is not None
            and self.fault_current_min_ka > self.fault_current_ka
        ):
            raise ValueError(
                "fault_current_min_ka must be <= fault_current_ka "
                "in manual Icc mode"
            )

        if (self.inrush_current_multiplier is None) != (self.inrush_duration_ms is None):
            raise ValueError(
                "inrush_current_multiplier and inrush_duration_ms must be provided together"
            )

        allowed_starting_methods = {
            None,
            "",
            "direct_on_line",
            "star_delta",
            "soft_starter",
            "vfd",
            "autotransformer",
        }
        if self.motor_starting_method not in allowed_starting_methods:
            raise ValueError("Unsupported motor_starting_method")

        earthing = str(self.earthing_system or "").upper().replace("_", "-")
        if earthing.startswith("TT") and self.earth_electrode_resistance_ohm is not None:
            if self.earth_electrode_resistance_ohm <= 0:
                raise ValueError("earth_electrode_resistance_ohm must be positive")

        if self.upstream_protection_settings_complete is True and not self.upstream_protection_reference:
            raise ValueError(
                "upstream_protection_reference is required when upstream settings are complete"
            )

        if self.trip_unit_settings_complete is True and not self.manufacturer_product_reference:
            raise ValueError(
                "manufacturer_product_reference is required when trip settings are complete"
            )

        return self
