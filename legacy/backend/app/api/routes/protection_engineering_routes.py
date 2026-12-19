from fastapi import APIRouter

from app.schemas.protection_engineering_schema import (
    ProtectionEngineeringAnalysisRequest,
    ProtectionEngineeringAnalysisResponse,
)
from app.engineering.protection_engineering.engine import (
    CONTRACT_VERSION,
    build_protection_engineering_result,
)


router = APIRouter(
    prefix="/engineering/protection",
    tags=["Protection Engineering"],
)


@router.post(
    "/analysis",
    response_model=ProtectionEngineeringAnalysisResponse,
)
def canonical_protection_engineering_analysis(
    data: ProtectionEngineeringAnalysisRequest,
):
    payload = data.model_dump()

    protection_type = payload.pop("protection_type")
    rated_current_a = payload.pop("rated_current_a")
    breaking_capacity_ka = payload.pop("breaking_capacity_ka")

    overload_candidate_ok = (
        payload["design_current_a"]
        <= rated_current_a
        <= payload["corrected_ampacity_a"]
    )

    breaking_capacity_ok = (
        None
        if breaking_capacity_ka is None
        else (
            breaking_capacity_ka
            >= payload["fault_current_max_ka"]
        )
    )

    selected_protection = {
        "protection_type": protection_type,
        "rated_current_a": rated_current_a,
        "breaking_capacity_ka": breaking_capacity_ka,
        "icu_ge_ik": breaking_capacity_ok,
        "compliant": (
            overload_candidate_ok
            and breaking_capacity_ok is not False
        ),
    }

    analysis = build_protection_engineering_result(
        selected_protection=selected_protection,
        fault_current_max_source="USER_INPUT",
        fault_current_min_source=(
            "USER_INPUT"
            if payload["fault_current_min_ka"] is not None
            else None
        ),
        **payload,
    )

    decision = analysis.get("decision") or {}

    return ProtectionEngineeringAnalysisResponse(
        module="PROTECTION_ENGINEERING",
        endpoint_contract_version=(
            "BLOCK4_PROTECTION_ENDPOINT_V1"
        ),
        engine_contract_version=CONTRACT_VERSION,
        decision_status=str(
            decision.get("status") or "NOT_VERIFIED"
        ),
        is_final=bool(decision.get("is_final")),
        analysis=analysis,
    )
