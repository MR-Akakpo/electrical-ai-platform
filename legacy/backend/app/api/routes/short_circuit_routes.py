from fastapi import APIRouter

from app.schemas.short_circuit_schema import (
    ShortCircuitAnalysisRequest
)
from app.schemas.short_circuit_engineering_schema import (
    ShortCircuitEngineeringRequest,
    ShortCircuitEngineeringResponse,
)

from app.engineering.short_circuit.short_circuit_engine import (
    run_short_circuit_analysis
)
from app.engineering.short_circuit_engineering.engine import (
    run_short_circuit_engineering,
)


router = APIRouter(
    prefix="/engineering/short-circuit",
    tags=["Short Circuit Calculations"]
)


@router.post("/analysis")
def short_circuit_analysis(
    data: ShortCircuitAnalysisRequest
):

    return run_short_circuit_analysis(
        transformer_power_kva=data.transformer_power_kva,
        voltage_v=data.voltage_v,
        impedance_percent=data.impedance_percent,
        xr_ratio=data.xr_ratio,
        breaker_capacity_ka=data.breaker_capacity_ka,
        fault_duration_s=data.fault_duration_s
    )


@router.post(
    "/study",
    response_model=ShortCircuitEngineeringResponse,
    summary="Run canonical fail-closed short-circuit study",
)
def short_circuit_engineering_study(
    data: ShortCircuitEngineeringRequest,
) -> ShortCircuitEngineeringResponse:
    result = run_short_circuit_engineering(
        data.to_engine_payload()
    )

    return ShortCircuitEngineeringResponse(**result)
