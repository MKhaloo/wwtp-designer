from fastapi import APIRouter, HTTPException

from app.calc.param_catalog import get_unit_schema, list_unit_types_for_standard
from app.calc.reference_catalog import get_adapter_reference, get_reference_pack, list_reference_packs
from app.calc.registry import list_standards

router = APIRouter(prefix="/standards", tags=["standards"])


@router.get("")
def get_standards() -> list[dict]:
    return list_standards()


@router.get("/references")
def references() -> list[dict]:
    """Bibliographic catalog and implementation readiness of design packs."""

    return list_reference_packs()


@router.get("/{standard_id}/reference")
def standard_reference(standard_id: str) -> dict:
    pack = get_adapter_reference(standard_id) or get_reference_pack(standard_id)
    if not pack:
        raise HTTPException(status_code=404, detail="بسته مرجع یافت نشد")
    return pack


@router.get("/{standard_id}/units")
def list_units(standard_id: str) -> list[dict]:
    schemas = list_unit_types_for_standard(standard_id)
    if not schemas:
        raise HTTPException(status_code=404, detail="استاندارد یا واحدی یافت نشد")
    return [s.model_dump() for s in schemas]


@router.get("/{standard_id}/units/{unit_type}/schema")
def unit_schema(standard_id: str, unit_type: str) -> dict:
    schema = get_unit_schema(standard_id, unit_type)
    if not schema:
        raise HTTPException(status_code=404, detail="اسکیمای واحد یافت نشد")
    return schema.model_dump()
