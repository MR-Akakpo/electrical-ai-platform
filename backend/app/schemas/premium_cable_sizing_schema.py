from pydantic import BaseModel, Field, model_validator


class PremiumCableSizingRequest(BaseModel):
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
    max_voltage_drop_percent: float = Field(default=5, gt=0)

    # Icc max au point d'installation de la protection.
    icc_source_mode: str = "auto"
    source_type: str = "transformer"
    fault_current_ka: float = Field(default=10, gt=0)
    transformer_kva: float | None = Field(default=None, gt=0)
    transformer_uk_percent: float | None = Field(default=None, gt=0)
    upstream_network_scc_mva: float | None = Field(default=None, gt=0)

    # Icc min en bout de circuit pour la preuve de coupure automatique.
    fault_current_min_ka: float | None = Field(default=None, gt=0)

    # Durée explicite de calcul adiabatique du câble.
    fault_duration_s: float = Field(default=1, gt=0, le=10)

    # Données physiques de la charge.
    inrush_current_multiplier: float | None = Field(default=None, ge=1, le=200)
    inrush_duration_ms: float | None = Field(default=None, gt=0, le=600000)
    motor_starting_method: str | None = Field(default=None)
    external_overload_protection: bool | None = Field(default=None)

    # Contexte réseau et exploitation.
    earthing_system: str = "TN-S"
    load_type: str = "standard"
    environment: str = "industrial"
    criticality: str = "standard"
    duty_mode: str = "continuous"
    redundancy: str = "none"
    arc_flash_risk: str = "not_specified"

    # Harmoniques et neutre.
    thdi_percent: float = Field(default=0, ge=0, le=500)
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

        if current_type == "DC" and str(self.system_type or "").lower() != "dc":
            raise ValueError("system_type must be dc when current_type is DC")

        if current_type == "AC" and str(self.system_type or "").lower() == "dc":
            raise ValueError("system_type dc is incompatible with current_type AC")

        if (
            self.fault_current_min_ka is not None
            and self.fault_current_min_ka > self.fault_current_ka
        ):
            raise ValueError("fault_current_min_ka must be <= fault_current_ka")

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
