from __future__ import annotations

from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


CurrentType = Literal["AC", "DC"]
SelectivityEvidenceType = Literal[
    "NONE",
    "PARTIAL",
    "TOTAL",
]
TripFunctionProfile = Literal[
    "NONE",
    "LI",
    "LSI",
    "LSIG",
]
ResidualCurrentDeviceType = Literal[
    "NONE",
    "AC",
    "A",
    "F",
    "B",
    "B_PLUS",
    "MANUFACTURER_SPECIFIED",
]
MotorCoordinationType = Literal[
    "NONE",
    "TYPE_1",
    "TYPE_2",
]
MotorUtilizationCategory = Literal[
    "NONE",
    "AC_3",
    "AC_4",
    "DC_3",
    "DC_5",
    "MANUFACTURER_SPECIFIED",
]
PowerElectronicSourceTopology = Literal[
    "NONE",
    "ONLINE_DOUBLE_CONVERSION",
    "LINE_INTERACTIVE",
    "STATIC_INVERTER",
    "RECTIFIER_DC",
    "MANUFACTURER_SPECIFIED",
]
SystemType = Literal["three_phase", "single_phase", "dc"]
ProtectionType = Literal[
    "MCB",
    "MCCB",
    "ACB",
    "DC_BREAKER_OR_FUSE",
    "DC_PROTECTION",
]


class ProtectionEngineeringAnalysisRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    current_type: CurrentType = "AC"
    system_type: SystemType = "three_phase"
    voltage_v: float = Field(default=400, gt=0)
    frequency_hz: float = Field(default=50, gt=0, le=400)
    load_type: str = Field(default="general_distribution", min_length=1)

    protection_type: ProtectionType = "MCCB"
    rated_current_a: float = Field(gt=0)
    breaking_capacity_ka: float | None = Field(default=None, gt=0)

    design_current_a: float = Field(gt=0)
    corrected_ampacity_a: float = Field(gt=0)
    fault_current_max_ka: float = Field(gt=0)
    fault_current_min_ka: float | None = Field(default=None, gt=0)
    design_fault_duration_s: float | None = Field(default=None, gt=0, le=10)

    inrush_current_multiplier: float | None = Field(
        default=None,
        ge=1,
        le=200,
    )
    inrush_duration_ms: float | None = Field(
        default=None,
        gt=0,
        le=600000,
    )
    motor_starting_method: str | None = None
    external_overload_protection: bool | None = None

    motor_coordination_evidence_complete: bool = False
    motor_coordination_type: MotorCoordinationType = "NONE"
    motor_contactor_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    motor_contactor_utilization_category: (
        MotorUtilizationCategory
    ) = "NONE"
    motor_contactor_operational_current_a: float | None = Field(
        default=None,
        gt=0,
    )
    motor_overload_device_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    motor_overload_setting_a: float | None = Field(
        default=None,
        gt=0,
    )
    motor_scpd_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    motor_scpd_rated_current_a: float | None = Field(
        default=None,
        gt=0,
    )
    motor_coordination_evidence_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    motor_coordination_fault_level_ka: float | None = Field(
        default=None,
        gt=0,
    )

    transformer_protection_evidence_complete: bool = False
    transformer_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    transformer_rated_power_kva: float | None = Field(
        default=None,
        gt=0,
    )
    transformer_primary_voltage_v: float | None = Field(
        default=None,
        gt=0,
    )
    transformer_secondary_voltage_v: float | None = Field(
        default=None,
        gt=0,
    )
    transformer_vector_group: str | None = Field(
        default=None,
        max_length=100,
    )
    transformer_impedance_percent: float | None = Field(
        default=None,
        gt=0,
        le=25,
    )
    transformer_inrush_multiplier: float | None = Field(
        default=None,
        ge=1,
        le=100,
    )
    transformer_inrush_duration_ms: float | None = Field(
        default=None,
        gt=0,
        le=600000,
    )
    transformer_protection_evidence_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    transformer_protection_fault_level_ka: float | None = Field(
        default=None,
        gt=0,
    )

    generator_protection_evidence_complete: bool = False
    generator_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    generator_rated_power_kva: float | None = Field(
        default=None,
        gt=0,
    )
    generator_rated_voltage_v: float | None = Field(
        default=None,
        gt=0,
    )
    generator_subtransient_fault_current_ka: float | None = Field(
        default=None,
        gt=0,
    )
    generator_subtransient_duration_ms: float | None = Field(
        default=None,
        gt=0,
        le=600000,
    )
    generator_transient_fault_current_ka: float | None = Field(
        default=None,
        gt=0,
    )
    generator_transient_duration_ms: float | None = Field(
        default=None,
        gt=0,
        le=600000,
    )
    generator_steady_fault_current_ka: float | None = Field(
        default=None,
        gt=0,
    )
    generator_decrement_curve_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    generator_protection_evidence_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    generator_protection_fault_level_ka: float | None = Field(
        default=None,
        gt=0,
    )
    generator_declared_clearing_time_s: float | None = Field(
        default=None,
        gt=0,
        le=10,
    )

    power_electronic_source_evidence_complete: bool = False
    power_electronic_source_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    power_electronic_source_topology: (
        PowerElectronicSourceTopology
    ) = "NONE"
    power_electronic_rated_power_kva: float | None = Field(
        default=None,
        gt=0,
    )
    power_electronic_rated_voltage_v: float | None = Field(
        default=None,
        gt=0,
    )
    power_electronic_current_limit_a: float | None = Field(
        default=None,
        gt=0,
    )
    power_electronic_current_limit_duration_ms: float | None = Field(
        default=None,
        gt=0,
        le=600000,
    )
    power_electronic_protection_trip_current_a: float | None = Field(
        default=None,
        gt=0,
    )
    power_electronic_bypass_available: bool = False
    power_electronic_bypass_fault_level_ka: float | None = Field(
        default=None,
        gt=0,
    )
    power_electronic_bypass_protection_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    power_electronic_protection_evidence_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    power_electronic_declared_clearing_time_s: float | None = Field(
        default=None,
        gt=0,
        le=10,
    )

    earthing_system: str = "not_specified"
    environment: str = "not_specified"
    source_type: str = "transformer"
    criticality: str = "standard"
    duty_mode: str = "continuous"
    redundancy: str = "none"
    thdi_percent: float = Field(default=0, ge=0, le=500)
    harmonic_data_mode: str = "unavailable"
    neutral_present: bool | None = None
    neutral_oversizing_percent: float = Field(
        default=0,
        ge=0,
        le=300,
    )
    arc_flash_risk: str = "not_specified"

    dc_time_constant_ms: float | None = Field(default=None, gt=0)
    dc_poles_in_series: int | None = Field(default=None, ge=1, le=12)
    dc_grounding: str = "not_specified"
    earth_electrode_resistance_ohm: float | None = Field(
        default=None,
        gt=0,
    )

    residual_current_protection_present: bool = False
    residual_current_settings_complete: bool = False
    residual_current_device_type: ResidualCurrentDeviceType = (
        "NONE"
    )
    residual_operating_current_ma: float | None = Field(
        default=None,
        gt=0,
        le=30000,
    )
    residual_device_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    residual_evidence_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    residual_declared_operating_time_s: float | None = Field(
        default=None,
        gt=0,
        le=10,
    )
    touch_voltage_limit_v: float = Field(
        default=50,
        gt=0,
        le=120,
    )

    manufacturer_product_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    trip_unit_settings_complete: bool | None = None
    trip_unit_model_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    trip_curve_evidence_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    trip_function_profile: TripFunctionProfile = "NONE"
    long_time_pickup_a: float | None = Field(
        default=None,
        gt=0,
    )
    long_time_delay_s: float | None = Field(
        default=None,
        gt=0,
        le=600,
    )
    short_time_pickup_a: float | None = Field(
        default=None,
        gt=0,
    )
    short_time_delay_s: float | None = Field(
        default=None,
        ge=0,
        le=10,
    )
    instantaneous_pickup_a: float | None = Field(
        default=None,
        gt=0,
    )
    ground_fault_pickup_a: float | None = Field(
        default=None,
        gt=0,
    )
    ground_fault_delay_s: float | None = Field(
        default=None,
        ge=0,
        le=10,
    )
    declared_max_clearing_time_s: float | None = Field(
        default=None,
        gt=0,
        le=10,
    )
    upstream_protection_reference: str | None = Field(
        default=None,
        max_length=200,
    )
    upstream_protection_settings_complete: bool | None = None
    upstream_rated_current_a: float | None = Field(
        default=None,
        gt=0,
    )

    selectivity_evidence_type: SelectivityEvidenceType = "NONE"
    selectivity_evidence_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    selectivity_limit_ka: float | None = Field(
        default=None,
        gt=0,
    )

    backup_cascading_evidence_reference: str | None = Field(
        default=None,
        max_length=240,
    )
    backup_cascading_limit_ka: float | None = Field(
        default=None,
        gt=0,
    )

    @model_validator(mode="after")
    def validate_contract(self) -> Self:
        if self.current_type == "DC" and self.system_type != "dc":
            raise ValueError(
                "system_type must be dc when current_type is DC"
            )

        if self.current_type == "AC" and self.system_type == "dc":
            raise ValueError(
                "system_type dc is incompatible with current_type AC"
            )

        if (
            self.fault_current_min_ka is not None
            and self.fault_current_min_ka > self.fault_current_max_ka
        ):
            raise ValueError(
                "fault_current_min_ka must be <= fault_current_max_ka"
            )

        if (
            self.inrush_current_multiplier is None
        ) != (
            self.inrush_duration_ms is None
        ):
            raise ValueError(
                "inrush_current_multiplier and "
                "inrush_duration_ms must be provided together"
            )

        motor_detail_values = {
            "motor_coordination_type": (
                None
                if self.motor_coordination_type == "NONE"
                else self.motor_coordination_type
            ),
            "motor_contactor_reference": (
                self.motor_contactor_reference
            ),
            "motor_contactor_utilization_category": (
                None
                if (
                    self.motor_contactor_utilization_category
                    == "NONE"
                )
                else self.motor_contactor_utilization_category
            ),
            "motor_contactor_operational_current_a": (
                self.motor_contactor_operational_current_a
            ),
            "motor_overload_device_reference": (
                self.motor_overload_device_reference
            ),
            "motor_overload_setting_a": (
                self.motor_overload_setting_a
            ),
            "motor_scpd_reference": self.motor_scpd_reference,
            "motor_scpd_rated_current_a": (
                self.motor_scpd_rated_current_a
            ),
            "motor_coordination_evidence_reference": (
                self.motor_coordination_evidence_reference
            ),
            "motor_coordination_fault_level_ka": (
                self.motor_coordination_fault_level_ka
            ),
        }
        motor_details_started = any(
            value is not None
            for value in motor_detail_values.values()
        )
        normalized_load_type = self.load_type.casefold()
        is_motor_load = (
            "motor" in normalized_load_type
            or "moteur" in normalized_load_type
        )

        if (
            self.motor_coordination_evidence_complete
            or motor_details_started
        ) and not is_motor_load:
            raise ValueError(
                "motor coordination evidence is only "
                "supported for motor loads"
            )

        if (
            motor_details_started
            and not self.motor_coordination_evidence_complete
        ):
            raise ValueError(
                "motor_coordination_evidence_complete must "
                "be true with detailed motor coordination data"
            )

        if self.motor_coordination_evidence_complete:
            required_motor_fields = {
                "motor_starting_method": (
                    self.motor_starting_method
                ),
                "external_overload_protection": (
                    True
                    if self.external_overload_protection is True
                    else None
                ),
                **motor_detail_values,
            }
            missing_motor_fields = [
                name
                for name, value in required_motor_fields.items()
                if value is None
            ]

            if missing_motor_fields:
                raise ValueError(
                    "missing motor coordination evidence: "
                    + ", ".join(missing_motor_fields)
                )

            category = (
                self.motor_contactor_utilization_category
            )
            if (
                self.current_type == "AC"
                and category
                not in {
                    "AC_3",
                    "AC_4",
                    "MANUFACTURER_SPECIFIED",
                }
            ):
                raise ValueError(
                    "AC motor coordination requires AC_3, "
                    "AC_4 or manufacturer-specified "
                    "utilization category"
                )

            if (
                self.current_type == "DC"
                and category
                not in {
                    "DC_3",
                    "DC_5",
                    "MANUFACTURER_SPECIFIED",
                }
            ):
                raise ValueError(
                    "DC motor coordination requires DC_3, "
                    "DC_5 or manufacturer-specified "
                    "utilization category"
                )

        transformer_detail_values = {
            "transformer_reference": (
                self.transformer_reference
            ),
            "transformer_rated_power_kva": (
                self.transformer_rated_power_kva
            ),
            "transformer_primary_voltage_v": (
                self.transformer_primary_voltage_v
            ),
            "transformer_secondary_voltage_v": (
                self.transformer_secondary_voltage_v
            ),
            "transformer_vector_group": (
                self.transformer_vector_group
            ),
            "transformer_impedance_percent": (
                self.transformer_impedance_percent
            ),
            "transformer_inrush_multiplier": (
                self.transformer_inrush_multiplier
            ),
            "transformer_inrush_duration_ms": (
                self.transformer_inrush_duration_ms
            ),
            "transformer_protection_evidence_reference": (
                self.transformer_protection_evidence_reference
            ),
            "transformer_protection_fault_level_ka": (
                self.transformer_protection_fault_level_ka
            ),
        }
        transformer_details_started = any(
            value is not None
            for value in transformer_detail_values.values()
        )
        is_transformer_load = (
            "transform" in normalized_load_type
            or "trafo" in normalized_load_type
        )

        if (
            self.transformer_protection_evidence_complete
            or transformer_details_started
        ) and not is_transformer_load:
            raise ValueError(
                "transformer protection evidence is only "
                "supported for transformer loads"
            )

        if (
            self.transformer_protection_evidence_complete
            or transformer_details_started
        ) and self.current_type != "AC":
            raise ValueError(
                "transformer protection evidence requires "
                "an AC application"
            )

        if (
            transformer_details_started
            and not self.transformer_protection_evidence_complete
        ):
            raise ValueError(
                "transformer_protection_evidence_complete "
                "must be true with detailed transformer data"
            )

        if self.transformer_protection_evidence_complete:
            missing_transformer_fields = [
                name
                for name, value
                in transformer_detail_values.items()
                if value is None
            ]

            if missing_transformer_fields:
                raise ValueError(
                    "missing transformer protection evidence: "
                    + ", ".join(
                        missing_transformer_fields
                    )
                )

            if (
                self.transformer_primary_voltage_v
                == self.transformer_secondary_voltage_v
            ):
                raise ValueError(
                    "transformer primary and secondary "
                    "voltages must differ"
                )

        generator_detail_values = {
            "generator_reference": self.generator_reference,
            "generator_rated_power_kva": (
                self.generator_rated_power_kva
            ),
            "generator_rated_voltage_v": (
                self.generator_rated_voltage_v
            ),
            "generator_subtransient_fault_current_ka": (
                self.generator_subtransient_fault_current_ka
            ),
            "generator_subtransient_duration_ms": (
                self.generator_subtransient_duration_ms
            ),
            "generator_transient_fault_current_ka": (
                self.generator_transient_fault_current_ka
            ),
            "generator_transient_duration_ms": (
                self.generator_transient_duration_ms
            ),
            "generator_steady_fault_current_ka": (
                self.generator_steady_fault_current_ka
            ),
            "generator_decrement_curve_reference": (
                self.generator_decrement_curve_reference
            ),
            "generator_protection_evidence_reference": (
                self.generator_protection_evidence_reference
            ),
            "generator_protection_fault_level_ka": (
                self.generator_protection_fault_level_ka
            ),
            "generator_declared_clearing_time_s": (
                self.generator_declared_clearing_time_s
            ),
        }
        generator_details_started = any(
            value is not None
            for value in generator_detail_values.values()
        )
        normalized_source_type = self.source_type.casefold()
        is_generator_source = any(
            token in normalized_source_type
            for token in (
                "generator",
                "genset",
                "groupe",
                "alternateur",
            )
        )

        if (
            self.generator_protection_evidence_complete
            or generator_details_started
        ) and not is_generator_source:
            raise ValueError(
                "generator protection evidence is only "
                "supported for a generator source"
            )

        if (
            self.generator_protection_evidence_complete
            or generator_details_started
        ) and self.current_type != "AC":
            raise ValueError(
                "generator protection evidence requires "
                "an AC application"
            )

        if (
            generator_details_started
            and not self.generator_protection_evidence_complete
        ):
            raise ValueError(
                "generator_protection_evidence_complete "
                "must be true with detailed generator data"
            )

        if self.generator_protection_evidence_complete:
            missing_generator_fields = [
                name
                for name, value
                in generator_detail_values.items()
                if value is None
            ]

            if self.fault_current_min_ka is None:
                missing_generator_fields.append(
                    "fault_current_min_ka"
                )

            if missing_generator_fields:
                raise ValueError(
                    "missing generator source evidence: "
                    + ", ".join(
                        missing_generator_fields
                    )
                )

            if not (
                self.generator_subtransient_fault_current_ka
                >= self.generator_transient_fault_current_ka
                >= self.generator_steady_fault_current_ka
            ):
                raise ValueError(
                    "generator fault-current envelope must "
                    "satisfy I_subtransient >= I_transient "
                    ">= I_steady"
                )

            if not (
                self.generator_subtransient_duration_ms
                < self.generator_transient_duration_ms
            ):
                raise ValueError(
                    "generator decrement durations must satisfy "
                    "subtransient_duration < transient_duration"
                )

        power_electronic_detail_values = {
            "power_electronic_source_reference": (
                self.power_electronic_source_reference
            ),
            "power_electronic_source_topology": (
                None
                if self.power_electronic_source_topology == "NONE"
                else self.power_electronic_source_topology
            ),
            "power_electronic_rated_power_kva": (
                self.power_electronic_rated_power_kva
            ),
            "power_electronic_rated_voltage_v": (
                self.power_electronic_rated_voltage_v
            ),
            "power_electronic_current_limit_a": (
                self.power_electronic_current_limit_a
            ),
            "power_electronic_current_limit_duration_ms": (
                self.power_electronic_current_limit_duration_ms
            ),
            "power_electronic_protection_trip_current_a": (
                self.power_electronic_protection_trip_current_a
            ),
            "power_electronic_bypass_fault_level_ka": (
                self.power_electronic_bypass_fault_level_ka
            ),
            "power_electronic_bypass_protection_reference": (
                self.power_electronic_bypass_protection_reference
            ),
            "power_electronic_protection_evidence_reference": (
                self.power_electronic_protection_evidence_reference
            ),
            "power_electronic_declared_clearing_time_s": (
                self.power_electronic_declared_clearing_time_s
            ),
        }
        power_electronic_details_started = (
            self.power_electronic_bypass_available
            or any(
                value is not None
                for value in power_electronic_detail_values.values()
            )
        )
        is_power_electronic_source = any(
            token in normalized_source_type
            for token in (
                "ups",
                "inverter",
                "onduleur",
                "converter",
                "convertisseur",
                "rectifier",
                "redresseur",
            )
        )

        if (
            self.power_electronic_source_evidence_complete
            or power_electronic_details_started
        ) and not is_power_electronic_source:
            raise ValueError(
                "power-electronic source evidence is only "
                "supported for a UPS, inverter, converter "
                "or rectifier source"
            )

        if (
            power_electronic_details_started
            and not self.power_electronic_source_evidence_complete
        ):
            raise ValueError(
                "power_electronic_source_evidence_complete "
                "must be true with detailed source data"
            )

        if self.power_electronic_source_evidence_complete:
            missing_power_electronic_fields = [
                name
                for name, value
                in power_electronic_detail_values.items()
                if value is None
                and name not in {
                    "power_electronic_bypass_fault_level_ka",
                    (
                        "power_electronic_bypass_"
                        "protection_reference"
                    ),
                }
            ]

            if self.fault_current_min_ka is None:
                missing_power_electronic_fields.append(
                    "fault_current_min_ka"
                )

            if self.power_electronic_bypass_available:
                if (
                    self.power_electronic_bypass_fault_level_ka
                    is None
                ):
                    missing_power_electronic_fields.append(
                        (
                            "power_electronic_bypass_"
                            "fault_level_ka"
                        )
                    )
                if not (
                    self
                    .power_electronic_bypass_protection_reference
                ):
                    missing_power_electronic_fields.append(
                        (
                            "power_electronic_bypass_"
                            "protection_reference"
                        )
                    )
            elif (
                self.power_electronic_bypass_fault_level_ka
                is not None
                or self
                .power_electronic_bypass_protection_reference
            ):
                raise ValueError(
                    "power-electronic bypass details require "
                    "power_electronic_bypass_available=true"
                )

            if missing_power_electronic_fields:
                raise ValueError(
                    "missing power-electronic source evidence: "
                    + ", ".join(
                        dict.fromkeys(
                            missing_power_electronic_fields
                        )
                    )
                )

            ac_topologies = {
                "ONLINE_DOUBLE_CONVERSION",
                "LINE_INTERACTIVE",
                "STATIC_INVERTER",
            }
            if (
                self.power_electronic_source_topology
                in ac_topologies
                and self.current_type != "AC"
            ):
                raise ValueError(
                    "the declared UPS or inverter topology "
                    "requires an AC application"
                )

            if (
                self.power_electronic_source_topology
                == "RECTIFIER_DC"
                and self.current_type != "DC"
            ):
                raise ValueError(
                    "RECTIFIER_DC requires a DC application"
                )

        residual_details = {
            "residual_current_device_type": (
                None
                if self.residual_current_device_type == "NONE"
                else self.residual_current_device_type
            ),
            "residual_operating_current_ma": (
                self.residual_operating_current_ma
            ),
            "residual_device_reference": (
                self.residual_device_reference
            ),
            "residual_evidence_reference": (
                self.residual_evidence_reference
            ),
            "residual_declared_operating_time_s": (
                self.residual_declared_operating_time_s
            ),
        }
        residual_details_started = any(
            value is not None
            for value in residual_details.values()
        )

        if (
            self.current_type == "DC"
            and (
                self.residual_current_protection_present
                or self.residual_current_settings_complete
                or residual_details_started
            )
        ):
            raise ValueError(
                "generic AC residual-current evidence "
                "is not supported for DC applications"
            )

        if (
            self.residual_current_settings_complete
            and not self.residual_current_protection_present
        ):
            raise ValueError(
                "residual_current_protection_present must "
                "be true when residual settings are complete"
            )

        if (
            residual_details_started
            and not self.residual_current_protection_present
        ):
            raise ValueError(
                "residual current details require an "
                "installed residual-current device"
            )

        if (
            residual_details_started
            and not self.residual_current_settings_complete
        ):
            raise ValueError(
                "residual_current_settings_complete must "
                "be true with detailed residual-current data"
            )

        if self.residual_current_settings_complete:
            required_residual_fields = {
                "residual_current_device_type": (
                    None
                    if self.residual_current_device_type == "NONE"
                    else self.residual_current_device_type
                ),
                "residual_operating_current_ma": (
                    self.residual_operating_current_ma
                ),
                "residual_device_reference": (
                    self.residual_device_reference
                ),
                "residual_evidence_reference": (
                    self.residual_evidence_reference
                ),
                "residual_declared_operating_time_s": (
                    self.residual_declared_operating_time_s
                ),
            }
            missing_residual_fields = [
                name
                for name, value
                in required_residual_fields.items()
                if value is None
            ]

            if missing_residual_fields:
                raise ValueError(
                    "missing residual-current evidence: "
                    + ", ".join(
                        missing_residual_fields
                    )
                )

        if (
            self.trip_unit_settings_complete is True
            and not self.manufacturer_product_reference
        ):
            raise ValueError(
                "manufacturer_product_reference is required "
                "when trip settings are complete"
            )

        detailed_trip_fields = {
            "long_time_pickup_a": self.long_time_pickup_a,
            "long_time_delay_s": self.long_time_delay_s,
            "short_time_pickup_a": self.short_time_pickup_a,
            "short_time_delay_s": self.short_time_delay_s,
            "instantaneous_pickup_a": (
                self.instantaneous_pickup_a
            ),
            "ground_fault_pickup_a": (
                self.ground_fault_pickup_a
            ),
            "ground_fault_delay_s": (
                self.ground_fault_delay_s
            ),
            "declared_max_clearing_time_s": (
                self.declared_max_clearing_time_s
            ),
        }

        detailed_trip_started = bool(
            self.trip_function_profile != "NONE"
            or self.trip_unit_model_reference
            or self.trip_curve_evidence_reference
            or any(
                value is not None
                for value in detailed_trip_fields.values()
            )
        )

        if detailed_trip_started:
            if self.protection_type not in {"MCCB", "ACB"}:
                raise ValueError(
                    "detailed trip-unit settings are only "
                    "supported for MCCB or ACB"
                )
            if self.trip_unit_settings_complete is not True:
                raise ValueError(
                    "trip_unit_settings_complete must be true "
                    "with detailed trip-unit settings"
                )
            if not self.manufacturer_product_reference:
                raise ValueError(
                    "manufacturer_product_reference is required "
                    "with detailed trip-unit settings"
                )
            if not self.trip_unit_model_reference:
                raise ValueError(
                    "trip_unit_model_reference is required "
                    "with detailed trip-unit settings"
                )
            if not self.trip_curve_evidence_reference:
                raise ValueError(
                    "trip_curve_evidence_reference is required "
                    "with detailed trip-unit settings"
                )
            if self.trip_function_profile == "NONE":
                raise ValueError(
                    "trip_function_profile LI, LSI or LSIG "
                    "is required with detailed settings"
                )

            required_fields = {
                "long_time_pickup_a": self.long_time_pickup_a,
                "long_time_delay_s": self.long_time_delay_s,
                "instantaneous_pickup_a": (
                    self.instantaneous_pickup_a
                ),
                "declared_max_clearing_time_s": (
                    self.declared_max_clearing_time_s
                ),
            }

            if self.trip_function_profile in {"LSI", "LSIG"}:
                required_fields.update(
                    {
                        "short_time_pickup_a": (
                            self.short_time_pickup_a
                        ),
                        "short_time_delay_s": (
                            self.short_time_delay_s
                        ),
                    }
                )

            if self.trip_function_profile == "LSIG":
                required_fields.update(
                    {
                        "ground_fault_pickup_a": (
                            self.ground_fault_pickup_a
                        ),
                        "ground_fault_delay_s": (
                            self.ground_fault_delay_s
                        ),
                    }
                )

            missing_trip_fields = [
                name
                for name, value in required_fields.items()
                if value is None
            ]

            if missing_trip_fields:
                raise ValueError(
                    "missing trip-unit settings: "
                    + ", ".join(missing_trip_fields)
                )

            if (
                self.trip_function_profile == "LI"
                and (
                    self.short_time_pickup_a is not None
                    or self.short_time_delay_s is not None
                    or self.ground_fault_pickup_a is not None
                    or self.ground_fault_delay_s is not None
                )
            ):
                raise ValueError(
                    "LI profile cannot declare short-time "
                    "or ground-fault settings"
                )

            if (
                self.trip_function_profile == "LSI"
                and (
                    self.ground_fault_pickup_a is not None
                    or self.ground_fault_delay_s is not None
                )
            ):
                raise ValueError(
                    "LSI profile cannot declare "
                    "ground-fault settings"
                )

            ir = float(self.long_time_pickup_a)
            ii = float(self.instantaneous_pickup_a)

            if self.short_time_pickup_a is None:
                if ir >= ii:
                    raise ValueError(
                        "instantaneous_pickup_a must be "
                        "greater than long_time_pickup_a"
                    )
            else:
                isd = float(self.short_time_pickup_a)
                if not ir < isd < ii:
                    raise ValueError(
                        "trip pickup ordering must satisfy "
                        "Ir < Isd < Ii"
                    )

        if (
            self.upstream_protection_settings_complete is True
            and not self.upstream_protection_reference
        ):
            raise ValueError(
                "upstream_protection_reference is required "
                "when upstream settings are complete"
            )

        exact_pair_ready = bool(
            self.manufacturer_product_reference
            and self.upstream_protection_reference
            and self.trip_unit_settings_complete is True
            and self.upstream_protection_settings_complete is True
        )

        if self.selectivity_evidence_type == "NONE":
            if (
                self.selectivity_evidence_reference is not None
                or self.selectivity_limit_ka is not None
            ):
                raise ValueError(
                    "selectivity evidence fields require "
                    "selectivity_evidence_type PARTIAL or TOTAL"
                )

        if self.selectivity_evidence_type == "PARTIAL":
            if not self.selectivity_evidence_reference:
                raise ValueError(
                    "selectivity_evidence_reference is required "
                    "for PARTIAL selectivity evidence"
                )
            if self.selectivity_limit_ka is None:
                raise ValueError(
                    "selectivity_limit_ka is required "
                    "for PARTIAL selectivity evidence"
                )

        if self.selectivity_evidence_type == "TOTAL":
            if not self.selectivity_evidence_reference:
                raise ValueError(
                    "selectivity_evidence_reference is required "
                    "for TOTAL selectivity evidence"
                )

        if (
            self.selectivity_evidence_type != "NONE"
            and not exact_pair_ready
        ):
            raise ValueError(
                "exact downstream and upstream references "
                "with complete settings are required "
                "for selectivity evidence"
            )

        backup_fields_present = (
            self.backup_cascading_evidence_reference is not None
            or self.backup_cascading_limit_ka is not None
        )

        if backup_fields_present:
            if not self.backup_cascading_evidence_reference:
                raise ValueError(
                    "backup_cascading_evidence_reference "
                    "is required with backup evidence"
                )
            if self.backup_cascading_limit_ka is None:
                raise ValueError(
                    "backup_cascading_limit_ka "
                    "is required with backup evidence"
                )
            if not exact_pair_ready:
                raise ValueError(
                    "exact downstream and upstream references "
                    "with complete settings are required "
                    "for backup or cascading evidence"
                )

        return self


class ProtectionEngineeringAnalysisResponse(BaseModel):
    module: Literal["PROTECTION_ENGINEERING"]
    endpoint_contract_version: Literal[
        "BLOCK4_PROTECTION_ENDPOINT_V1"
    ]
    engine_contract_version: str
    decision_status: str
    is_final: bool
    analysis: dict[str, Any]
