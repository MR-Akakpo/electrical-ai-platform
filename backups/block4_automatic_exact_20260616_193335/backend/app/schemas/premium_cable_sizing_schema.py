from pydantic import BaseModel, Field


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

    # Icc amont :
    # auto = calculé depuis la source si possible
    # manual = saisi par l'utilisateur expert
    icc_source_mode: str = "auto"
    source_type: str = "transformer"
    fault_current_ka: float = Field(default=10, ge=0)
    transformer_kva: float | None = None
    transformer_uk_percent: float | None = None
    upstream_network_scc_mva: float | None = None

    fault_duration_s: float = Field(default=1, gt=0)

    protection_type_request: str = Field(default="auto")

    protection_rated_current_a: float | None = Field(default=None, gt=0)

    breaker_curve: str = Field(default="C")

    breaker_curve_profile: str = Field(default="iec60898_ac")

    earthing_system: str = "TN-S"

    load_type: str = "standard"

    environment: str = "industrial"

    thdi_percent: float = Field(default=0, ge=0)

    future_margin_percent: float = Field(default=20, ge=0)

    efficiency: float | None = Field(default=None, gt=0, le=1)

    parallel_cables: int = Field(default=1, gt=0)
