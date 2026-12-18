from elec_engine.standards import StandardModule, available_standards, coverage, get_standard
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
    tables_required: int
    tables_verified: int
    tables_provisional: int

    @classmethod
    def of(cls, module: StandardModule) -> "StandardOut":
        result = coverage(module)
        return cls(
            id=module.id,
            name=module.name,
            documents=list(module.documents),
            regions=list(module.regions),
            extends=module.extends,
            default_frequency_hz=int(module.default_frequency),
            default_unit_system=str(module.default_unit_system),
            data_status=str(result.status),
            tables_required=len(result.required),
            tables_verified=len(result.verified),
            tables_provisional=len(result.provisional),
        )


class TableOut(BaseModel):
    table_id: str
    title: str
    unit: str
    document: str
    locator: str
    locator_confirmed: bool
    axes: list[str]
    state: str
    problem: str | None = None


@router.get("")
def list_standards() -> list[StandardOut]:
    return [StandardOut.of(module) for module in available_standards()]


@router.get("/{standard_id}")
def read_standard(standard_id: str) -> StandardOut:
    return StandardOut.of(get_standard(standard_id))


@router.get("/{standard_id}/tables")
def list_tables(standard_id: str) -> list[TableOut]:
    module = get_standard(standard_id)
    result = coverage(module)
    problems = dict(result.invalid)
    tables = []
    for spec in module.required_tables:
        if spec.table_id in result.verified:
            state = "verified"
        elif spec.table_id in result.provisional:
            state = "provisional"
        elif spec.table_id in problems:
            state = "invalid"
        else:
            state = "missing"
        tables.append(
            TableOut(
                table_id=spec.table_id,
                title=spec.title,
                unit=spec.unit,
                document=spec.document,
                locator=spec.locator,
                locator_confirmed=spec.locator_confirmed,
                axes=[
                    f"{axis.name} [{axis.unit}]" if axis.unit else axis.name for axis in spec.axes
                ],
                state=state,
                problem=problems.get(spec.table_id),
            )
        )
    return tables
