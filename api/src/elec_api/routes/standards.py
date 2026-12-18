from elec_engine.standards import StandardModule, available_standards, get_standard
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/standards", tags=["standards"])


class StandardOut(BaseModel):
    id: str
    name: str
    documents: list[str]
    regions: list[str]
    extends: str | None
    default_frequency_hz: int
    default_unit_system: str
    data_status: str

    @classmethod
    def of(cls, module: StandardModule) -> "StandardOut":
        return cls(
            id=module.id,
            name=module.name,
            documents=list(module.documents),
            regions=list(module.regions),
            extends=module.extends,
            default_frequency_hz=int(module.default_frequency),
            default_unit_system=str(module.default_unit_system),
            data_status=str(module.data_status),
        )


@router.get("")
def list_standards() -> list[StandardOut]:
    return [StandardOut.of(module) for module in available_standards()]


@router.get("/{standard_id}")
def read_standard(standard_id: str) -> StandardOut:
    return StandardOut.of(get_standard(standard_id))
