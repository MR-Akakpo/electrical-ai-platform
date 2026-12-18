
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


ReferenceMethod2024Literal = Literal[
    "A1",
    "A2",
    "B1",
    "B2",
    "C",
    "E",
    "F",
    "G",
    "D1",
    "D2",
]


class NF2024ReferenceMethodResolveRequest(
    BaseModel
):
    standard_profile: Literal[
        "NF_C15_100_2024"
    ] = "NF_C15_100_2024"

    reference_method: (
        ReferenceMethod2024Literal
        | None
    ) = None

    installation_method: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    cable_family: Literal[
        "multicore",
        "single_core",
    ] | None = None

    single_core_arrangement: Literal[
        "touching",
        "trefoil",
        "spaced",
    ] | None = None

    buried_installation_type: Literal[
        "duct",
        "direct_buried",
    ] | None = None

    tray_type: Literal[
        "perforated",
        "non_perforated",
    ] | None = None

    @model_validator(mode="after")
    def validate_resolution_source(self):
        if (
            self.reference_method is None
            and self.installation_method is None
        ):
            raise ValueError(
                "reference_method or "
                "installation_method is required"
            )

        return self


class NF2024ReferenceMethodResolveResponse(
    BaseModel
):
    standard_profile: Literal[
        "NF_C15_100_2024"
    ]

    reference_method: (
        ReferenceMethod2024Literal
    )

    resolution_source: str

    installation_method: str | None
    cable_family: str | None

    single_core_arrangement: (
        str | None
    )

    buried_installation_type: (
        str | None
    )

    tray_type: str | None

    contract_version: str
    contract_status: str
    ampacity_table_status: str
