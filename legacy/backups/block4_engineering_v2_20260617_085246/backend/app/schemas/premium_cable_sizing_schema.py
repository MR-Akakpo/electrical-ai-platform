from pydantic import BaseModel, Field, model_validator


class PremiumCableSizingRequest(BaseModel):
    input_mode: str = "kw"
    power_kw: float | None = Field(default=None, ge=0)
    power_kva: float | None = Field(default=None, ge=0)
    current_a: float | None = Field(default=None, ge=0)
    voltage_v: float = Field(gt=0)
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

    # Icc max at the protection installation point.
    icc_source_mode: str = "auto"
    source_type: str = "transformer"
    fault_current_ka: float = Field(default=10, ge=0)
    transformer_kva: float | None = None
    transformer_uk_percent: float | None = None
    upstream_network_scc_mva: float | None = None

    # Icc min at the end of the circuit, used only for magnetic-trip proof.
    fault_current_min_ka: float | None = Field(default=None, gt=0)

    # Explicit cable adiabatic design duration; never replaced by an estimate.
    fault_duration_s: float = Field(default=1, gt=0)

    # Physical load inputs used by the automatic protection engine.
    inrush_current_multiplier: float | None = Field(default=None, ge=1)
    inrush_duration_ms: float | None = Field(default=None, gt=0)
    motor_starting_method: str | None = Field(default=None)
    external_overload_protection: bool | None = Field(default=None)

    earthing_system: str = "TN-S"
    load_type: str = "standard"
    environment: str = "industrial"
    thdi_percent: float = Field(default=0, ge=0)
    future_margin_percent: float = Field(default=20, ge=0)
    efficiency: float | None = Field(default=None, gt=0, le=1)
    parallel_cables: int = Field(default=1, gt=0)

    @model_validator(mode="after")
    def validate_protection_engineering_inputs(self):
        current_type = str(self.current_type or "").upper()
        if current_type not in {"AC", "DC"}:
            raise ValueError("current_type must be AC or DC")

        if (
            self.fault_current_min_ka is not None
            and self.fault_current_ka is not None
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

        return self
