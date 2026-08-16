from __future__ import annotations

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


ShortCircuitStudyMode = Literal[
    "transformer_screening",
    "declared_fault_levels",
    "iec60909",
]

ShortCircuitSourceType = Literal[
    "utility",
    "transformer",
    "generator",
    "ups",
    "mixed",
]


class ShortCircuitEngineeringRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    study_mode: ShortCircuitStudyMode
    source_type: ShortCircuitSourceType = "transformer"

    current_type: Literal["AC"] = "AC"
    phase_system: Literal["three_phase"] = "three_phase"

    voltage_v: float = Field(gt=0, le=1_000_000)
    frequency_hz: float = Field(default=50, gt=0, le=400)

    transformer_power_kva: float | None = Field(
        default=None,
        gt=0,
    )
    transformer_impedance_percent: float | None = Field(
        default=None,
        gt=0,
        le=100,
    )
    xr_ratio: float | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    breaker_capacity_ka: float | None = Field(
        default=None,
        gt=0,
    )
    fault_duration_s: float | None = Field(
        default=None,
        gt=0,
        le=60,
    )

    declared_ik_max_ka: float | None = Field(
        default=None,
        gt=0,
    )
    declared_ik_min_ka: float | None = Field(
        default=None,
        gt=0,
    )

    evidence_reference: str | None = Field(
        default=None,
        max_length=500,
    )
    calculation_reference: str | None = Field(
        default=None,
        max_length=500,
    )

    assumptions_acknowledged: bool = False

    @field_validator(
        "evidence_reference",
        "calculation_reference",
    )
    @classmethod
    def normalize_optional_reference(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def validate_declared_fault_levels(
        self,
    ) -> "ShortCircuitEngineeringRequest":
        if (
            self.declared_ik_max_ka is not None
            and self.declared_ik_min_ka is not None
            and self.declared_ik_min_ka
            > self.declared_ik_max_ka
        ):
            raise ValueError(
                "declared_ik_min_ka must be less than "
                "or equal to declared_ik_max_ka"
            )

        return self

    def to_engine_payload(self) -> dict[str, object]:
        return self.model_dump()


class ShortCircuitDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    is_final: bool
    claim_level: str
    reason: str


class ShortCircuitEngineeringResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    module: Literal["SHORT_CIRCUIT_ENGINEERING"]
    contract_version: str
    engine_version: str
    decision: ShortCircuitDecision
    study_mode: ShortCircuitStudyMode
    source_type: ShortCircuitSourceType
    calculation_performed: bool
    normative_claim: bool
    method: dict[str, object]
    results: dict[str, object]
    missing_fields: list[str]
    warnings: list[str]
    traceability: dict[str, object]
