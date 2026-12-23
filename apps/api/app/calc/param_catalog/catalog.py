from app.calc.param_catalog.dwa_schemas import DWA_UNIT_SCHEMAS
from app.calc.param_catalog.network_guides import NETWORK_GUIDES
from app.calc.param_catalog.network_schemas import NETWORK_UNIT_SCHEMAS
from app.calc.param_catalog.safety_notes import enrich_guide
from app.calc.param_catalog.types import UnitGuide, UnitSchema
from app.calc.param_catalog.unit_guides import UNIT_GUIDES

_PLACEHOLDER_STANDARDS = ("metcalf_eddy", "qasim")


def _with_guide(schema: UnitSchema, guide_map: dict | None = None) -> UnitSchema:
    source = guide_map or UNIT_GUIDES
    guide = enrich_guide(schema.unit_type, source.get(schema.unit_type, UnitGuide()))
    return schema.model_copy(update={"guide": guide})


def _as_placeholder(schema: UnitSchema, standard_id: str) -> UnitSchema:
    return _with_guide(
        schema.model_copy(
            update={
                "standard_id": standard_id,
                "maturity": "placeholder",
            }
        )
    )


def get_unit_schema(standard_id: str, unit_type: str) -> UnitSchema | None:
    if standard_id == "dwa_a131":
        base = DWA_UNIT_SCHEMAS.get(unit_type)
        return _with_guide(base) if base else None
    if standard_id == "network_gravity":
        base = NETWORK_UNIT_SCHEMAS.get(unit_type)
        return _with_guide(base, NETWORK_GUIDES) if base else None
    if standard_id in _PLACEHOLDER_STANDARDS:
        base = DWA_UNIT_SCHEMAS.get(unit_type)
        return _as_placeholder(base, standard_id) if base else None
    return None


def list_unit_types_for_standard(standard_id: str) -> list[UnitSchema]:
    if standard_id == "dwa_a131":
        return [_with_guide(s) for s in DWA_UNIT_SCHEMAS.values()]
    if standard_id == "network_gravity":
        return [_with_guide(s, NETWORK_GUIDES) for s in NETWORK_UNIT_SCHEMAS.values()]
    if standard_id in _PLACEHOLDER_STANDARDS:
        return [_as_placeholder(s, standard_id) for s in DWA_UNIT_SCHEMAS.values()]
    return []


def merge_params(standard_id: str, unit_type: str, overrides: dict | None) -> dict:
    schema = get_unit_schema(standard_id, unit_type)
    if not schema:
        return dict(overrides or {})
    params = schema.default_params()
    if overrides:
        params.update({k: v for k, v in overrides.items() if v is not None})
    return params
