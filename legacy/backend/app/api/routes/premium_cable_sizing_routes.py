from fastapi import APIRouter, HTTPException

from app.api.routes.protection_engineering_routes import (
    canonical_protection_engineering_analysis,
)
from app.schemas.premium_cable_sizing_schema import PremiumCableSizingRequest
from app.schemas.protection_engineering_schema import (
    ProtectionEngineeringAnalysisRequest,
    ProtectionEngineeringAnalysisResponse,
)

from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import (
    run_premium_cable_sizing
)


router = APIRouter(
    prefix="/engineering/cable-sizing",
    tags=["Premium Cable Sizing"]
)


@router.post("/analysis")
def premium_cable_sizing_analysis(data: PremiumCableSizingRequest):
    try:
        payload = data.model_dump()
        study_scope = payload.pop("study_scope", "cable_only")
        protection_required = bool(
            payload.pop("protection_required", study_scope == "cable_with_protection")
        )
        include_protection_validation = (
            study_scope == "cable_with_protection" or protection_required
        )

        result = run_premium_cable_sizing(
            **payload,
            study_scope=study_scope,
            protection_required=include_protection_validation,
        )
        if hasattr(result, "model_dump"):
            response = result.model_dump()
        elif isinstance(result, dict):
            response = dict(result)
        else:
            response = {"result": result}

        response["study_scope"] = study_scope
        response["include_protection_validation"] = include_protection_validation
        response["protection_required"] = include_protection_validation
        return response
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "PREMIUM_CABLE_ENGINEERING_INPUT_ERROR",
                "message": str(exc),
            },
        ) from exc


@router.post(
    "/protection/analysis",
    response_model=ProtectionEngineeringAnalysisResponse,
    tags=["Protection Engineering"],
    deprecated=True,
)
def protection_engineering_analysis(
    data: ProtectionEngineeringAnalysisRequest,
):
    return canonical_protection_engineering_analysis(data)
